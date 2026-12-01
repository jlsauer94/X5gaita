"""Authorization and atomic account changes, always based on database state."""

import json
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC
from typing import Literal, cast
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import Engine, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .auth_models import (
    AccountLink,
    AuditLog,
    CompetitivePlayer,
    LinkRequest,
    Profile,
    RevokedSession,
    UserRole,
    utcnow,
)
from .auth_schemas import ProfileView
from .config import Settings
from .jwt_auth import Identity

LiteralStatus = Literal["PENDING", "APPROVED", "BLOCKED"]
LiteralRole = Literal["ADMIN", "PLAYER"]


@contextmanager
def account_session(engine: Engine, config: Settings, identity: Identity) -> Iterator[Session]:
    with Session(engine) as session, session.begin():
        if engine.dialect.name == "postgresql":
            role = config.database_request_role
            if not role:
                raise HTTPException(503, "Papel de banco da aplicação não configurado.")
            unsafe = session.execute(
                text(
                    "SELECT rolsuper OR rolbypassrls OR EXISTS ("
                    "SELECT 1 FROM pg_class c WHERE c.relname LIKE 'app_%' "
                    "AND pg_has_role(r.oid,c.relowner,'USAGE')) "
                    "FROM pg_roles r WHERE rolname=:role"
                ),
                {"role": role},
            ).scalar()
            if unsafe is not False:
                raise HTTPException(503, "Papel de banco inseguro ou indisponível.")
            if config.app_env != "test":
                unsafe_login = session.execute(
                    text(
                        "SELECT rolsuper OR rolbypassrls OR EXISTS ("
                        "SELECT 1 FROM pg_class c WHERE c.relname LIKE 'app_%' "
                        "AND pg_has_role(r.oid,c.relowner,'USAGE')) "
                        "FROM pg_roles r WHERE rolname=session_user"
                    )
                ).scalar()
                if unsafe_login is not False:
                    raise HTTPException(
                        503, "Configure conexão de aplicação sem propriedade ou bypass de RLS."
                    )
            # Identifier comes from validated server settings, never request input.
            session.execute(text(f'SET LOCAL ROLE "{role}"'))
            session.execute(
                text("SELECT set_config('request.jwt.claims', :claims, true)"),
                {
                    "claims": json.dumps({"sub": identity.user_id, "role": "authenticated"}),
                },
            )
        if session.get(RevokedSession, identity.session_id) is not None:
            raise HTTPException(401, "Sessão encerrada. Entre novamente.")
        yield session


def ensure_profile(session: Session, identity: Identity) -> Profile:
    profile = session.get(Profile, identity.user_id)
    if profile is None:
        try:
            with session.begin_nested():
                profile = Profile(
                    user_id=identity.user_id,
                    display_name=f"Jogador {identity.user_id[:6]}",
                    status="PENDING",
                )
                session.add(profile)
                session.flush()
                session.add(UserRole(user_id=identity.user_id, role="PLAYER"))
                session.flush()
        except IntegrityError:
            profile = session.get(Profile, identity.user_id)
            if profile is None:
                raise HTTPException(
                    409, "Não foi possível preparar o perfil. Tente novamente."
                ) from None
    return profile


def require_approved(session: Session, identity: Identity) -> Profile:
    profile = ensure_profile(session, identity)
    if profile.status != "APPROVED":
        message = (
            "Conta bloqueada." if profile.status == "BLOCKED" else "Conta aguardando aprovação."
        )
        raise HTTPException(403, message)
    return profile


def require_admin(session: Session, identity: Identity) -> Profile:
    profile = require_approved(session, identity)
    role = session.get(UserRole, identity.user_id)
    if role is None or role.role != "ADMIN":
        raise HTTPException(403, "Acesso exclusivo do administrador.")
    return profile


def profile_view(session: Session, identity: Identity, profile: Profile) -> ProfileView:
    role = session.get(UserRole, identity.user_id)
    link = session.get(AccountLink, identity.user_id)
    return ProfileView(
        user_id=identity.user_id,
        email=identity.email,
        display_name=profile.display_name,
        avatar_color=profile.avatar_color,
        status=cast("LiteralStatus", profile.status),
        role=cast("LiteralRole", role.role if role else "PLAYER"),
        player_id=link.player_id if link else None,
        created_at=profile.created_at.replace(tzinfo=UTC)
        if profile.created_at.tzinfo is None
        else profile.created_at,
    )


def audit(
    session: Session,
    identity: Identity,
    action: str,
    subject: str,
    before: str | None = None,
    after: str | None = None,
) -> None:
    session.add(
        AuditLog(
            id=str(uuid4()),
            actor_id=identity.user_id,
            action=action,
            subject_id=subject,
            before_status=before,
            after_status=after,
        )
    )


def set_user_status(session: Session, identity: Identity, user_id: str, status: str) -> Profile:
    require_admin(session, identity)
    if user_id == identity.user_id:
        raise HTTPException(409, "O administrador não pode alterar o próprio status por esta rota.")
    target = session.scalar(select(Profile).where(Profile.user_id == user_id).with_for_update())
    if target is None:
        raise HTTPException(404, "Usuário não encontrado.")
    before = target.status
    target.status, target.updated_at = status, utcnow()
    audit(session, identity, "USER_STATUS_CHANGED", user_id, before, status)
    session.flush()
    return target


def request_link(session: Session, identity: Identity, player_id: str) -> LinkRequest:
    require_approved(session, identity)
    if session.get(AccountLink, identity.user_id) is not None:
        raise HTTPException(409, "Sua conta já está vinculada a um jogador.")
    player = session.get(CompetitivePlayer, player_id)
    if player is None:
        raise HTTPException(404, "Jogador não encontrado.")
    if not player.active:
        raise HTTPException(409, "Jogador arquivado não aceita novos vínculos.")
    existing = session.scalar(
        select(LinkRequest).where(
            LinkRequest.user_id == identity.user_id,
            LinkRequest.player_id == player_id,
        )
    )
    if existing:
        raise HTTPException(409, "Já existe uma solicitação para este jogador.")
    link = LinkRequest(id=str(uuid4()), user_id=identity.user_id, player_id=player_id)
    session.add(link)
    audit(session, identity, "LINK_REQUESTED", link.id)
    session.flush()
    return link


def decide_link(
    session: Session, identity: Identity, request_id: str, approve: bool
) -> LinkRequest:
    require_admin(session, identity)
    link = session.scalar(select(LinkRequest).where(LinkRequest.id == request_id).with_for_update())
    if link is None:
        raise HTTPException(404, "Solicitação não encontrada.")
    if link.status != "PENDING":
        raise HTTPException(409, "Solicitação já foi decidida.")
    if approve:
        profile = session.get(Profile, link.user_id)
        if profile is None or profile.status != "APPROVED":
            raise HTTPException(409, "A conta precisa estar aprovada para receber vínculo.")
        session.add(
            AccountLink(
                user_id=link.user_id, player_id=link.player_id, approved_by=identity.user_id
            )
        )
    link.status = "APPROVED" if approve else "REJECTED"
    audit(session, identity, "LINK_DECIDED", request_id, "PENDING", link.status)
    session.flush()
    return link
