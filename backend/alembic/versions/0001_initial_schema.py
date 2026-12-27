"""Initial schema for Krikbuzz Live

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-21 00:00:00
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role", sa.String(length=20), nullable=False, server_default="fan"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
    )
    op.create_index("ix_users_id", "users", ["id"], unique=False)
    op.create_index("ix_users_email", "users", ["email"], unique=True)
    op.create_index("ix_users_role", "users", ["role"], unique=False)

    op.create_table(
        "matches",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("match_name", sa.String(length=200), nullable=False),
        sa.Column("team_a", sa.String(length=100), nullable=False),
        sa.Column("team_b", sa.String(length=100), nullable=False),
        sa.Column("total_overs", sa.Integer(), nullable=False, server_default="20"),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="live"),
        sa.Column("current_innings", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("cycle_start_innings", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("batting_team", sa.String(length=100), nullable=False),
        sa.Column("bowling_team", sa.String(length=100), nullable=False),
        sa.Column("target", sa.Integer(), nullable=True),
        sa.Column("result_text", sa.String(length=255), nullable=True),
        sa.Column("venue", sa.String(length=200), nullable=False, server_default="Krikbuzz National Stadium"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_matches_status", "matches", ["status"], unique=False)

    op.create_table(
        "balls",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("match_id", sa.String(length=64), nullable=False),
        sa.Column("seq", sa.Integer(), nullable=False),
        sa.Column("innings", sa.Integer(), nullable=False),
        sa.Column("over_number", sa.Integer(), nullable=False),
        sa.Column("ball_number", sa.Integer(), nullable=False),
        sa.Column("batsman", sa.String(length=120), nullable=False),
        sa.Column("bowler", sa.String(length=120), nullable=False),
        sa.Column("runs", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("extras", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("extra_type", sa.String(length=20), nullable=True),
        sa.Column("is_wicket", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("dismissal_type", sa.String(length=40), nullable=True),
        sa.Column("dismissed_batsman", sa.String(length=120), nullable=True),
        sa.Column("is_legal_delivery", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("total_runs", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("commentary", sa.Text(), nullable=True),
        sa.Column("commentary_status", sa.String(length=20), nullable=False, server_default="pending"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["match_id"], ["matches.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("match_id", "seq", name="uq_balls_match_seq"),
    )
    op.create_index("ix_balls_id", "balls", ["id"], unique=False)
    op.create_index("ix_balls_match_id", "balls", ["match_id"], unique=False)
    op.create_index("ix_balls_seq", "balls", ["seq"], unique=False)
    op.create_index(
        "ix_balls_match_innings_over", "balls", ["match_id", "innings", "over_number"], unique=False
    )

    op.create_table(
        "innings_summaries",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("match_id", sa.String(length=64), nullable=False),
        sa.Column("innings", sa.Integer(), nullable=False),
        sa.Column("batting_team", sa.String(length=100), nullable=False),
        sa.Column("bowling_team", sa.String(length=100), nullable=False),
        sa.Column("runs", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("wickets", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("legal_balls", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("extras", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="live"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["match_id"], ["matches.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("match_id", "innings", name="uq_innings_summary_match_innings"),
    )
    op.create_index("ix_innings_summaries_id", "innings_summaries", ["id"], unique=False)
    op.create_index("ix_innings_summaries_match_id", "innings_summaries", ["match_id"], unique=False)

    op.create_table(
        "predictions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("match_id", sa.String(length=64), nullable=False),
        sa.Column("innings", sa.Integer(), nullable=False),
        sa.Column("over_number", sa.Integer(), nullable=False),
        sa.Column("bucket", sa.String(length=10), nullable=False),
        sa.Column("points", sa.Integer(), nullable=True),
        sa.Column("actual_runs", sa.Integer(), nullable=True),
        sa.Column("actual_bucket", sa.String(length=10), nullable=True),
        sa.Column("is_scored", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["match_id"], ["matches.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id",
            "match_id",
            "innings",
            "over_number",
            name="uq_predictions_user_match_innings_over",
        ),
    )
    op.create_index("ix_predictions_id", "predictions", ["id"], unique=False)
    op.create_index("ix_predictions_user_id", "predictions", ["user_id"], unique=False)
    op.create_index("ix_predictions_match_id", "predictions", ["match_id"], unique=False)
    op.create_index(
        "ix_predictions_match_innings_over",
        "predictions",
        ["match_id", "innings", "over_number"],
        unique=False,
    )

    op.create_table(
        "chats",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("match_id", sa.String(length=64), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("moderation_status", sa.String(length=20), nullable=False, server_default="approved"),
        sa.Column("moderation_reason", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["match_id"], ["matches.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_chats_id", "chats", ["id"], unique=False)
    op.create_index("ix_chats_user_id", "chats", ["user_id"], unique=False)
    op.create_index("ix_chats_match_id", "chats", ["match_id"], unique=False)
    op.create_index("ix_chats_moderation_status", "chats", ["moderation_status"], unique=False)
    op.create_index("ix_chats_match_created", "chats", ["match_id", "created_at"], unique=False)

    op.create_table(
        "ai_logs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("match_id", sa.String(length=64), nullable=True),
        sa.Column("feature", sa.String(length=30), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("latency_ms", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("detail", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["match_id"], ["matches.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_ai_logs_id", "ai_logs", ["id"], unique=False)
    op.create_index("ix_ai_logs_match_id", "ai_logs", ["match_id"], unique=False)
    op.create_index("ix_ai_logs_feature_created", "ai_logs", ["feature", "created_at"], unique=False)


def downgrade() -> None:
    op.drop_table("ai_logs")
    op.drop_table("chats")
    op.drop_table("predictions")
    op.drop_table("innings_summaries")
    op.drop_table("balls")
    op.drop_table("matches")
    op.drop_table("users")

