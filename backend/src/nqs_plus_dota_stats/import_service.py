"""Transactional staging, catalog resolution and conservative duplicate detection."""

import hashlib
import json
from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from .auth_models import AuditLog, CompetitivePlayer, utcnow
from .catalog_models import Alias, Hero, SteamAccount
from .excel_import import normalized
from .import_models import ImportBatch, ImportedMatch, ImportGuard
from .import_schema import NormalizedMatch


def digest(value: Any) -> str:
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
    ).hexdigest()


def match_digest(payload: dict[str, Any]) -> str:
    # IDs, annotations and row ordering cannot disguise identical match statistics.
    fields = {
        k: v for k, v in payload.items() if k not in {"namespace", "external_id", "notes", "season"}
    }
    fields["participants"] = sorted(payload["participants"], key=lambda p: p["player_id"])
    return digest(fields)


class Catalog:
    def __init__(self, db: Session):
        self.players = {
            p.id: p
            for p in db.scalars(select(CompetitivePlayer).where(CompetitivePlayer.active.is_(True)))
        }
        self.heroes = {h.id: h for h in db.scalars(select(Hero).where(Hero.active.is_(True)))}
        self.aliases = list(db.scalars(select(Alias).where(Alias.active.is_(True))))
        self.accounts = {
            a.account_id: a.player_id
            for a in db.scalars(select(SteamAccount).where(SteamAccount.active.is_(True)))
        }
        self.signature = digest(
            {
                "players": sorted((p.id, p.revision) for p in self.players.values()),
                "heroes": sorted((h.id, h.revision) for h in self.heroes.values()),
                "aliases": sorted((a.id, a.revision) for a in self.aliases),
                "accounts": self.accounts,
            }
        )

    def resolve(self, value: Any, kind: str) -> str:
        if value is None or isinstance(value, bool) or not str(value).strip():
            raise ValueError(f"{kind}: referência obrigatória ausente.")
        records = self.players if kind == "player" else self.heroes
        key = str(value)
        try:
            key = str(UUID(key))
        except ValueError:
            pass
        if key in records:
            return key
        candidates = {
            r.id for r in records.values() if normalized(r.display_name) == normalized(value)
        }
        for alias in self.aliases:
            target = alias.player_id if kind == "player" else alias.hero_id
            if alias.normalized == normalized(value) and target in records:
                candidates.add(str(target))
        if len(candidates) != 1:
            raise ValueError(f"{kind}: referência ausente, arquivada ou ambígua: {key[:60]}.")
        return next(iter(candidates))

    def normalize(self, raw: dict[str, Any], timezone: str) -> dict[str, Any]:
        data = json.loads(json.dumps(raw))
        participants = data.get("participants")
        draft = data.get("draft")
        if (
            not isinstance(participants, list)
            or len(participants) != 10
            or any(not isinstance(p, dict) for p in participants)
        ):
            raise ValueError("Informe dez participações em formato de objeto.")
        if draft is not None and (
            not isinstance(draft, list)
            or len(draft) > 100
            or any(not isinstance(e, dict) for e in draft)
        ):
            raise ValueError("Draft deve ser uma lista de até cem eventos.")
        for player in data.get("participants", []):
            name = player.pop("player", None)
            steam = player.pop("steam_account_id", None)
            ref = player.get("player_id") or name
            if steam is not None:
                account = self.accounts.get(str(steam))
                if account not in self.players:
                    raise ValueError("Steam Account ID não cadastrado ou arquivado.")
                if ref is not None and self.resolve(ref, "player") != account:
                    raise ValueError("Steam Account ID diverge do jogador informado.")
                ref = account
            player["player_id"] = self.resolve(ref, "player")
            player["hero_id"] = self.resolve(
                player.pop("hero", None) or player.get("hero_id"), "hero"
            )
        for event in data.get("draft") or []:
            event["hero_id"] = self.resolve(event.pop("hero", None) or event.get("hero_id"), "hero")
        stamp = data.get("started_at")
        if not isinstance(stamp, str):
            raise ValueError("Informe data e horário ISO, com fuso ou fuso da origem.")
        if isinstance(stamp, str):
            if "T" not in stamp and " " not in stamp:
                raise ValueError("Informe data e horário; data isolada não é suficiente.")
            parsed = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
            if parsed.tzinfo is None:
                zone = ZoneInfo(timezone)
                aware = parsed.replace(tzinfo=zone)
                if (
                    aware.astimezone(UTC).astimezone(zone).replace(tzinfo=None) != parsed
                    or aware.utcoffset() != parsed.replace(tzinfo=zone, fold=1).utcoffset()
                ):
                    raise ValueError(
                        "Horário local inexistente ou ambíguo; informe offset UTC explícito."
                    )
                parsed = aware
            data["started_at"] = parsed.isoformat()
        return NormalizedMatch.model_validate(data).model_dump(mode="json")


def preview(db: Session, raw: dict[str, Any]) -> dict[str, Any]:
    catalog = Catalog(db)
    existing = list(db.scalars(select(ImportedMatch).where(ImportedMatch.active.is_(True))))
    records: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []
    seen_ids: set[tuple[str, str]] = set()
    seen_digests: set[str] = set()
    for index, item in enumerate(raw["matches"]):
        try:
            payload = catalog.normalize(item, raw["timezone"])
            fingerprint = match_digest(payload)
            key = (payload["namespace"], payload["external_id"])
            if fingerprint in seen_digests or (key[1] is not None and key in seen_ids):
                raise ValueError("Partida repetida dentro do lote.")
            seen_digests.add(fingerprint)
            if key[1] is not None:
                seen_ids.add(key)
            candidates = []
            for old in existing:
                if old.payload_digest == fingerprint:
                    raise ValueError(f"Duplicata de partida ativa {old.id}.")
                if key[1] is not None and (old.namespace, old.external_id) == key:
                    raise ValueError(
                        f"Conflito de ID com partida ativa {old.id}; nenhuma sobrescrita permitida."
                    )
                same_players = {p["player_id"] for p in old.payload["participants"]} == {
                    p["player_id"] for p in payload["participants"]
                }
                delta = abs(
                    (
                        datetime.fromisoformat(old.payload["started_at"])
                        - datetime.fromisoformat(payload["started_at"])
                    ).total_seconds()
                )
                if same_players and delta <= 600:
                    candidates.append(old.id)
            for previous in records:
                old_payload = previous["payload"]
                same_players = {p["player_id"] for p in old_payload["participants"]} == {
                    p["player_id"] for p in payload["participants"]
                }
                delta = abs(
                    (
                        datetime.fromisoformat(old_payload["started_at"])
                        - datetime.fromisoformat(payload["started_at"])
                    ).total_seconds()
                )
                if same_players and delta <= 600:
                    candidates.append(f"lote:partida-{previous['index'] + 1}")
            if candidates:
                warnings.append(
                    {"index": index, "code": "POSSIBLE_DUPLICATE", "candidates": sorted(candidates)}
                )
            records.append(
                {
                    "index": index,
                    "payload": payload,
                    "payload_digest": fingerprint,
                    "labels": {
                        "players": {
                            p["player_id"]: catalog.players[p["player_id"]].display_name
                            for p in payload["participants"]
                        },
                        "heroes": {
                            p["hero_id"]: catalog.heroes[p["hero_id"]].display_name
                            for p in payload["participants"]
                        },
                    },
                    "coverage": {
                        "bans": payload["bans_complete"],
                        "draft": payload["draft"] is not None,
                        "advanced": {
                            field: sum(p[field] is not None for p in payload["participants"]) / 10
                            for field in (
                                "gpm",
                                "xpm",
                                "last_hits",
                                "denies",
                                "hero_damage",
                                "tower_damage",
                                "hero_healing",
                            )
                        },
                    },
                }
            )
        except ValidationError as exc:
            errors.append(
                {
                    "index": index,
                    "messages": [
                        f"{'.'.join(map(str, e['loc']))}: {e['msg']}"
                        for e in exc.errors(include_input=False, include_url=False)
                    ],
                }
            )
        except (ValueError, TypeError, KeyError, ZoneInfoNotFoundError) as exc:
            errors.append({"index": index, "messages": [str(exc)[:500]]})
    result = {
        "records": records,
        "errors": errors,
        "warnings": warnings,
        "catalog_digest": catalog.signature,
    }
    return {**result, "digest": digest(result)}


def batch_view(batch: ImportBatch, *, detail: bool = True) -> dict[str, Any]:
    stamp = batch.created_at
    result = {
        "id": batch.id,
        "source": batch.source,
        "source_sha256": batch.source_sha256,
        "status": batch.status,
        "revision": batch.revision,
        "created_at": stamp.replace(tzinfo=UTC).isoformat()
        if stamp.tzinfo is None
        else stamp.isoformat(),
        "rollback_reason": batch.rollback_reason,
    }
    if detail:
        result["report"] = batch.report
    return result


def log(
    db: Session, actor: str, batch: ImportBatch, action: str, extra: dict[str, Any] | None = None
) -> None:
    db.add(
        AuditLog(
            id=str(uuid4()),
            actor_id=actor,
            action=action,
            subject_id=batch.id,
            after_values={"status": batch.status, "revision": batch.revision, **(extra or {})},
        )
    )


def create_batch(
    db: Session, actor: str, source: str, original: bytes, raw: dict[str, Any]
) -> dict[str, Any]:
    report = preview(db, raw)
    batch = ImportBatch(
        id=str(uuid4()),
        created_by=actor,
        source=source,
        source_sha256=hashlib.sha256(original).hexdigest(),
        source_blob=original,
        raw_payload=raw,
        report=report,
        status="PREVIEW",
        revision=1,
    )
    db.add(batch)
    db.flush()
    log(db, actor, batch, "IMPORT_PREVIEWED")
    return batch_view(batch)


def load_batch(db: Session, batch_id: UUID) -> ImportBatch:
    batch = db.get(ImportBatch, str(batch_id))
    if batch is None:
        raise HTTPException(404, "Lote não encontrado.")
    return batch


def lock_batch(db: Session, batch_id: UUID, revision: int, status: str) -> ImportBatch:
    # A singleton write serializes import mutations across workers and both databases.
    db.execute(
        update(ImportGuard).where(ImportGuard.id == 1).values(revision=ImportGuard.revision + 1)
    )
    batch = load_batch(db, batch_id)
    db.refresh(batch)
    if batch.revision != revision or batch.status != status:
        raise HTTPException(409, "Lote alterado ou em estado incompatível. Recarregue a prévia.")
    return batch


def confirm(
    db: Session,
    actor: str,
    batch_id: UUID,
    revision: int,
    report_digest: str,
    acknowledged: list[int],
    reason: str,
) -> dict[str, Any]:
    batch = lock_batch(db, batch_id, revision, "PREVIEW")
    report = preview(db, batch.raw_payload)
    if report["digest"] != batch.report["digest"] or report_digest != report["digest"]:
        raise HTTPException(409, "Dados ou cadastros alterados. Revalide e revise a nova prévia.")
    if report["errors"]:
        raise HTTPException(422, "Corrija os erros em um novo lote antes de confirmar.")
    required = {w["index"] for w in report["warnings"]}
    if required != set(acknowledged) or (required and len(reason.strip()) < 10):
        raise HTTPException(
            422, "Possíveis duplicatas exigem reconhecimento e justificativa de dez caracteres."
        )
    for record in report["records"]:
        payload = record["payload"]
        db.add(
            ImportedMatch(
                id=str(uuid4()),
                batch_id=batch.id,
                namespace=payload["namespace"],
                external_id=payload["external_id"],
                payload_digest=record["payload_digest"],
                payload=payload,
            )
        )
    batch.status = "CONFIRMED"
    batch.revision += 1
    batch.confirmed_at = utcnow()
    db.flush()
    log(db, actor, batch, "IMPORT_CONFIRMED", {"acknowledged": acknowledged, "reason": reason})
    return batch_view(batch)


def rollback(db: Session, actor: str, batch_id: UUID, revision: int, reason: str) -> dict[str, Any]:
    batch = lock_batch(db, batch_id, revision, "CONFIRMED")
    matches = list(db.scalars(select(ImportedMatch).where(ImportedMatch.batch_id == batch.id)))
    if any(m.locked for m in matches):
        raise HTTPException(409, "Lote vinculado a publicação; rollback bloqueado.")
    for match in matches:
        match.active = False
    batch.status = "ROLLED_BACK"
    batch.revision += 1
    batch.rollback_reason = reason
    db.flush()
    log(db, actor, batch, "IMPORT_ROLLED_BACK", {"reason": reason})
    return batch_view(batch)
