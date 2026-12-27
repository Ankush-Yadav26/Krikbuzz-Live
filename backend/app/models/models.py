from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False, default="fan", index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )

    predictions: Mapped[list["Prediction"]] = relationship("Prediction", back_populates="user")
    chats: Mapped[list["Chat"]] = relationship("Chat", back_populates="user")


class Match(Base):
    __tablename__ = "matches"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    match_name: Mapped[str] = mapped_column(String(200), nullable=False)
    team_a: Mapped[str] = mapped_column(String(100), nullable=False)
    team_b: Mapped[str] = mapped_column(String(100), nullable=False)
    total_overs: Mapped[int] = mapped_column(Integer, nullable=False, default=20)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="live", index=True)
    current_innings: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    cycle_start_innings: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    batting_team: Mapped[str] = mapped_column(String(100), nullable=False)
    bowling_team: Mapped[str] = mapped_column(String(100), nullable=False)
    target: Mapped[int | None] = mapped_column(Integer, nullable=True)
    result_text: Mapped[str | None] = mapped_column(String(255), nullable=True)
    venue: Mapped[str] = mapped_column(String(200), nullable=False, default="Krikbuzz National Stadium")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    balls: Mapped[list["Ball"]] = relationship(
        "Ball", back_populates="match", cascade="all, delete-orphan"
    )
    predictions: Mapped[list["Prediction"]] = relationship(
        "Prediction", back_populates="match", cascade="all, delete-orphan"
    )
    chats: Mapped[list["Chat"]] = relationship(
        "Chat", back_populates="match", cascade="all, delete-orphan"
    )
    innings_summaries: Mapped[list["InningsSummary"]] = relationship(
        "InningsSummary", back_populates="match", cascade="all, delete-orphan"
    )


class Ball(Base):
    __tablename__ = "balls"
    __table_args__ = (
        UniqueConstraint("match_id", "seq", name="uq_balls_match_seq"),
        Index("ix_balls_match_innings_over", "match_id", "innings", "over_number"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    match_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("matches.id", ondelete="CASCADE"), nullable=False, index=True
    )
    seq: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    innings: Mapped[int] = mapped_column(Integer, nullable=False)
    over_number: Mapped[int] = mapped_column(Integer, nullable=False)
    ball_number: Mapped[int] = mapped_column(Integer, nullable=False)
    batsman: Mapped[str] = mapped_column(String(120), nullable=False)
    bowler: Mapped[str] = mapped_column(String(120), nullable=False)
    runs: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    extras: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    extra_type: Mapped[str | None] = mapped_column(String(20), nullable=True)
    is_wicket: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    dismissal_type: Mapped[str | None] = mapped_column(String(40), nullable=True)
    dismissed_batsman: Mapped[str | None] = mapped_column(String(120), nullable=True)
    is_legal_delivery: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    total_runs: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    commentary: Mapped[str | None] = mapped_column(Text, nullable=True)
    commentary_status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )

    match: Mapped["Match"] = relationship("Match", back_populates="balls")


class InningsSummary(Base):
    __tablename__ = "innings_summaries"
    __table_args__ = (
        UniqueConstraint("match_id", "innings", name="uq_innings_summary_match_innings"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    match_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("matches.id", ondelete="CASCADE"), nullable=False, index=True
    )
    innings: Mapped[int] = mapped_column(Integer, nullable=False)
    batting_team: Mapped[str] = mapped_column(String(100), nullable=False)
    bowling_team: Mapped[str] = mapped_column(String(100), nullable=False)
    runs: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    wickets: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    legal_balls: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    extras: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="live")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    match: Mapped["Match"] = relationship("Match", back_populates="innings_summaries")


class Prediction(Base):
    __tablename__ = "predictions"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "match_id",
            "innings",
            "over_number",
            name="uq_predictions_user_match_innings_over",
        ),
        Index("ix_predictions_match_innings_over", "match_id", "innings", "over_number"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    match_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("matches.id", ondelete="CASCADE"), nullable=False, index=True
    )
    innings: Mapped[int] = mapped_column(Integer, nullable=False)
    over_number: Mapped[int] = mapped_column(Integer, nullable=False)
    bucket: Mapped[str] = mapped_column(String(10), nullable=False)
    points: Mapped[int | None] = mapped_column(Integer, nullable=True)
    actual_runs: Mapped[int | None] = mapped_column(Integer, nullable=True)
    actual_bucket: Mapped[str | None] = mapped_column(String(10), nullable=True)
    is_scored: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )

    user: Mapped["User"] = relationship("User", back_populates="predictions")
    match: Mapped["Match"] = relationship("Match", back_populates="predictions")


class Chat(Base):
    __tablename__ = "chats"
    __table_args__ = (
        Index("ix_chats_match_created", "match_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    match_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("matches.id", ondelete="CASCADE"), nullable=False, index=True
    )
    text: Mapped[str] = mapped_column(Text, nullable=False)
    moderation_status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="approved", index=True
    )
    moderation_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )

    user: Mapped["User"] = relationship("User", back_populates="chats")
    match: Mapped["Match"] = relationship("Match", back_populates="chats")


class AILog(Base):
    __tablename__ = "ai_logs"
    __table_args__ = (
        Index("ix_ai_logs_feature_created", "feature", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    match_id: Mapped[str | None] = mapped_column(
        String(64), ForeignKey("matches.id", ondelete="SET NULL"), nullable=True, index=True
    )
    feature: Mapped[str] = mapped_column(String(30), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    latency_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    detail: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )

