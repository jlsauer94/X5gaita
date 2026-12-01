"""Allowlisted admin CRUD with optimistic concurrency and atomic before/after audit."""

import unicodedata
from collections.abc import Callable, Iterator
from datetime import UTC, datetime
from typing import Annotated, Any, Literal, cast
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import CursorResult, inspect, select, update
from sqlalchemy.orm import Session

from .account_service import require_admin
from .auth_models import AuditLog, CompetitivePlayer
from .catalog_models import Alias, Hero, MatchDraft, SteamAccount
from .import_models import ImportGuard
from .jwt_auth import Identity

Kind = Literal["players", "heroes", "aliases", "steam-accounts", "matches"]
MODELS: dict[str, Any] = {
    "players": CompetitivePlayer,
    "heroes": Hero,
    "aliases": Alias,
    "steam-accounts": SteamAccount,
    "matches": MatchDraft,
}


class CommonInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    active: bool = True
    expected_revision: int | None = Field(default=None, ge=1)


class PlayerInput(CommonInput):
    kind: Literal["players"]
    display_name: str = Field(min_length=2, max_length=60)


class HeroInput(CommonInput):
    kind: Literal["heroes"]
    display_name: str = Field(min_length=2, max_length=60)
    external_id: int | None = Field(default=None, ge=1)
    attribute: Literal["Força", "Agilidade", "Inteligência", "Universal", "Desconhecido"]


class AliasInput(CommonInput):
    kind: Literal["aliases"]
    display_name: str = Field(min_length=1, max_length=60)
    target_kind: Literal["players", "heroes"]
    target_id: UUID


class SteamInput(CommonInput):
    kind: Literal["steam-accounts"]
    player_id: UUID
    account_id: str = Field(pattern=r"^[1-9][0-9]{0,9}$")

    @field_validator("account_id")
    @classmethod
    def account_range(cls, value: str) -> str:
        if int(value) > 4294967295:
            raise ValueError("Steam Account ID fora do intervalo de 32 bits.")
        return value


class MatchInput(CommonInput):
    kind: Literal["matches"]
    display_name: str = Field(min_length=2, max_length=60)
    started_at: datetime | None = None
    duration_seconds: int | None = Field(default=None, gt=0)
    winner: Literal["radiant", "dire"] | None = None
    notes: str = Field(default="", max_length=1000)

    @field_validator("started_at")
    @classmethod
    def aware_date(cls, value: datetime | None) -> datetime | None:
        if value and value.tzinfo is None:
            raise ValueError("Informe data com fuso horário.")
        return value.astimezone(UTC) if value else None


Payload = Annotated[
    PlayerInput | HeroInput | AliasInput | SteamInput | MatchInput, Field(discriminator="kind")
]


def values(row: Any) -> dict[str, Any]:
    return {c.key: getattr(row, c.key) for c in inspect(type(row)).columns}


def audit_values(row: AuditLog) -> dict[str, Any]:
    stamp = row.created_at
    utc_stamp = stamp.replace(tzinfo=UTC) if stamp.tzinfo is None else stamp.astimezone(UTC)
    return dict(values(row), created_at=utc_stamp.isoformat())


def fields(payload: Payload, db: Session) -> dict[str, Any]:
    result = payload.model_dump(mode="json", exclude={"kind", "expected_revision"})
    if isinstance(payload, AliasInput):
        target = db.get(MODELS[payload.target_kind], str(payload.target_id))
        if target is None or (payload.active and not target.active):
            raise HTTPException(409, "O destino do alias precisa existir e estar ativo.")
        result.pop("target_kind")
        result.pop("target_id")
        result["player_id"], result["hero_id"] = (
            (str(payload.target_id), None)
            if payload.target_kind == "players"
            else (None, str(payload.target_id))
        )
        result["normalized"] = " ".join(
            unicodedata.normalize("NFKC", payload.display_name).casefold().split()
        )
        if len(result["normalized"]) > 120:
            raise HTTPException(422, "Alias normalizado excede 120 caracteres.")
    if isinstance(payload, SteamInput):
        player = db.get(CompetitivePlayer, str(payload.player_id))
        if player is None or (payload.active and not player.active):
            raise HTTPException(409, "O jogador precisa existir e estar ativo.")
    return result


def create_catalog_router(
    identity: Callable[..., Identity], session: Callable[..., Iterator[Session]]
) -> APIRouter:
    router = APIRouter(prefix="/admin", tags=["Cadastros administrativos"])
    Current = Annotated[Identity, Depends(identity)]
    Database = Annotated[Session, Depends(session)]

    @router.get("/catalog/{kind}")
    def listing(
        kind: Kind,
        current: Current,
        db: Database,
        offset: Annotated[int, Query(ge=0, le=100000)] = 0,
        search: Annotated[str, Query(max_length=60)] = "",
        limit: Annotated[int, Query(ge=1, le=200)] = 50,
    ) -> list[dict[str, Any]]:
        require_admin(db, current)
        model = MODELS[kind]
        stmt = select(model)
        # Literal substring search; user input never becomes SQL or wildcard instructions.
        if search:
            column = model.account_id if model is SteamAccount else model.display_name
            stmt = stmt.where(column.icontains(search, autoescape=True))
        return [
            values(row) for row in db.scalars(stmt.order_by(model.id).offset(offset).limit(limit))
        ]

    @router.post("/catalog", status_code=201)
    def create(payload: Payload, current: Current, db: Database) -> dict[str, Any]:
        require_admin(db, current)
        db.execute(
            update(ImportGuard).where(ImportGuard.id == 1).values(revision=ImportGuard.revision + 1)
        )
        if payload.expected_revision is not None:
            raise HTTPException(422, "Cadastro novo não recebe revisão anterior.")
        row = MODELS[payload.kind](id=str(uuid4()), revision=1, **fields(payload, db))
        db.add(row)
        db.flush()
        after = values(row)
        db.add(
            AuditLog(
                id=str(uuid4()),
                actor_id=current.user_id,
                action="CATALOG_CREATED",
                subject_id=row.id,
                after_values=after,
            )
        )
        return after

    @router.patch("/catalog/{record_id}")
    def edit(record_id: UUID, payload: Payload, current: Current, db: Database) -> dict[str, Any]:
        require_admin(db, current)
        db.execute(
            update(ImportGuard).where(ImportGuard.id == 1).values(revision=ImportGuard.revision + 1)
        )
        if payload.expected_revision is None:
            raise HTTPException(422, "Informe a revisão do registro que está editando.")
        model = MODELS[payload.kind]
        row = db.get(model, str(record_id))
        if row is None:
            raise HTTPException(404, "Registro não encontrado.")
        if row.revision != payload.expected_revision:
            raise HTTPException(409, "Registro alterado. Recarregue antes de salvar.")
        before = values(row)
        changed = fields(payload, db)
        result = db.execute(
            update(model)
            .where(
                model.id == str(record_id),
                model.revision == payload.expected_revision,
            )
            .values(**changed, revision=payload.expected_revision + 1)
            .execution_options(synchronize_session=False)
        )
        if cast(CursorResult[Any], result).rowcount != 1:
            raise HTTPException(
                409, "Registro alterado por outra operação. Recarregue antes de salvar."
            )
        db.refresh(row)
        after = values(row)
        db.add(
            AuditLog(
                id=str(uuid4()),
                actor_id=current.user_id,
                action="CATALOG_UPDATED",
                subject_id=row.id,
                before_values=before,
                after_values=after,
            )
        )
        return after

    @router.get("/audit")
    def audit_log(
        current: Current, db: Database, offset: Annotated[int, Query(ge=0, le=100000)] = 0
    ) -> list[dict[str, Any]]:
        require_admin(db, current)
        return [
            audit_values(row)
            for row in db.scalars(
                select(AuditLog)
                .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
                .offset(offset)
                .limit(50)
            )
        ]

    return router
