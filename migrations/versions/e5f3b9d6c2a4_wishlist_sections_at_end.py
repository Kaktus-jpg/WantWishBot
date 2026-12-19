"""wishlist sections at end

Revision ID: e5f3b9d6c2a4
Revises: d4e2a8c5b1f3
Create Date: 2026-12-20 02:30:00
"""
from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "e5f3b9d6c2a4"
down_revision: str | None = "d4e2a8c5b1f3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _columns() -> set[str]:
    inspector = sa.inspect(op.get_bind())
    return {c["name"] for c in inspector.get_columns("wishlists")}


def upgrade() -> None:
    if "sections_at_end" not in _columns():
        op.add_column(
            "wishlists",
            sa.Column(
                "sections_at_end",
                sa.Boolean(),
                nullable=False,
                server_default=sa.false(),
            ),
        )


def downgrade() -> None:
    if "sections_at_end" in _columns():
        with op.batch_alter_table("wishlists") as batch:
            batch.drop_column("sections_at_end")
