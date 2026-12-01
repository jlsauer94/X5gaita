"""Isolated demo tables. No real competitive records are accepted here."""

from typing import Any

from sqlalchemy import JSON, Boolean, CheckConstraint, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class DemoDataset(Base):
    __tablename__ = "demo_datasets"
    __table_args__ = (CheckConstraint("is_synthetic = true", name="ck_demo_dataset_synthetic"),)

    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    seed: Mapped[int] = mapped_column(Integer)
    generator_version: Mapped[str] = mapped_column(String(20))
    digest: Mapped[str] = mapped_column(String(64))
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True)


class DemoPlayer(Base):
    __tablename__ = "demo_players"
    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    dataset_id: Mapped[str] = mapped_column(ForeignKey("demo_datasets.id"), index=True)
    nickname: Mapped[str] = mapped_column(String(80), unique=True)
    color: Mapped[str] = mapped_column(String(7))
    alias: Mapped[str | None] = mapped_column(String(80))


class DemoHero(Base):
    __tablename__ = "demo_heroes"
    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    dataset_id: Mapped[str] = mapped_column(ForeignKey("demo_datasets.id"), index=True)
    name: Mapped[str] = mapped_column(String(80))
    attribute: Mapped[str] = mapped_column(String(20))
    color: Mapped[str] = mapped_column(String(7))


class DemoMatch(Base):
    __tablename__ = "demo_matches"
    __table_args__ = (
        CheckConstraint("duration_seconds > 0", name="ck_demo_duration"),
        CheckConstraint("winner IN ('radiant','dire')", name="ck_demo_winner"),
    )
    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    dataset_id: Mapped[str] = mapped_column(ForeignKey("demo_datasets.id"), index=True)
    # Canonical RFC3339 UTC string keeps identical serialization across SQLite/PostgreSQL.
    started_at: Mapped[str] = mapped_column(String(30), index=True)
    duration_seconds: Mapped[int] = mapped_column(Integer)
    winner: Mapped[str] = mapped_column(String(7))
    bans: Mapped[list[str] | None] = mapped_column(JSON(none_as_null=True))
    draft_complete: Mapped[bool] = mapped_column(Boolean)


class DemoParticipation(Base):
    __tablename__ = "demo_participations"
    __table_args__ = (
        UniqueConstraint("match_id", "player_id", name="uq_demo_match_player"),
        UniqueConstraint("match_id", "hero_id", name="uq_demo_match_hero"),
        UniqueConstraint("match_id", "side", "slot", name="uq_demo_team_slot"),
        CheckConstraint("side IN ('radiant','dire')", name="ck_demo_side"),
        CheckConstraint("slot >= 0 AND slot < 5", name="ck_demo_slot"),
        CheckConstraint(
            "kills >= 0 AND deaths >= 0 AND assists >= 0 AND net_worth >= 0",
            name="ck_demo_nonnegative_stats",
        ),
    )
    id: Mapped[str] = mapped_column(String(60), primary_key=True)
    match_id: Mapped[str] = mapped_column(ForeignKey("demo_matches.id"), index=True)
    player_id: Mapped[str] = mapped_column(ForeignKey("demo_players.id"), index=True)
    hero_id: Mapped[str] = mapped_column(ForeignKey("demo_heroes.id"), index=True)
    side: Mapped[str] = mapped_column(String(7))
    slot: Mapped[int] = mapped_column(Integer)
    kills: Mapped[int] = mapped_column(Integer)
    deaths: Mapped[int] = mapped_column(Integer)
    assists: Mapped[int] = mapped_column(Integer)
    net_worth: Mapped[int] = mapped_column(Integer)
    net_worth_series: Mapped[list[dict[str, Any]]] = mapped_column(JSON)
