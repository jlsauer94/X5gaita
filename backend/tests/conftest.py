import json
import os
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from uuid import uuid4

import jwt
import pytest
from alembic import command
from alembic.config import Config
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlalchemy.engine import make_url
from sqlalchemy.schema import CreateSchema, DropSchema

from nqs_plus_dota_stats.account_admin import grant_runtime
from nqs_plus_dota_stats.config import Settings
from nqs_plus_dota_stats.database import make_engine
from nqs_plus_dota_stats.jwt_auth import SupabaseVerifier
from nqs_plus_dota_stats.main import create_app

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(params=["sqlite"] + (["postgresql"] if os.getenv("TEST_POSTGRES_URL") else []))
def database(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, request: pytest.FixtureRequest
) -> Iterator[Engine]:
    admin = None
    schema = f"nqs_test_{uuid4().hex}"
    if request.param == "postgresql":
        base_url = os.environ["TEST_POSTGRES_URL"]
        admin = make_engine(base_url)
        with admin.begin() as connection:
            connection.execute(CreateSchema(schema))
        url = (
            make_url(base_url)
            .update_query_dict({"options": f"-csearch_path={schema}"})
            .render_as_string(hide_password=False)
        )
    else:
        url = f"sqlite:///{(tmp_path / 'test.sqlite3').as_posix()}"
    monkeypatch.setenv("DATABASE_URL", url)
    monkeypatch.setenv("MIGRATION_DATABASE_URL", "")
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("DEMO_MODE", "true")
    command.upgrade(Config(str(ROOT / "backend" / "alembic.ini")), "head")
    engine = make_engine(url)
    try:
        yield engine
    finally:
        engine.dispose()
        if admin is not None:
            with admin.begin() as connection:
                connection.execute(DropSchema(schema, cascade=True))
            admin.dispose()


@pytest.fixture
def auth(database: Engine) -> Any:
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    jwk = jwt.PyJWK.from_dict(json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key())))
    role = ""
    if database.dialect.name == "postgresql":
        # One role is reused across isolated schemas; it has no membership in table owners.
        role = "nqs_request_test"
        grant_runtime(database, role, create=True)
    settings = Settings(
        app_env="test",
        demo_mode=False,
        auth_enabled=True,
        supabase_url="https://nqs-test.supabase.co",
        supabase_publishable_key="sb_publishable_test",
        database_request_role=role,
    )
    confirmed = {"value": True}

    def user_provider(token: str) -> dict[str, Any]:
        claims = jwt.decode(token, options={"verify_signature": False})
        return {
            "id": claims["sub"],
            "email": "synthetic@example.invalid",
            "email_confirmed_at": "2026-01-01T00:00:00Z" if confirmed["value"] else None,
        }

    verifier = SupabaseVerifier(settings, lambda kid, alg: jwk, user_provider)

    def token(user_id: str, **changes: Any) -> str:
        now = datetime.now(UTC)
        claims = {
            "sub": user_id,
            "session_id": str(uuid4()),
            "role": "authenticated",
            "aud": "authenticated",
            "iss": settings.jwt_issuer,
            "iat": now,
            "exp": now + timedelta(minutes=15),
            "user_metadata": {"role": "ADMIN"},
        }
        claims.update(changes)
        return jwt.encode(claims, key, algorithm="RS256", headers={"kid": "test-key"})

    with TestClient(create_app(settings, database, verifier)) as client:
        yield client, token, verifier, confirmed
