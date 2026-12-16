"""wish folders

Revision ID: c3b1f0a7d9e2
Revises: 48a4dd6b4cde
Create Date: 2026-12-16 11:00:00
"""
from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "c3b1f0a7d9e2"
down_revision: str | None = "48a4dd6b4cde"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    existing = set(sa.inspect(op.get_bind()).get_table_names())
    if "wish_folders" not in existing:
        op.create_table(
            "wish_folders",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column(
                "owner_id",
                sa.Integer(),
                sa.ForeignKey("users.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("title", sa.String(length=100), nullable=False),
            sa.Column("position", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_wish_folders_owner_id", "wish_folders", ["owner_id"])
    if "wish_folder_items" not in existing:
        op.create_table(
            "wish_folder_items",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column(
                "folder_id",
                sa.Integer(),
                sa.ForeignKey("wish_folders.id", ondelete="CASCADE"),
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
            sa.UniqueConstraint("folder_id", "wish_id", name="uq_folder_wish"),
        )
        op.create_index(
            "ix_wish_folder_items_folder_id", "wish_folder_items", ["folder_id"]
        )
        op.create_index(
            "ix_wish_folder_items_wish_id", "wish_folder_items", ["wish_id"]
        )


def downgrade() -> None:
    existing = set(sa.inspect(op.get_bind()).get_table_names())
    if "wish_folder_items" in existing:
        op.drop_table("wish_folder_items")
    if "wish_folders" in existing:
        op.drop_table("wish_folders")
