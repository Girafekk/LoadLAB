"""exam attempt snapshot and status

Revision ID: c4e8a1b2d3f4
Revises: 9b4d2e6f7a10
Create Date: 2026-12-16
"""

import sqlalchemy as sa
from alembic import op

revision = "c4e8a1b2d3f4"
down_revision = "9b4d2e6f7a10"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "exam_attempts",
        sa.Column("question_ids", sa.JSON(), nullable=False, server_default=sa.text("'[]'::json")),
    )
    op.add_column(
        "exam_attempts",
        sa.Column(
            "status",
            sa.String(length=20),
            nullable=False,
            server_default="in_progress",
        ),
    )
    op.add_column(
        "exam_attempts",
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.alter_column("exam_attempts", "correct", server_default="0")
    op.alter_column("exam_attempts", "total", server_default="0")
    op.alter_column("exam_attempts", "percent", server_default="0")


def downgrade() -> None:
    op.alter_column("exam_attempts", "percent", server_default=None)
    op.alter_column("exam_attempts", "total", server_default=None)
    op.alter_column("exam_attempts", "correct", server_default=None)
    op.drop_column("exam_attempts", "submitted_at")
    op.drop_column("exam_attempts", "status")
    op.drop_column("exam_attempts", "question_ids")
