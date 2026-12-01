"""Actual SQL denial tests. SQLite is deliberately not presented as RLS evidence."""

import json
from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import Engine, select, text, update
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from nqs_plus_dota_stats.account_admin import bootstrap_admin, grant_runtime
from nqs_plus_dota_stats.account_service import account_session
from nqs_plus_dota_stats.auth_models import Profile, UserRole
from nqs_plus_dota_stats.config import Settings
from nqs_plus_dota_stats.jwt_auth import Identity


def test_postgresql_policies_enforce_isolation_and_deny_self_promotion(database: Engine) -> None:
    if database.dialect.name != "postgresql":
        pytest.skip("RLS requires PostgreSQL")
    grant_runtime(database, "nqs_request_test", create=True)
    first, second = str(uuid4()), str(uuid4())
    with Session(database) as session, session.begin():
        for uid in (first, second):
            session.add(
                Profile(user_id=uid, display_name="Synthetic RLS fixture", status="PENDING")
            )
        session.flush()
        session.add_all(UserRole(user_id=uid, role="PLAYER") for uid in (first, second))
    config = Settings(app_env="test", database_request_role="nqs_request_test")
    identity = Identity(first, str(uuid4()), "synthetic@example.invalid")
    from fastapi import HTTPException

    with pytest.raises(HTTPException) as unsafe:
        with account_session(
            database,
            Settings(app_env="development", database_request_role="nqs_request_test"),
            identity,
        ):
            pass
    assert unsafe.value.status_code == 503
    with account_session(database, config, identity) as session:
        assert [p.user_id for p in session.scalars(select(Profile))] == [first]
    with pytest.raises(DBAPIError):
        with account_session(database, config, identity) as session:
            session.execute(
                update(Profile).where(Profile.user_id == first).values(status="APPROVED")
            )
    with pytest.raises(DBAPIError):
        with account_session(database, config, identity) as session:
            session.execute(update(UserRole).where(UserRole.user_id == first).values(role="ADMIN"))
    with pytest.raises(DBAPIError):
        with account_session(database, config, identity) as session:
            session.execute(text("SELECT * FROM demo_matches"))
    # A forged JWT metadata role does not influence the DB policy; only role tables do.
    with database.begin() as connection:
        connection.execute(text('SET LOCAL ROLE "nqs_request_test"'))
        connection.execute(
            text("SELECT set_config('request.jwt.claims', :claims, true)"),
            {
                "claims": json.dumps(
                    {"sub": first, "role": "ADMIN", "user_metadata": {"role": "ADMIN"}}
                ),
            },
        )
        assert connection.execute(text("SELECT nqs_is_admin()")).scalar() is False
    bootstrap_admin(database, second)
    with account_session(
        database, config, Identity(second, str(uuid4()), "admin@example.invalid")
    ) as session:
        assert len(list(session.scalars(select(Profile)))) == 2
    with database.connect() as connection:
        # Transaction-scoped role and JWT context were returned to the pool cleanly.
        assert connection.execute(text("SELECT current_user=session_user")).scalar() is True
        assert not connection.execute(
            text("SELECT current_setting('request.jwt.claims',true)")
        ).scalar()


def test_non_owner_connection_can_use_rls_without_transport_superuser(database: Engine) -> None:
    if database.dialect.name != "postgresql":
        pytest.skip("RLS requires PostgreSQL")
    from secrets import token_urlsafe

    from sqlalchemy import literal

    from nqs_plus_dota_stats.database import make_engine

    role = f"nqs_login_{uuid4().hex[:12]}"
    password = token_urlsafe(32)
    with database.begin() as connection:
        quoted_password = literal(password).compile(
            dialect=connection.dialect, compile_kwargs={"literal_binds": True}
        )
        connection.execute(
            text(f'CREATE ROLE "{role}" LOGIN NOSUPERUSER NOBYPASSRLS PASSWORD {quoted_password}')
        )
    grant_runtime(database, "nqs_request_test", create=True, login=role)
    url = database.url.set(username=role, password=password)
    engine = make_engine(url.render_as_string(hide_password=False))
    try:
        identity = Identity(str(uuid4()), str(uuid4()), "synthetic@example.invalid")
        config = Settings(app_env="development", database_request_role="nqs_request_test")
        with account_session(engine, config, identity) as session:
            session.add(
                Profile(
                    user_id=identity.user_id,
                    display_name="Own pending profile",
                    status="PENDING",
                    avatar_color="#DC4242",
                    created_at=datetime.now(UTC),
                    updated_at=datetime.now(UTC),
                )
            )
        with account_session(engine, config, identity) as session:
            assert session.get(Profile, identity.user_id).status == "PENDING"
    finally:
        engine.dispose()
        with database.begin() as connection:
            connection.execute(text(f'REVOKE "nqs_request_test" FROM "{role}"'))
            connection.execute(text(f'DROP OWNED BY "{role}"'))
            connection.execute(text(f'DROP ROLE "{role}"'))


def test_data_api_roles_cannot_read_even_with_claimed_admin_metadata(database: Engine) -> None:
    if database.dialect.name != "postgresql":
        pytest.skip("RLS requires PostgreSQL")
    for role in ("anon", "authenticated"):
        with database.begin() as connection:
            exists = connection.execute(
                text("SELECT 1 FROM pg_roles WHERE rolname=:role"), {"role": role}
            ).scalar()
            if not exists:
                connection.execute(text(f'CREATE ROLE "{role}" NOLOGIN NOSUPERUSER NOBYPASSRLS'))
        with pytest.raises(DBAPIError):
            with database.begin() as connection:
                connection.execute(text(f'SET LOCAL ROLE "{role}"'))
                connection.execute(
                    text("SELECT set_config('request.jwt.claims', :claims, true)"),
                    {
                        "claims": json.dumps({"sub": str(uuid4()), "role": "ADMIN"}),
                    },
                )
                connection.execute(text("SELECT * FROM app_profiles"))
