"""wishlist sections

Revision ID: d4e2a8c5b1f3
Revises: c3b1f0a7d9e2
Create Date: 2026-12-16 16:30:00
"""
from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "d4e2a8c5b1f3"
down_revision: str | None = "c3b1f0a7d9e2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    existing = set(sa.inspect(op.get_bind()).get_table_names())
    if "wishlist_sections" not in existing:
        op.create_table(
            "wishlist_sections",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column(
                "wishlist_id",
                sa.Integer(),
                sa.ForeignKey("wishlists.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("title", sa.String(length=100), nullable=False),
            sa.Column("position", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index(
            "ix_wishlist_sections_wishlist_id", "wishlist_sections", ["wishlist_id"]
        )
    if "wishlist_section_items" not in existing:
        op.create_table(
            "wishlist_section_items",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column(
                "section_id",
                sa.Integer(),
                sa.ForeignKey("wishlist_sections.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "wish_id",
                sa.Integer(),
                sa.ForeignKey("wishes.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("position", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("added_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint("section_id", "wish_id", name="uq_section_wish"),
        )
        op.create_index(
            "ix_wishlist_section_items_section_id",
            "wishlist_section_items",
            ["section_id"],
        )
        op.create_index(
            "ix_wishlist_section_items_wish_id", "wishlist_section_items", ["wish_id"]
        )


def downgrade() -> None:
    existing = set(sa.inspect(op.get_bind()).get_table_names())
    if "wishlist_section_items" in existing:
        op.drop_table("wishlist_section_items")
    if "wishlist_sections" in existing:
        op.drop_table("wishlist_sections")
