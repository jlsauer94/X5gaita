"""Explicit one-time local administration, never exposed as HTTP endpoints."""

import argparse
import re
from uuid import UUID, uuid4

from sqlalchemy import Engine, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .auth_models import AuditLog, Profile, UserRole, utcnow
from .config import Settings
from .database import make_engine


def bootstrap_admin(engine: Engine, user_id: str) -> None:
    """Requires a previously verified/provisioned account, not a user-supplied email."""
    try:
        with Session(engine) as session, session.begin():
            if session.scalar(select(UserRole).where(UserRole.role == "ADMIN")):
                raise ValueError("Já existe administrador. Nenhuma permissão foi alterada.")
            profile = session.get(Profile, str(UUID(user_id)))
            role = session.get(UserRole, str(UUID(user_id)))
            if profile is None or role is None:
                raise ValueError("Entre e confirme o e-mail antes de preparar o administrador.")
            if profile.status == "BLOCKED":
                raise ValueError("Uma conta bloqueada não pode ser promovida pelo bootstrap.")
            role.role, profile.status, profile.updated_at = "ADMIN", "APPROVED", utcnow()
            session.add(
                AuditLog(
                    id=str(uuid4()),
                    actor_id=None,
                    actor_kind="LOCAL_OPERATOR",
                    action="ADMIN_BOOTSTRAP",
                    subject_id=profile.user_id,
                    before_status="PENDING",
                    after_status="APPROVED",
                )
            )
    except IntegrityError:
        raise ValueError("Outro administrador já foi preparado. Operação cancelada.") from None


def grant_runtime(
    engine: Engine, role: str, *, create: bool = False, login: str | None = None
) -> None:
    """Grant only account-table operations, never ownership or access to demo data."""
    if engine.dialect.name != "postgresql" or not re.fullmatch(r"[a-z][a-z0-9_]{0,62}", role):
        raise ValueError("Provisionamento requer PostgreSQL e nome de papel válido.")
    with engine.begin() as connection:
        found = connection.execute(
            text("SELECT rolsuper OR rolbypassrls FROM pg_roles WHERE rolname=:role"),
            {"role": role},
        ).scalar()
        if found is None:
            if not create:
                raise ValueError(
                    "Papel não existe; crie um papel sem privilégios ou use --create-role."
                )
            connection.execute(text(f'CREATE ROLE "{role}" NOLOGIN NOSUPERUSER NOBYPASSRLS'))
        elif found:
            raise ValueError("Não é permitido usar papel superuser ou bypassrls.")
        schema = connection.execute(text("SELECT current_schema()")).scalar_one()
        qschema = connection.dialect.identifier_preparer.quote_schema(schema)
        connection.execute(text(f'GRANT USAGE ON SCHEMA {qschema} TO "{role}"'))
        operations = {
            "app_profiles": "SELECT, INSERT, UPDATE",
            "app_user_roles": "SELECT, INSERT",
            "app_players": "SELECT, INSERT, UPDATE",
            "app_heroes": "SELECT, INSERT, UPDATE",
            "app_aliases": "SELECT, INSERT, UPDATE",
            "app_steam_accounts": "SELECT, INSERT, UPDATE",
            "app_match_drafts": "SELECT, INSERT, UPDATE",
            "app_import_batches": "SELECT, INSERT",
            "app_imported_matches": "SELECT, INSERT",
            "app_import_guard": "SELECT, UPDATE",
            "app_statistical_runs": "SELECT, INSERT",
            "app_publications": "SELECT, INSERT",
            "app_publication_head": "SELECT, UPDATE",
            "app_account_links": "SELECT, INSERT",
            "app_link_requests": "SELECT, INSERT, UPDATE",
            "app_revoked_sessions": "SELECT, INSERT",
            "app_audit_logs": "SELECT, INSERT",
        }
        for table, verbs in operations.items():
            connection.execute(text(f'GRANT {verbs} ON {qschema}."{table}" TO "{role}"'))
        for table, columns in {
            "app_import_batches": "report, status, revision, confirmed_at, rollback_reason",
            "app_imported_matches": "active, locked",
        }.items():
            connection.execute(text(f'REVOKE UPDATE ON {qschema}."{table}" FROM "{role}"'))
            connection.execute(text(f'GRANT UPDATE ({columns}) ON {qschema}."{table}" TO "{role}"'))
        for function in (
            "nqs_user_id()",
            "nqs_profile_status(text)",
            "nqs_is_approved()",
            "nqs_is_admin()",
        ):
            connection.execute(text(f'GRANT EXECUTE ON FUNCTION {qschema}.{function} TO "{role}"'))
        target_login = login or connection.execute(text("SELECT session_user")).scalar_one()
        if not re.fullmatch(r"[a-z][a-z0-9_]{0,62}", target_login):
            raise ValueError("Login de aplicação inválido.")
        qlogin = connection.dialect.identifier_preparer.quote(target_login)
        connection.execute(text(f'GRANT "{role}" TO {qlogin}'))


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Administração local NQS+; nenhuma senha é aceita."
    )
    sub = parser.add_subparsers(dest="operation", required=True)
    bootstrap = sub.add_parser("bootstrap-admin")
    bootstrap.add_argument("user_id", type=UUID)
    grants = sub.add_parser("grant-runtime")
    grants.add_argument("--role", default="nqs_request")
    grants.add_argument("--create-role", action="store_true")
    grants.add_argument(
        "--login", help="Login de aplicação existente, sem privilégios administrativos"
    )
    args = parser.parse_args()
    settings = Settings()
    engine = make_engine(settings.migration_database_url or settings.database_url)
    try:
        if args.operation == "bootstrap-admin":
            bootstrap_admin(engine, str(args.user_id))
            print("Administrador preparado. Operação registrada em auditoria.")
        else:
            grant_runtime(engine, args.role, create=args.create_role, login=args.login)
            print("Papel de requisições preparado; nenhuma conta de usuário foi promovida.")
    except ValueError as exc:
        raise SystemExit(str(exc)) from None
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
