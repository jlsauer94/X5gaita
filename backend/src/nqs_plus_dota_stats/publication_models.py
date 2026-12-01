"""Append-only calculations/publications with one atomic current pointer."""

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from .auth_models import utcnow
from .models import Base


class StatisticalRun(Base):
    __tablename__ = "app_statistical_runs"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    input_digest: Mapped[str] = mapped_column(String(64), unique=True)
    snapshot: Mapped[dict[str, Any]] = mapped_column(JSON)
    created_by: Mapped[str] = mapped_column(ForeignKey("app_profiles.user_id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Publication(Base):
    __tablename__ = "app_publications"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    run_id: Mapped[str] = mapped_column(ForeignKey("app_statistical_runs.id"))
    created_by: Mapped[str] = mapped_column(ForeignKey("app_profiles.user_id"))
    reason: Mapped[str] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class PublicationHead(Base):
    __tablename__ = "app_publication_head"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    publication_id: Mapped[str | None] = mapped_column(ForeignKey("app_publications.id"))
