"""roles, GitHub login, link moderation, idempotent click events, audit log

Revision ID: 0002
Revises: 0001
"""
from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # batch_alter_table: works on PostgreSQL and (by copying the table) on SQLite
    with op.batch_alter_table("users") as batch:
        batch.add_column(sa.Column("role", sa.String(10), nullable=False, server_default="user"))
        batch.add_column(sa.Column("github_id", sa.String(20), nullable=True))
        batch.alter_column("password_hash", existing_type=sa.String(255), nullable=True)
        batch.create_index("ix_users_github_id", ["github_id"], unique=True)

    with op.batch_alter_table("urls") as batch:
        batch.add_column(sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()))

    with op.batch_alter_table("clicks") as batch:
        batch.add_column(sa.Column("event_id", sa.String(36), nullable=True))
        batch.create_index("ix_clicks_event_id", ["event_id"], unique=True)

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("actor_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("action", sa.String(40), nullable=False),
        sa.Column("target", sa.String(64), nullable=True),
        sa.Column("ip", sa.String(45), nullable=True),
        sa.Column("detail", sa.String(255), nullable=True),
    )
    op.create_index("ix_audit_logs_created_at", "audit_logs", ["created_at"])
    op.create_index("ix_audit_logs_action", "audit_logs", ["action"])


def downgrade() -> None:
    op.drop_table("audit_logs")
    with op.batch_alter_table("clicks") as batch:
        batch.drop_index("ix_clicks_event_id")
        batch.drop_column("event_id")
    with op.batch_alter_table("urls") as batch:
        batch.drop_column("is_active")
    with op.batch_alter_table("users") as batch:
        batch.drop_index("ix_users_github_id")
        batch.alter_column("password_hash", existing_type=sa.String(255), nullable=False)
        batch.drop_column("github_id")
        batch.drop_column("role")
