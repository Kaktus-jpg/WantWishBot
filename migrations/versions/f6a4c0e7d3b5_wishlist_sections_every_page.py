"""wishlist sections every page

Revision ID: f6a4c0e7d3b5
Revises: e5f3b9d6c2a4
Create Date: 2026-12-20 14:10:00
"""
from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "f6a4c0e7d3b5"
down_revision: str | None = "e5f3b9d6c2a4"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _columns() -> set[str]:
    inspector = sa.inspect(op.get_bind())
    return {c["name"] for c in inspector.get_columns("wishlists")}


def upgrade() -> None:
    if "sections_every_page" not in _columns():
        op.add_column(
            "wishlists",
            sa.Column(
                "sections_every_page",
                sa.Boolean(),
                nullable=False,
                server_default=sa.true(),
            ),
        )


def downgrade() -> None:
    if "sections_every_page" in _columns():
        with op.batch_alter_table("wishlists") as batch:
            batch.drop_column("sections_every_page")
