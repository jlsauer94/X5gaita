"""Admin-only bounded upload and import lifecycle endpoints."""

import json
from collections.abc import Callable, Iterator
from datetime import date, datetime, time
from typing import Annotated, Any
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import Field, ValidationError, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session, defer
from starlette.concurrency import run_in_threadpool

from .account_service import require_admin
from .excel_import import HEADERS, MAX_UPLOAD, excel_records, read_excel, template_bytes
from .import_models import ImportBatch
from .import_schema import StrictModel
from .import_service import (
    batch_view,
    confirm,
    create_batch,
    load_batch,
    lock_batch,
    log,
    preview,
    rollback,
)
from .jwt_auth import Identity


class ManualInput(StrictModel):
    timezone: str = Field(default="America/Cuiaba", max_length=60)
    matches: list[dict[str, Any]] = Field(min_length=1, max_length=100)

    @field_validator("matches")
    @classmethod
    def finite_json(cls, value: list[dict[str, Any]]) -> list[dict[str, Any]]:
        json.dumps(value, allow_nan=False)
        return value

    @field_validator("timezone")
    @classmethod
    def known_timezone(cls, value: str) -> str:
        try:
            ZoneInfo(value)
        except (ValueError, ZoneInfoNotFoundError):
            raise ValueError("Fuso IANA inválido.") from None
        return value


class RevisionInput(StrictModel):
    expected_revision: int = Field(ge=1, strict=True)


class ConfirmInput(RevisionInput):
    report_digest: str = Field(pattern=r"^[a-f0-9]{64}$")
    acknowledged: list[int] = Field(default_factory=list, max_length=100)
    reason: str = Field(default="", max_length=500)


class RollbackInput(RevisionInput):
    reason: str = Field(min_length=10, max_length=500)


async def upload(request: Request) -> bytes:
    content = bytearray()
    async for chunk in request.stream():
        content.extend(chunk)
        if len(content) > MAX_UPLOAD:
            raise HTTPException(413, "Arquivo excede 2 MiB.")
    return bytes(content)


def json_cell(value: Any) -> Any:
    return value.isoformat() if isinstance(value, (datetime, date, time)) else value


def create_import_router(
    identity: Callable[..., Identity], session: Callable[..., Iterator[Session]]
) -> APIRouter:
    router = APIRouter(prefix="/admin/imports", tags=["Importação privada"])
    Current = Annotated[Identity, Depends(identity)]
    Database = Annotated[Session, Depends(session)]

    @router.get("/template")
    def template(current: Current, db: Database) -> Response:
        require_admin(db, current)
        return Response(
            template_bytes(),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": 'attachment; filename="nqs-importacao.xlsx"'},
        )

    @router.post("/inspect")
    async def inspect_upload(request: Request, current: Current, db: Database) -> dict[str, Any]:
        require_admin(db, current)
        sheets = await run_in_threadpool(read_excel, await upload(request))
        return {
            "sheets": [
                {
                    "name": name,
                    "columns": list(rows[0]) if rows else HEADERS.get(name.upper(), []),
                    "rows": len(rows),
                    "sample": [{k: json_cell(v) for k, v in row.items()} for row in rows[:3]],
                }
                for name, rows in sheets.items()
            ],
            "fields": sorted(set(sum(HEADERS.values(), [])) | {"INICIO_UTC", "DURACAO_SEGUNDOS"}),
        }

    @router.post("/excel", status_code=201)
    async def excel(
        request: Request,
        current: Current,
        db: Database,
        timezone: Annotated[str, Query(max_length=60)] = "America/Cuiaba",
        mapping: Annotated[str, Query(max_length=5000)] = "{}",
    ) -> dict[str, Any]:
        require_admin(db, current)
        try:
            mapped = json.loads(mapping)
            if not isinstance(mapped, dict) or any(
                not isinstance(k, str) or not isinstance(v, str) for k, v in mapped.items()
            ):
                raise ValueError
        except (ValueError, TypeError):
            raise HTTPException(422, "Mapeamento deve ser um objeto de colunas.") from None
        original = await upload(request)
        sheets = await run_in_threadpool(read_excel, original)
        records = excel_records(sheets, mapped)
        try:
            payload = ManualInput(timezone=timezone, matches=records)
        except ValidationError:
            raise HTTPException(
                422, "Informe um fuso IANA válido e entre 1 e 100 partidas na planilha."
            ) from None
        return create_batch(db, current.user_id, "xlsx", original, payload.model_dump(mode="json"))

    @router.post("/manual", status_code=201)
    async def manual(request: Request, current: Current, db: Database) -> dict[str, Any]:
        require_admin(db, current)
        original = await upload(request)
        try:
            payload = ManualInput.model_validate_json(original)
        except ValueError:
            raise HTTPException(
                422, "JSON inválido: informe fuso IANA e entre 1 e 100 partidas."
            ) from None
        return create_batch(db, current.user_id, "json", original, payload.model_dump(mode="json"))

    @router.get("")
    def history(
        current: Current, db: Database, offset: Annotated[int, Query(ge=0, le=100000)] = 0
    ) -> list[dict[str, Any]]:
        require_admin(db, current)
        return [
            batch_view(b, detail=False)
            for b in db.scalars(
                select(ImportBatch)
                .options(
                    defer(ImportBatch.source_blob),
                    defer(ImportBatch.raw_payload),
                    defer(ImportBatch.report),
                )
                .order_by(ImportBatch.created_at.desc(), ImportBatch.id.desc())
                .offset(offset)
                .limit(50)
            )
        ]

    @router.get("/{batch_id}")
    def detail(batch_id: UUID, current: Current, db: Database) -> dict[str, Any]:
        require_admin(db, current)
        return batch_view(load_batch(db, batch_id))

    @router.get("/{batch_id}/original")
    def original(batch_id: UUID, current: Current, db: Database) -> Response:
        require_admin(db, current)
        batch = load_batch(db, batch_id)
        extension = "xlsx" if batch.source == "xlsx" else "json"
        return Response(
            batch.source_blob,
            media_type="application/octet-stream",
            headers={"Content-Disposition": f'attachment; filename="original.{extension}"'},
        )

    @router.post("/{batch_id}/revalidate")
    def revalidate(
        batch_id: UUID, payload: RevisionInput, current: Current, db: Database
    ) -> dict[str, Any]:
        require_admin(db, current)
        batch = lock_batch(db, batch_id, payload.expected_revision, "PREVIEW")
        batch.report = preview(db, batch.raw_payload)
        batch.revision += 1
        log(db, current.user_id, batch, "IMPORT_REVALIDATED")
        return batch_view(batch)

    @router.post("/{batch_id}/confirm")
    def confirmation(
        batch_id: UUID, payload: ConfirmInput, current: Current, db: Database
    ) -> dict[str, Any]:
        require_admin(db, current)
        return confirm(
            db,
            current.user_id,
            batch_id,
            payload.expected_revision,
            payload.report_digest,
            payload.acknowledged,
            payload.reason,
        )

    @router.post("/{batch_id}/rollback")
    def rollback_batch(
        batch_id: UUID, payload: RollbackInput, current: Current, db: Database
    ) -> dict[str, Any]:
        require_admin(db, current)
        return rollback(db, current.user_id, batch_id, payload.expected_revision, payload.reason)

    return router
