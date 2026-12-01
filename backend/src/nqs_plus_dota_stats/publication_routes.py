"""Reproducible runs and atomic publication of historical, complete snapshots."""

import csv
import io
from collections.abc import Callable, Iterator
from datetime import datetime
from typing import Annotated, Any
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import Field
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from .account_service import require_admin, require_approved
from .auth_models import AuditLog, CompetitivePlayer
from .catalog_models import Alias, Hero, SteamAccount
from .catalog_routes import values
from .import_models import ImportedMatch, ImportGuard
from .import_schema import NormalizedMatch, StrictModel
from .import_service import digest
from .jwt_auth import Identity
from .publication_models import Publication, PublicationHead, StatisticalRun
from .statistics_engine import ANALYSIS_VERSIONS, VERSION, balance_teams, calculate


class PublishInput(StrictModel):
    run_id: UUID
    expected_publication_id: UUID | None
    reason: str = Field(min_length=10, max_length=500)


class BalanceInput(StrictModel):
    player_ids: list[str] = Field(min_length=10, max_length=10)


def csv_safe_text(value: str) -> str:
    formula_candidate = value.lstrip(" \t\r\n")
    return "'" + value if formula_candidate.startswith(("=", "+", "-", "@")) else value


def lock(db: Session) -> None:
    db.execute(
        update(ImportGuard).where(ImportGuard.id == 1).values(revision=ImportGuard.revision + 1)
    )


def inputs(db: Session) -> dict[str, Any]:
    rows = list(
        db.scalars(
            select(ImportedMatch).where(ImportedMatch.active.is_(True)).order_by(ImportedMatch.id)
        )
    )
    if len(rows) > 1000:
        raise HTTPException(422, "Processamento local limitado a mil partidas por execução.")
    matches: list[dict[str, Any]] = [
        {
            "id": r.id,
            "batch_id": r.batch_id,
            "payload": NormalizedMatch.model_validate(r.payload).model_dump(mode="json"),
        }
        for r in rows
    ]
    matches.sort(key=lambda m: (datetime.fromisoformat(m["payload"]["started_at"]), m["id"]))
    for order, match in enumerate(matches):
        match["chronology_order"] = order
    catalogs = {
        kind: [values(r) for r in db.scalars(select(model).order_by(model.id))]
        for kind, model in (
            ("players", CompetitivePlayer),
            ("heroes", Hero),
            ("aliases", Alias),
            ("steam_accounts", SteamAccount),
        )
    }
    return {
        "formula_version": VERSION,
        "analysis_versions": dict(ANALYSIS_VERSIONS),
        "matches": matches,
        "catalogs": catalogs,
    }


def run_view(run: StatisticalRun) -> dict[str, Any]:
    return {
        "id": run.id,
        "input_digest": run.input_digest,
        "formula_version": run.snapshot["formula_version"],
        "analysis_versions": run.snapshot.get("analysis_versions", {"basic": VERSION}),
        "matches": len(run.snapshot["matches"]),
    }


def publication_view(db: Session, publication: Publication) -> dict[str, Any]:
    run = db.get(StatisticalRun, publication.run_id)
    if run is None:
        raise HTTPException(503, "Snapshot indisponível.")
    return {
        "publication_id": publication.id,
        "run_id": run.id,
        "input_digest": run.input_digest,
        "snapshot": run.snapshot,
    }


def create_publication_router(
    identity: Callable[..., Identity], session: Callable[..., Iterator[Session]]
) -> APIRouter:
    router = APIRouter(tags=["Motor e publicações"])
    Current = Annotated[Identity, Depends(identity)]
    Database = Annotated[Session, Depends(session)]

    @router.post("/admin/runs", status_code=201)
    def process(current: Current, db: Database) -> dict[str, Any]:
        require_admin(db, current)
        lock(db)
        source = inputs(db)
        fingerprint = digest(source)
        existing = db.scalar(
            select(StatisticalRun).where(StatisticalRun.input_digest == fingerprint)
        )
        if existing:
            return run_view(existing)
        snapshot = {**source, "statistics": calculate(source["matches"])}
        run = StatisticalRun(
            id=str(uuid4()), input_digest=fingerprint, snapshot=snapshot, created_by=current.user_id
        )
        db.add(run)
        db.flush()
        db.add(
            AuditLog(
                id=str(uuid4()),
                actor_id=current.user_id,
                action="RUN_COMPLETED",
                subject_id=run.id,
                after_values=run_view(run),
            )
        )
        return run_view(run)

    @router.get("/admin/runs")
    def runs(
        current: Current, db: Database, offset: Annotated[int, Query(ge=0, le=100000)] = 0
    ) -> list[dict[str, Any]]:
        require_admin(db, current)
        return [
            run_view(r)
            for r in db.scalars(
                select(StatisticalRun)
                .order_by(StatisticalRun.created_at.desc(), StatisticalRun.id.desc())
                .offset(offset)
                .limit(50)
            )
        ]

    @router.get("/admin/runs/{run_id}")
    def run_detail(run_id: UUID, current: Current, db: Database) -> dict[str, Any]:
        require_admin(db, current)
        run = db.get(StatisticalRun, str(run_id))
        if run is None:
            raise HTTPException(404, "Execução não encontrada.")
        return {**run_view(run), "snapshot": run.snapshot}

    def activate(
        payload: PublishInput, current: Identity, db: Session, restore: bool
    ) -> dict[str, Any]:
        require_admin(db, current)
        lock(db)
        head = db.get(PublicationHead, 1)
        assert head is not None
        expected = str(payload.expected_publication_id) if payload.expected_publication_id else None
        if head.publication_id != expected:
            raise HTTPException(409, "Publicação alterada. Recarregue antes de publicar.")
        run = db.get(StatisticalRun, str(payload.run_id))
        if run is None:
            raise HTTPException(404, "Execução não encontrada.")
        if restore:
            if not db.scalar(select(Publication.id).where(Publication.run_id == run.id).limit(1)):
                raise HTTPException(422, "Restauração exige uma execução já publicada.")
        elif digest(inputs(db)) != run.input_digest:
            raise HTTPException(409, "Entradas alteradas. Execute o motor novamente.")
        publication = Publication(
            id=str(uuid4()), run_id=run.id, created_by=current.user_id, reason=payload.reason
        )
        db.add(publication)
        db.flush()
        before = head.publication_id
        head.publication_id = publication.id
        ids = [m["id"] for m in run.snapshot["matches"]]
        if ids:
            db.execute(update(ImportedMatch).where(ImportedMatch.id.in_(ids)).values(locked=True))
        db.add(
            AuditLog(
                id=str(uuid4()),
                actor_id=current.user_id,
                action="PUBLICATION_RESTORED" if restore else "PUBLICATION_ACTIVATED",
                subject_id=publication.id,
                before_values={"publication_id": before},
                after_values={"run_id": run.id, "reason": payload.reason},
            )
        )
        return publication_view(db, publication)

    @router.post("/admin/publication")
    def publish(payload: PublishInput, current: Current, db: Database) -> dict[str, Any]:
        return activate(payload, current, db, False)

    @router.post("/admin/publication/restore")
    def restore(payload: PublishInput, current: Current, db: Database) -> dict[str, Any]:
        return activate(payload, current, db, True)

    @router.get("/publications/current")
    def current_publication(current: Current, db: Database) -> dict[str, Any]:
        require_approved(db, current)
        head = db.get(PublicationHead, 1)
        publication = (
            db.get(Publication, head.publication_id) if head and head.publication_id else None
        )
        return (
            publication_view(db, publication)
            if publication
            else {"publication_id": None, "snapshot": None}
        )

    @router.get("/publications/{publication_id}")
    def historical(publication_id: UUID, current: Current, db: Database) -> dict[str, Any]:
        require_approved(db, current)
        publication = db.get(Publication, str(publication_id))
        if publication is None:
            raise HTTPException(404, "Publicação não encontrada.")
        return publication_view(db, publication)

    def current_snapshot(db: Session, current: Identity) -> dict[str, Any]:
        require_approved(db, current)
        head = db.get(PublicationHead, 1)
        publication = (
            db.get(Publication, head.publication_id) if head and head.publication_id else None
        )
        if publication is None:
            raise HTTPException(404, "Nenhuma publicação disponível.")
        return publication_view(db, publication)

    @router.post("/simulator/balance")
    def balance(payload: BalanceInput, current: Current, db: Database) -> dict[str, Any]:
        publication = current_snapshot(db, current)
        snapshot = publication["snapshot"]
        if len(set(payload.player_ids)) != 10:
            raise HTTPException(422, "Selecione dez jogadores distintos.")
        known_players = {row["id"] for row in snapshot["catalogs"]["players"]}
        if not set(payload.player_ids).issubset(known_players):
            raise HTTPException(422, "A seleção contém jogador ausente desta publicação.")
        elo = snapshot["statistics"].get("elo")
        if elo is None:
            raise HTTPException(409, "O snapshot atual não contém rating Elo.")
        return balance_teams(payload.player_ids, elo)

    @router.get("/publications/current/export.csv")
    def export_csv(current: Current, db: Database) -> StreamingResponse:
        publication = current_snapshot(db, current)
        snapshot = publication["snapshot"]
        names = {row["id"]: row["display_name"] for row in snapshot["catalogs"]["players"]}
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["jogador", "partidas", "vitorias", "win_rate", "kda_agregado"])
        for row in snapshot["statistics"]["players"]:
            writer.writerow(
                [
                    csv_safe_text(names.get(row["player_id"], row["player_id"])),
                    row["matches"],
                    row["wins"],
                    row["win_rate"],
                    row["kda_aggregate"],
                ]
            )
        output.seek(0)
        return StreamingResponse(
            iter([output.getvalue()]),
            media_type="text/csv",
            headers={
                "Content-Disposition": (
                    f"attachment; filename=nqs-publicacao-{publication['publication_id']}.csv"
                )
            },
        )

    @router.get("/publications/current/export.json")
    def export_json(current: Current, db: Database) -> dict[str, Any]:
        return current_snapshot(db, current)

    return router
