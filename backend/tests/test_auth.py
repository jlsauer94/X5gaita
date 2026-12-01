from typing import Any
from uuid import uuid4

import jwt
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from nqs_plus_dota_stats.account_admin import bootstrap_admin
from nqs_plus_dota_stats.auth_models import (
    AccountLink,
    AuditLog,
    CompetitivePlayer,
    UserRole,
)
from nqs_plus_dota_stats.config import Settings
from nqs_plus_dota_stats.main import create_app


def headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def provision(client: TestClient, token: str) -> dict[str, Any]:
    response = client.get("/api/v1/auth/me", headers=headers(token))
    assert response.status_code == 200, response.text
    return response.json()  # type: ignore[no-any-return]


def test_verified_user_starts_pending_and_cannot_promote_or_read_private(auth: Any) -> None:
    client, token, _, _ = auth
    access = token(str(uuid4()))
    assert client.get("/api/v1/auth/me").status_code == 401
    profile = provision(client, access)
    assert profile["status"] == "PENDING" and profile["role"] == "PLAYER"
    for path in ("/api/v1/private/status", "/api/v1/players", "/api/v1/admin/users"):
        assert client.get(path, headers=headers(access)).status_code == 403
    assert (
        client.patch(
            "/api/v1/auth/me",
            headers=headers(access),
            json={
                "display_name": "Teste",
                "avatar_color": "#DC4242",
                "role": "ADMIN",
                "status": "APPROVED",
            },
        ).status_code
        == 422
    )
    edited = client.patch(
        "/api/v1/auth/me",
        headers=headers(access),
        json={
            "display_name": "Novo nome",
            "avatar_color": "#112233",
        },
    )
    assert edited.status_code == 200 and edited.json()["role"] == "PLAYER"


def test_admin_approval_and_block_have_immediate_effect_with_same_token(
    auth: Any, database: Engine
) -> None:
    client, token, _, _ = auth
    admin, player = str(uuid4()), str(uuid4())
    a, p = token(admin), token(player)
    provision(client, a)
    provision(client, p)
    bootstrap_admin(database, admin)
    with pytest.raises(ValueError, match="Já existe"):
        bootstrap_admin(database, player)
    assert client.get("/api/v1/admin/users", headers=headers(p)).status_code == 403
    assert (
        client.post(f"/api/v1/admin/users/{player}/approve", headers=headers(a)).status_code == 200
    )
    assert (
        client.get("/api/v1/private/status", headers=headers(p)).json()["official_data_available"]
        is False
    )
    assert client.post(f"/api/v1/admin/users/{player}/block", headers=headers(a)).status_code == 200
    assert client.get("/api/v1/private/status", headers=headers(p)).status_code == 403
    assert client.get("/api/v1/auth/me", headers=headers(p)).json()["status"] == "BLOCKED"
    assert (
        client.patch(
            "/api/v1/auth/me",
            headers=headers(p),
            json={
                "display_name": "Blocked",
                "avatar_color": "#123456",
            },
        ).status_code
        == 403
    )
    assert client.post(f"/api/v1/admin/users/{admin}/block", headers=headers(a)).status_code == 409
    assert client.get("/api/v1/admin/users", headers=headers(a)).status_code == 200
    with Session(database) as session:
        actions = list(session.scalars(select(AuditLog.action)))
        assert "ADMIN_BOOTSTRAP" in actions and actions.count("USER_STATUS_CHANGED") == 2


def test_linking_requires_admin_and_cannot_steal_an_existing_player(
    auth: Any, database: Engine
) -> None:
    client, token, _, _ = auth
    admin, first, second, player_id = (str(uuid4()) for _ in range(4))
    a, p, q = token(admin), token(first), token(second)
    for access in (a, p, q):
        provision(client, access)
    bootstrap_admin(database, admin)
    with Session(database) as session, session.begin():
        session.add(CompetitivePlayer(id=player_id, display_name="Competitive fixture"))
    for user in (first, second):
        client.post(f"/api/v1/admin/users/{user}/approve", headers=headers(a))
    requested = client.post(
        "/api/v1/auth/link-requests", headers=headers(p), json={"player_id": player_id}
    )
    assert requested.status_code == 201
    request_id = requested.json()["id"]
    assert client.get("/api/v1/auth/me", headers=headers(p)).json()["player_id"] is None
    assert (
        client.post(
            f"/api/v1/admin/link-requests/{request_id}/approve", headers=headers(p)
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/v1/admin/link-requests/{request_id}/approve", headers=headers(a)
        ).status_code
        == 200
    )
    requested2 = client.post(
        "/api/v1/auth/link-requests", headers=headers(q), json={"player_id": player_id}
    )
    assert requested2.status_code == 201
    assert (
        client.post(
            f"/api/v1/admin/link-requests/{requested2.json()['id']}/approve", headers=headers(a)
        ).status_code
        == 409
    )
    with Session(database) as session:
        assert session.get(AccountLink, first).player_id == player_id
        assert session.get(AccountLink, second) is None


def test_logout_revokes_current_session_without_invalidating_another_login(auth: Any) -> None:
    client, token, _, _ = auth
    user = str(uuid4())
    first, second = token(user), token(user)
    provision(client, first)
    assert client.post("/api/v1/auth/logout", headers=headers(first)).status_code == 204
    assert client.get("/api/v1/auth/me", headers=headers(first)).status_code == 401
    assert client.get("/api/v1/auth/me", headers=headers(second)).status_code == 200


@pytest.mark.parametrize(
    "changes",
    [
        {"iss": "https://evil.invalid/auth/v1"},
        {"aud": "wrong"},
        {"exp": 1},
        {"iat": 4102444800},
        {"sub": "not-a-uuid"},
        {"session_id": "not-a-session"},
        {"session_id": True},
        {"role": "service_role"},
    ],
)
def test_jwt_claims_are_verified(auth: Any, changes: dict[str, Any]) -> None:
    _, token, verifier, _ = auth
    with pytest.raises(HTTPException) as error:
        verifier.verify(token(str(uuid4()), **changes))
    assert error.value.status_code == 401


def test_jwt_signature_algorithm_and_email_confirmation_are_required(auth: Any) -> None:
    _, token, verifier, confirmed = auth
    with pytest.raises(HTTPException):
        verifier.verify(
            jwt.encode(
                {"sub": str(uuid4())}, "wrong" * 8, algorithm="HS256", headers={"kid": "test"}
            )
        )
    valid = token(str(uuid4()))
    parts = valid.split(".")
    parts[2] = ("A" if parts[2][0] != "A" else "B") + parts[2][1:]
    with pytest.raises(HTTPException):
        verifier.verify(".".join(parts))
    confirmed["value"] = False
    with pytest.raises(HTTPException) as error:
        verifier.verify(valid)
    assert error.value.status_code == 403


def test_auth_off_is_explicit_and_no_sensitive_config_is_returned(database: Engine) -> None:
    with TestClient(create_app(Settings(app_env="test", auth_enabled=False), database)) as client:
        assert client.get("/api/v1/auth/config").json() == {"enabled": False}
        assert client.get("/api/v1/auth/me").status_code == 503


def test_config_rejects_service_keys_http_and_unsafe_production() -> None:
    from pydantic import ValidationError

    for fields in (
        {"supabase_publishable_key": "sb_secret_dont_use"},
        {"supabase_url": "http://example.invalid"},
        {"database_request_role": "unsafe;drop"},
    ):
        values = {
            "app_env": "test",
            "auth_enabled": True,
            "supabase_url": "https://test.supabase.co",
            "supabase_publishable_key": "sb_publishable_test",
        }
        values.update(fields)
        with pytest.raises(ValidationError):
            Settings(**values)


def test_single_admin_constraint_is_enforced_at_database_level(auth: Any, database: Engine) -> None:
    from sqlalchemy.exc import IntegrityError

    client, token, _, _ = auth
    first, second = str(uuid4()), str(uuid4())
    provision(client, token(first))
    provision(client, token(second))
    bootstrap_admin(database, first)
    with Session(database) as session:
        session.get(UserRole, second).role = "ADMIN"
        with pytest.raises(IntegrityError):
            session.flush()
        session.rollback()


def test_rate_limit_and_configuration_errors_do_not_expose_secrets() -> None:
    from pydantic import ValidationError

    from nqs_plus_dota_stats.auth_routes import RequestLimiter

    limiter = RequestLimiter()
    for _ in range(120):
        limiter.check("synthetic-client")
    with pytest.raises(HTTPException) as error:
        limiter.check("synthetic-client")
    assert error.value.status_code == 429
    assert error.value.headers == {"Retry-After": "60"}
    with pytest.raises(ValidationError) as validation:
        Settings(
            app_env="test",
            auth_enabled=True,
            supabase_url="http://invalid.invalid",
            supabase_publishable_key="sentinel-config-secret",
        )
    assert "sentinel-config-secret" not in str(validation.value)
