"""Account authorization is separate from competitive and synthetic identities."""

from datetime import UTC, datetime

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from .models import Base


def utcnow() -> datetime:
    return datetime.now(UTC)


class Profile(Base):
    __tablename__ = "app_profiles"
    __table_args__ = (
        CheckConstraint("status IN ('PENDING','APPROVED','BLOCKED')", name="ck_app_profile_status"),
    )
    user_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    display_name: Mapped[str] = mapped_column(String(60))
    avatar_color: Mapped[str] = mapped_column(String(7), default="#DC4242")
    status: Mapped[str] = mapped_column(String(10), default="PENDING")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class UserRole(Base):
    __tablename__ = "app_user_roles"
    __table_args__ = (
        CheckConstraint("role IN ('ADMIN','PLAYER')", name="ck_app_role"),
        Index(
            "uq_app_single_admin",
            "role",
            unique=True,
            postgresql_where=text("role = 'ADMIN'"),
            sqlite_where=text("role = 'ADMIN'"),
        ),
    )
    user_id: Mapped[str] = mapped_column(ForeignKey("app_profiles.user_id"), primary_key=True)
    role: Mapped[str] = mapped_column(String(6), default="PLAYER")


class CompetitivePlayer(Base):
    __tablename__ = "app_players"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    display_name: Mapped[str] = mapped_column(String(60))
    active: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))
    revision: Mapped[int] = mapped_column(Integer, default=1, server_default="1")


class AccountLink(Base):
    __tablename__ = "app_account_links"
    user_id: Mapped[str] = mapped_column(ForeignKey("app_profiles.user_id"), primary_key=True)
    player_id: Mapped[str] = mapped_column(ForeignKey("app_players.id"), unique=True)
    approved_by: Mapped[str] = mapped_column(ForeignKey("app_profiles.user_id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class LinkRequest(Base):
    __tablename__ = "app_link_requests"
    __table_args__ = (
        CheckConstraint("status IN ('PENDING','APPROVED','REJECTED')", name="ck_app_link_status"),
        UniqueConstraint("user_id", "player_id", name="uq_app_link_request"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("app_profiles.user_id"), index=True)
    player_id: Mapped[str] = mapped_column(ForeignKey("app_players.id"))
    status: Mapped[str] = mapped_column(String(10), default="PENDING")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class RevokedSession(Base):
    __tablename__ = "app_revoked_sessions"
    session_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("app_profiles.user_id"), index=True)
    revoked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class AuditLog(Base):
    __tablename__ = "app_audit_logs"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    actor_id: Mapped[str | None] = mapped_column(ForeignKey("app_profiles.user_id"))
    actor_kind: Mapped[str] = mapped_column(String(20), default="USER")
    action: Mapped[str] = mapped_column(String(40))
    subject_id: Mapped[str] = mapped_column(String(36))
    before_status: Mapped[str | None] = mapped_column(String(10))
    after_status: Mapped[str | None] = mapped_column(String(10))
    before_values: Mapped[dict[str, str | int | bool | None] | None] = mapped_column(
        JSON(none_as_null=True)
    )
    after_values: Mapped[dict[str, str | int | bool | None] | None] = mapped_column(
        JSON(none_as_null=True)
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
