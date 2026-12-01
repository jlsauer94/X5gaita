"""Only explicitly permitted account fields are accepted."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ProfileView(BaseModel):
    user_id: str
    email: str
    display_name: str
    avatar_color: str
    status: Literal["PENDING", "APPROVED", "BLOCKED"]
    role: Literal["ADMIN", "PLAYER"]
    player_id: str | None
    created_at: datetime


class ProfileUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    display_name: str = Field(min_length=2, max_length=60)
    avatar_color: str = Field(pattern=r"^#[0-9a-fA-F]{6}$")


class LinkInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    player_id: UUID


class PlayerView(BaseModel):
    id: str
    display_name: str


class LinkView(BaseModel):
    id: str
    user_id: str
    player_id: str
    status: str


class UserView(BaseModel):
    user_id: str
    display_name: str
    status: str
    role: str
