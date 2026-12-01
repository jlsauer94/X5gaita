"""Immutable import originals and validated, unpublished match records."""

from datetime import datetime
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    String,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from .auth_models import utcnow
from .models import Base


class ImportBatch(Base):
    __tablename__ = "app_import_batches"
    __table_args__ = (
        CheckConstraint("status IN ('PREVIEW','CONFIRMED','ROLLED_BACK')", name="ck_import_status"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    created_by: Mapped[str] = mapped_column(ForeignKey("app_profiles.user_id"))
    source: Mapped[str] = mapped_column(String(10))
    source_sha256: Mapped[str] = mapped_column(String(64), index=True)
    source_blob: Mapped[bytes] = mapped_column(LargeBinary)
    raw_payload: Mapped[dict[str, Any]] = mapped_column(JSON)
    report: Mapped[dict[str, Any]] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(12), default="PREVIEW")
    revision: Mapped[int] = mapped_column(Integer, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    rollback_reason: Mapped[str | None] = mapped_column(String(500))


class ImportedMatch(Base):
    __tablename__ = "app_imported_matches"
    __table_args__ = (
        Index(
            "uq_import_active_external",
            "namespace",
            "external_id",
            unique=True,
            postgresql_where=text("active = true AND external_id IS NOT NULL"),
            sqlite_where=text("active = true AND external_id IS NOT NULL"),
        ),
        Index(
            "uq_import_active_digest",
            "payload_digest",
            unique=True,
            postgresql_where=text("active = true"),
            sqlite_where=text("active = true"),
        ),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    batch_id: Mapped[str] = mapped_column(ForeignKey("app_import_batches.id"), index=True)
    namespace: Mapped[str] = mapped_column(String(10))
    external_id: Mapped[str | None] = mapped_column(String(80))
    payload_digest: Mapped[str] = mapped_column(String(64))
    payload: Mapped[dict[str, Any]] = mapped_column(JSON)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    locked: Mapped[bool] = mapped_column(Boolean, default=False)


class ImportGuard(Base):
    __tablename__ = "app_import_guard"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    revision: Mapped[int] = mapped_column(Integer, default=0)
