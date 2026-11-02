"""initial schema

Revision ID: 0001
Revises:
Create Date: 2026-11-01
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "books",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column("external_key", sa.Text(), nullable=False, unique=True),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("authors", sa.Text(), nullable=False, server_default=""),
        sa.Column("first_publish_year", sa.Integer(), nullable=True),
        sa.Column("page_count", sa.Integer(), nullable=True),
        sa.Column(
            "subjects",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column("cover_id", sa.Integer(), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("source", sa.Text(), nullable=False, server_default="seed"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.CheckConstraint("page_count IS NULL OR page_count > 0", name="books_page_count_pos"),
    )
    op.create_index("ix_books_title_lower", "books", [sa.text("lower(title)")])

    op.create_table(
        "shelves",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column("slug", sa.Text(), nullable=False, unique=True),
        sa.Column("name", sa.Text(), nullable=False, unique=True),
        sa.Column("position", sa.Integer(), nullable=False, server_default="0"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )

    op.create_table(
        "shelf_items",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column(
            "book_id",
            sa.BigInteger(),
            sa.ForeignKey("books.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column(
            "shelf_id",
            sa.BigInteger(),
            sa.ForeignKey("shelves.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.create_index("ix_shelf_items_shelf_id", "shelf_items", ["shelf_id"])

    op.create_table(
        "reading_logs",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column(
            "shelf_item_id",
            sa.BigInteger(),
            sa.ForeignKey("shelf_items.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("log_date", sa.Date(), nullable=False),
        sa.Column("pages_read", sa.Integer(), nullable=False),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.CheckConstraint("pages_read > 0", name="reading_logs_pages_pos"),
        sa.UniqueConstraint("shelf_item_id", "log_date", name="reading_logs_item_date_key"),
    )
    op.create_index("ix_reading_logs_log_date", "reading_logs", ["log_date"])

    op.execute(
        """
        INSERT INTO shelves (slug, name, position) VALUES
            ('want-to-read', 'Want to Read', 1),
            ('reading', 'Reading', 2),
            ('finished', 'Finished', 3)
        ON CONFLICT (slug) DO NOTHING
        """
    )


def downgrade() -> None:
    op.drop_table("reading_logs")
    op.drop_table("shelf_items")
    op.drop_table("shelves")
    op.drop_index("ix_books_title_lower", table_name="books")
    op.drop_table("books")
