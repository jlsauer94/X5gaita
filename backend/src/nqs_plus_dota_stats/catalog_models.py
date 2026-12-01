"""Administrative catalogs; match metadata is a private draft, never a publication."""

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from .models import Base


class CatalogBase:
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    revision: Mapped[int] = mapped_column(Integer, default=1)


class Hero(CatalogBase, Base):
    __tablename__ = "app_heroes"
    display_name: Mapped[str] = mapped_column(String(60))
    external_id: Mapped[int | None] = mapped_column(Integer, unique=True)
    attribute: Mapped[str] = mapped_column(String(20))


class Alias(CatalogBase, Base):
    __tablename__ = "app_aliases"
    __table_args__ = (
        CheckConstraint(
            "(player_id IS NOT NULL AND hero_id IS NULL) OR "
            "(player_id IS NULL AND hero_id IS NOT NULL)",
            name="ck_alias_target",
        ),
        UniqueConstraint("player_id", "normalized", name="uq_alias_player"),
        UniqueConstraint("hero_id", "normalized", name="uq_alias_hero"),
    )
    display_name: Mapped[str] = mapped_column(String(60))
    normalized: Mapped[str] = mapped_column(String(120))
    player_id: Mapped[str | None] = mapped_column(ForeignKey("app_players.id"), index=True)
    hero_id: Mapped[str | None] = mapped_column(ForeignKey("app_heroes.id"), index=True)


class SteamAccount(CatalogBase, Base):
    __tablename__ = "app_steam_accounts"
    player_id: Mapped[str] = mapped_column(ForeignKey("app_players.id"), index=True)
    account_id: Mapped[str] = mapped_column(String(10), unique=True)


class MatchDraft(CatalogBase, Base):
    __tablename__ = "app_match_drafts"
    __table_args__ = (
        CheckConstraint(
            "duration_seconds IS NULL OR duration_seconds > 0", name="ck_match_draft_duration"
        ),
    )
    display_name: Mapped[str] = mapped_column(String(60))
    started_at: Mapped[str | None] = mapped_column(String(40))
    duration_seconds: Mapped[int | None] = mapped_column(Integer)
    winner: Mapped[str | None] = mapped_column(String(7))
    notes: Mapped[str] = mapped_column(String(1000), default="")
