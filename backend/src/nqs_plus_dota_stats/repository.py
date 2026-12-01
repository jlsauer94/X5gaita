"""Read and explicitly seed only the isolated demo dataset."""

import logging
from typing import Any, cast

from sqlalchemy import Engine, func, select
from sqlalchemy.orm import Session

from .demo import DATASET_ID, GENERATOR_VERSION, SEED, generate_demo, summarize
from .models import DemoDataset, DemoHero, DemoMatch, DemoParticipation, DemoPlayer
from .schemas import Dataset, Hero, Match, Participation, Player, Side

logger = logging.getLogger(__name__)


def seed_demo(engine: Engine) -> bool:
    raw = generate_demo()
    with Session(engine) as session, session.begin():
        existing = session.get(DemoDataset, DATASET_ID)
        if existing:
            if existing.digest != raw["digest"]:
                raise ValueError(
                    "Dataset existente diverge do gerador; nenhuma sobrescrita realizada."
                )
            counts = (
                session.scalar(select(func.count()).select_from(DemoPlayer)),
                session.scalar(select(func.count()).select_from(DemoMatch)),
                session.scalar(select(func.count()).select_from(DemoParticipation)),
            )
            if counts != (14, 100, 1000):
                raise ValueError(
                    "Dataset existente incompleto; restauração exige revisão explícita."
                )
            return False
        session.add(
            DemoDataset(
                id=DATASET_ID,
                seed=SEED,
                generator_version=GENERATOR_VERSION,
                digest=raw["digest"],
                is_synthetic=True,
            )
        )
        session.flush()
        session.add_all(DemoPlayer(dataset_id=DATASET_ID, **p) for p in raw["players"])
        session.add_all(DemoHero(dataset_id=DATASET_ID, **h) for h in raw["heroes"])
        session.flush()
        for match in raw["matches"]:
            fields = {k: v for k, v in match.items() if k != "participants"}
            session.add(DemoMatch(dataset_id=DATASET_ID, **fields))
        session.flush()
        for match in raw["matches"]:
            for p in match["participants"]:
                session.add(
                    DemoParticipation(
                        id=f"{match['id']}-{p['player_id']}",
                        match_id=match["id"],
                        **p,
                    )
                )
    logger.info("demo_seed_completed", extra={"dataset_id": DATASET_ID, "matches": 100})
    return True


def columns(row: Any, names: type[Player] | type[Hero] | type[Participation]) -> dict[str, Any]:
    return {name: getattr(row, name) for name in names.model_fields}


def read_dataset(engine: Engine) -> Dataset | None:
    with Session(engine) as session:
        metadata = session.get(DemoDataset, DATASET_ID)
        if metadata is None:
            return None
        players = [
            Player(**columns(p, Player))
            for p in session.scalars(
                select(DemoPlayer)
                .where(DemoPlayer.dataset_id == DATASET_ID)
                .order_by(DemoPlayer.id)
            )
        ]
        heroes = [
            Hero(**columns(h, Hero))
            for h in session.scalars(
                select(DemoHero).where(DemoHero.dataset_id == DATASET_ID).order_by(DemoHero.id)
            )
        ]
        grouped: dict[str, list[Participation]] = {}
        for p in session.scalars(select(DemoParticipation).order_by(DemoParticipation.id)):
            grouped.setdefault(p.match_id, []).append(Participation(**columns(p, Participation)))
        matches = [
            Match(
                id=m.id,
                started_at=m.started_at,
                duration_seconds=m.duration_seconds,
                winner=cast(Side, m.winner),
                bans=m.bans,
                draft_complete=m.draft_complete,
                participants=grouped.get(m.id, []),
            )
            for m in session.scalars(
                select(DemoMatch)
                .where(DemoMatch.dataset_id == DATASET_ID)
                .order_by(DemoMatch.started_at.desc(), DemoMatch.id.desc())
            )
        ]
        overview, player_summaries, hero_summaries = summarize(
            matches, [p.id for p in players], [h.id for h in heroes]
        )
        return Dataset(
            dataset_id=metadata.id,
            seed=metadata.seed,
            generator_version=metadata.generator_version,
            digest=metadata.digest,
            players=players,
            heroes=heroes,
            matches=matches,
            player_summaries=player_summaries,
            hero_summaries=hero_summaries,
            overview=overview,
        )
