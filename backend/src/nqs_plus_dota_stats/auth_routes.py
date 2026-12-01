"""Account routes never accept roles, approval flags or competitive statistics from users."""

import threading
import time
from collections import defaultdict, deque
from collections.abc import Iterator
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import Engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .account_service import (
    account_session,
    audit,
    decide_link,
    ensure_profile,
    profile_view,
    request_link,
    require_admin,
    require_approved,
    set_user_status,
)
from .auth_models import CompetitivePlayer, LinkRequest, Profile, RevokedSession, UserRole, utcnow
from .auth_schemas import LinkInput, LinkView, PlayerView, ProfileUpdate, ProfileView, UserView
from .catalog_routes import create_catalog_router
from .config import Settings
from .import_routes import create_import_router
from .jwt_auth import Identity, SupabaseVerifier, unauthorized
from .publication_models import PublicationHead
from .publication_routes import create_publication_router


class RequestLimiter:
    def __init__(self) -> None:
        self.entries: dict[str, deque[float]] = defaultdict(deque)
        self.lock = threading.Lock()

    def check(self, key: str) -> None:
        now = time.monotonic()
        with self.lock:
            if len(self.entries) >= 2048 and key not in self.entries:
                self.entries = defaultdict(
                    deque, {k: v for k, v in self.entries.items() if v and now - v[-1] < 60}
                )
                if len(self.entries) >= 2048:
                    raise HTTPException(429, "Muitas solicitações. Tente novamente em instantes.")
            values = self.entries[key]
            while values and now - values[0] >= 60:
                values.popleft()
            if len(values) >= 120:
                raise HTTPException(
                    429, "Muitas solicitações. Aguarde um minuto.", headers={"Retry-After": "60"}
                )
            values.append(now)


def create_auth_router(
    config: Settings, engine: Engine, verifier: SupabaseVerifier | None
) -> APIRouter:
    router = APIRouter(prefix="/api/v1", tags=["Contas"])
    bearer = HTTPBearer(auto_error=False)
    limiter = RequestLimiter()

    @router.get("/auth/config")
    def public_config() -> dict[str, str | bool]:
        if not config.auth_enabled:
            return {"enabled": False}
        return {
            "enabled": True,
            "supabase_url": config.supabase_url,
            "publishable_key": config.supabase_publishable_key,
        }

    def identity(
        request: Request,
        credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    ) -> Identity:
        if not config.auth_enabled or verifier is None:
            raise HTTPException(
                503, "Supabase não configurado. A área de contas ainda não está ativa."
            )
        limiter.check(request.client.host if request.client else "unknown")
        if credentials is None or credentials.scheme.lower() != "bearer":
            raise unauthorized()
        return verifier.verify(credentials.credentials)

    def session(current: Annotated[Identity, Depends(identity)]) -> Iterator[Session]:
        try:
            with account_session(engine, config, current) as db:
                yield db
        except IntegrityError:
            raise HTTPException(
                409, "A operação conflita com um registro existente. Atualize os dados."
            ) from None

    Current = Annotated[Identity, Depends(identity)]
    Database = Annotated[Session, Depends(session)]

    @router.get("/auth/me", response_model=ProfileView)
    def me(current: Current, db: Database) -> ProfileView:
        return profile_view(db, current, ensure_profile(db, current))

    @router.patch("/auth/me", response_model=ProfileView)
    def update_me(payload: ProfileUpdate, current: Current, db: Database) -> ProfileView:
        profile = ensure_profile(db, current)
        if profile.status == "BLOCKED":
            raise HTTPException(403, "Conta bloqueada.")
        profile.display_name, profile.avatar_color = payload.display_name, payload.avatar_color
        profile.updated_at = utcnow()
        audit(db, current, "PROFILE_UPDATED", current.user_id)
        db.flush()
        return profile_view(db, current, profile)

    @router.post("/auth/logout", status_code=204)
    def logout(current: Current, db: Database) -> None:
        ensure_profile(db, current)
        db.add(RevokedSession(session_id=current.session_id, user_id=current.user_id))
        audit(db, current, "SESSION_REVOKED", current.session_id)

    @router.get("/private/status")
    def private_status(current: Current, db: Database) -> dict[str, str | bool | None]:
        require_approved(db, current)
        head = db.get(PublicationHead, 1)
        publication_id = head.publication_id if head else None
        return {
            "access": "approved",
            "publication_id": publication_id,
            "official_data_available": publication_id is not None,
        }

    @router.get("/players", response_model=list[PlayerView])
    def players(current: Current, db: Database) -> list[PlayerView]:
        require_approved(db, current)
        return [
            PlayerView(id=p.id, display_name=p.display_name)
            for p in db.scalars(
                select(CompetitivePlayer)
                .where(CompetitivePlayer.active.is_(True))
                .order_by(CompetitivePlayer.display_name)
                .limit(200)
            )
        ]

    @router.get("/auth/link-requests", response_model=list[LinkView])
    def my_links(current: Current, db: Database) -> list[LinkView]:
        require_approved(db, current)
        return [
            LinkView(id=r.id, user_id=r.user_id, player_id=r.player_id, status=r.status)
            for r in db.scalars(
                select(LinkRequest).where(LinkRequest.user_id == current.user_id).limit(100)
            )
        ]

    @router.post("/auth/link-requests", response_model=LinkView, status_code=201)
    def new_link(payload: LinkInput, current: Current, db: Database) -> LinkView:
        r = request_link(db, current, str(payload.player_id))
        return LinkView(id=r.id, user_id=r.user_id, player_id=r.player_id, status=r.status)

    @router.get("/admin/users", response_model=list[UserView])
    def users(current: Current, db: Database, offset: int = 0) -> list[UserView]:
        require_admin(db, current)
        if not 0 <= offset <= 100000:
            raise HTTPException(422, "Paginação inválida.")
        return [
            UserView(user_id=p.user_id, display_name=p.display_name, status=p.status, role=r.role)
            for p, r in db.execute(
                select(Profile, UserRole)
                .join(UserRole)
                .order_by(Profile.created_at, Profile.user_id)
                .offset(offset)
                .limit(50)
            )
        ]

    @router.post("/admin/users/{user_id}/approve")
    def approve_user(user_id: UUID, current: Current, db: Database) -> dict[str, str]:
        target = set_user_status(db, current, str(user_id), "APPROVED")
        return {"status": target.status}

    @router.post("/admin/users/{user_id}/block")
    def block_user(user_id: UUID, current: Current, db: Database) -> dict[str, str]:
        target = set_user_status(db, current, str(user_id), "BLOCKED")
        return {"status": target.status}

    @router.get("/admin/link-requests", response_model=list[LinkView])
    def pending_links(current: Current, db: Database) -> list[LinkView]:
        require_admin(db, current)
        return [
            LinkView(id=r.id, user_id=r.user_id, player_id=r.player_id, status=r.status)
            for r in db.scalars(
                select(LinkRequest).where(LinkRequest.status == "PENDING").limit(100)
            )
        ]

    @router.post("/admin/link-requests/{request_id}/approve", response_model=LinkView)
    def approve_link(request_id: UUID, current: Current, db: Database) -> LinkView:
        r = decide_link(db, current, str(request_id), True)
        return LinkView(id=r.id, user_id=r.user_id, player_id=r.player_id, status=r.status)

    @router.post("/admin/link-requests/{request_id}/reject", response_model=LinkView)
    def reject_link(request_id: UUID, current: Current, db: Database) -> LinkView:
        r = decide_link(db, current, str(request_id), False)
        return LinkView(id=r.id, user_id=r.user_id, player_id=r.player_id, status=r.status)

    router.include_router(create_catalog_router(identity, session))
    router.include_router(create_import_router(identity, session))
    router.include_router(create_publication_router(identity, session))
    return router
