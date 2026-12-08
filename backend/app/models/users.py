"""Accounts, registrations, contact changes and sessions (DDL tables 1 to 5)."""

import uuid
from datetime import datetime

from sqlalchemy import (
    CHAR,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base
from app.models.columns import timestamp_now, uuid_pk

EXPIRES_IN_24_HOURS = text("(now() + '24:00:00'::interval)")


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = uuid_pk()
    name: Mapped[str] = mapped_column(String(50))
    email: Mapped[str | None] = mapped_column(String(255), unique=True)
    phone_e164: Mapped[str | None] = mapped_column(String(16), unique=True)
    password_hash: Mapped[str] = mapped_column(Text)
    # Private storage key, never a public URL (ADR-005).
    avatar_url: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'ACTIVE'"))
    created_at: Mapped[datetime] = timestamp_now()
    updated_at: Mapped[datetime] = timestamp_now()


class PendingRegistration(Base):
    __tablename__ = "pending_registrations"
    __table_args__ = (
        UniqueConstraint("contact_type", "contact_value", name="uq_pending_reg_contact"),
        Index("idx_pending_registrations_expires_at", "expires_at"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    name: Mapped[str] = mapped_column(String(50))
    contact_type: Mapped[str] = mapped_column(String(10))
    contact_value: Mapped[str] = mapped_column(String(255))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'PENDING_OTP'"))
    continuation_token_hash: Mapped[str | None] = mapped_column(CHAR(64), unique=True)
    otp_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=EXPIRES_IN_24_HOURS
    )
    created_at: Mapped[datetime] = timestamp_now()


class ContactChangeRequest(Base):
    __tablename__ = "contact_change_requests"
    __table_args__ = (
        UniqueConstraint("user_id", "contact_type", name="uq_contact_change_user_type"),
        Index("idx_contact_change_requests_expires_at", "expires_at"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("users.id", ondelete="CASCADE"))
    contact_type: Mapped[str] = mapped_column(String(10))
    new_contact_value: Mapped[str] = mapped_column(String(255))
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=EXPIRES_IN_24_HOURS
    )
    created_at: Mapped[datetime] = timestamp_now()


class UserSession(Base):
    __tablename__ = "user_sessions"
    __table_args__ = (
        Index(
            "idx_user_sessions_active_user",
            "user_id",
            postgresql_where=text("revoked_at IS NULL"),
        ),
        Index("idx_user_sessions_absolute_expires_at", "absolute_expires_at"),
    )

    session_id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("users.id", ondelete="CASCADE"))
    user_agent: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = timestamp_now()
    last_used_at: Mapped[datetime] = timestamp_now()
    absolute_expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class SessionRefreshToken(Base):
    __tablename__ = "session_refresh_tokens"
    __table_args__ = (
        Index(
            "uq_active_refresh_token_per_session",
            "session_id",
            unique=True,
            postgresql_where=text("rotated_at IS NULL AND revoked_at IS NULL"),
        ),
        Index("idx_session_refresh_tokens_session_id", "session_id"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    session_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("user_sessions.session_id", ondelete="CASCADE")
    )
    token_hash: Mapped[str] = mapped_column(CHAR(64), unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    rotated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = timestamp_now()
