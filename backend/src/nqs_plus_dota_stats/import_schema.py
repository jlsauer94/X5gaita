"""The minimum normalized 5x5 contract, independent of Excel or manual input."""

from datetime import UTC, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class ImportedPlayer(StrictModel):
    player_id: UUID
    hero_id: UUID
    side: Literal["radiant", "dire"]
    kills: int = Field(ge=0, strict=True)
    deaths: int = Field(ge=0, strict=True)
    assists: int = Field(ge=0, strict=True)
    net_worth: int = Field(ge=0, strict=True)
    position: int | None = Field(default=None, ge=1, le=5, strict=True)
    gpm: int | None = Field(default=None, ge=0, strict=True)
    xpm: int | None = Field(default=None, ge=0, strict=True)
    last_hits: int | None = Field(default=None, ge=0, strict=True)
    denies: int | None = Field(default=None, ge=0, strict=True)
    hero_damage: int | None = Field(default=None, ge=0, strict=True)
    tower_damage: int | None = Field(default=None, ge=0, strict=True)
    hero_healing: int | None = Field(default=None, ge=0, strict=True)


class DraftEvent(StrictModel):
    type: Literal["PICK", "BAN"]
    hero_id: UUID
    side: Literal["radiant", "dire"] | None = None
    order: int | None = Field(default=None, ge=1, strict=True)
    phase: str | None = Field(default=None, max_length=40)


class NormalizedMatch(StrictModel):
    schema_version: Literal["import-0.1.0"] = "import-0.1.0"
    game: Literal["dota2"] = "dota2"
    mode: Literal["standard-5x5"] = "standard-5x5"
    is_synthetic: Literal[False] = False
    namespace: Literal["nqs", "dota2"] = "nqs"
    external_id: str | None = Field(default=None, min_length=1, max_length=80)
    started_at: datetime
    duration_seconds: int = Field(gt=0, le=86400, strict=True)
    winner: Literal["radiant", "dire"]
    patch: str | None = Field(default=None, max_length=40)
    season: str | None = Field(default=None, max_length=80)
    notes: str = Field(default="", max_length=1000)
    participants: list[ImportedPlayer] = Field(min_length=10, max_length=10)
    draft: list[DraftEvent] | None = Field(default=None, max_length=100)
    bans_complete: bool = False

    @field_validator("started_at")
    @classmethod
    def utc_date(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            raise ValueError("Informe data e horário com fuso ou selecione o fuso da origem.")
        return value.astimezone(UTC)

    @model_validator(mode="after")
    def validate_teams_and_draft(self) -> "NormalizedMatch":
        if len({p.player_id for p in self.participants}) != 10:
            raise ValueError("Jogador duplicado ou presente nos dois lados.")
        if any(sum(p.side == side for p in self.participants) != 5 for side in ("radiant", "dire")):
            raise ValueError("São necessários cinco jogadores por lado.")
        for side in ("radiant", "dire"):
            positions = [
                p.position for p in self.participants if p.side == side and p.position is not None
            ]
            if len(positions) != len(set(positions)):
                raise ValueError("Posição repetida na mesma equipe.")
        picks = {p.hero_id for p in self.participants}
        if len(picks) != 10:
            raise ValueError("Herói repetido no modo standard-5x5.")
        if self.bans_complete and self.draft is None:
            raise ValueError("Bans completos exigem draft informado, mesmo que vazio.")
        if self.draft is not None:
            bans = [e.hero_id for e in self.draft if e.type == "BAN"]
            draft_picks = [e for e in self.draft if e.type == "PICK"]
            if picks.intersection(bans) or len(bans) != len(set(bans)):
                raise ValueError("Herói escolhido e banido, ou ban repetido.")
            if len({e.hero_id for e in draft_picks}) != len(draft_picks):
                raise ValueError("Pick repetido no draft.")
            for event in draft_picks:
                player = next((p for p in self.participants if p.hero_id == event.hero_id), None)
                if player is None or (event.side is not None and player.side != event.side):
                    raise ValueError("Pick do draft diverge das participações.")
            orders = [e.order for e in self.draft if e.order is not None]
            if len(orders) != len(set(orders)):
                raise ValueError("Ordem repetida no draft.")
        return self
