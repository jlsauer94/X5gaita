"""Publicly documented demo response; identifiers are synthetic strings."""

from typing import Literal

from pydantic import BaseModel, Field

Side = Literal["radiant", "dire"]


class Player(BaseModel):
    id: str
    nickname: str
    color: str
    alias: str | None


class Hero(BaseModel):
    id: str
    name: str
    attribute: str
    color: str


class Sample(BaseModel):
    elapsed_seconds: int = Field(ge=0)
    value: int = Field(ge=0)


class Participation(BaseModel):
    player_id: str
    hero_id: str
    side: Side
    slot: int = Field(ge=0, le=4)
    kills: int = Field(ge=0)
    deaths: int = Field(ge=0)
    assists: int = Field(ge=0)
    net_worth: int = Field(ge=0)
    net_worth_series: list[Sample]


class Match(BaseModel):
    id: str
    started_at: str
    duration_seconds: int = Field(gt=0)
    winner: Side
    bans: list[str] | None
    draft_complete: bool
    participants: list[Participation] = Field(min_length=10, max_length=10)


class PlayerSummary(BaseModel):
    player_id: str
    matches: int
    wins: int
    losses: int
    win_rate: float | None
    kda: float | None
    net_worth_average: float | None
    favorite_hero_id: str | None
    recent_results: list[bool]


class HeroSummary(BaseModel):
    hero_id: str
    picks: int
    wins: int
    win_rate: float | None


class WeekActivity(BaseModel):
    week: str
    matches: int


class Overview(BaseModel):
    matches: int
    players: int
    participations: int
    heroes: int
    kills: int
    average_duration_seconds: float | None
    radiant_wins: int
    dire_wins: int
    activity: list[WeekActivity]


class Dataset(BaseModel):
    schema_version: Literal["demo-0.1.0"] = "demo-0.1.0"
    dataset_id: str
    is_synthetic: Literal[True] = True
    seed: int
    generator_version: str
    digest: str
    players: list[Player]
    heroes: list[Hero]
    matches: list[Match]
    player_summaries: list[PlayerSummary]
    hero_summaries: list[HeroSummary]
    overview: Overview
