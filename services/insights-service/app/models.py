"""Read-only ORM models.

The HTTP endpoints use SQL aggregation (see queries.py). These mapped classes
exist for the Python-aggregation baseline in scripts/benchmark_insights.py.
"""

from __future__ import annotations

from datetime import date

from sqlalchemy import BigInteger, Date, ForeignKey, Integer, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class Book(Base):
    __tablename__ = "books"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    subjects: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)


class Shelf(Base):
    __tablename__ = "shelves"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    slug: Mapped[str] = mapped_column(Text, nullable=False)


class ShelfItem(Base):
    __tablename__ = "shelf_items"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    book_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("books.id"), nullable=False)
    shelf_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("shelves.id"), nullable=False)

    book: Mapped[Book] = relationship(lazy="joined")
    shelf: Mapped[Shelf] = relationship(lazy="joined")


class ReadingLog(Base):
    __tablename__ = "reading_logs"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    shelf_item_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("shelf_items.id"), nullable=False
    )
    log_date: Mapped[date] = mapped_column(Date, nullable=False)
    pages_read: Mapped[int] = mapped_column(Integer, nullable=False)
