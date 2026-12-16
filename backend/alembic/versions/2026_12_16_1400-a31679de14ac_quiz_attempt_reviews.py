"""Снимки разборов новых попыток квиза."""

import sqlalchemy as sa
from alembic import op

revision = "a31679de14ac"
down_revision = "c4e8a1b2d3f4"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "quiz_attempt_reviews",
        sa.Column(
            "attempt_id",
            sa.BigInteger(),
            sa.ForeignKey("quiz_attempts.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("questions", sa.JSON(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("quiz_attempt_reviews")
