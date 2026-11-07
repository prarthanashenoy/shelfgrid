from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Book
from app.openlibrary import BookRecord


def upsert_books(session: Session, records: list[BookRecord]) -> list[Book]:
    """Insert new books and refresh metadata for keys we already store."""
    if not records:
        return []

    keys = [record.external_key for record in records]
    existing = {
        book.external_key: book
        for book in session.scalars(select(Book).where(Book.external_key.in_(keys)))
    }

    saved: list[Book] = []
    for record in records:
        book = existing.get(record.external_key)
        if book is None:
            book = Book(external_key=record.external_key, title=record.title)
            session.add(book)
        book.title = record.title
        book.authors = record.authors
        book.first_publish_year = record.first_publish_year
        book.page_count = record.page_count
        book.subjects = record.subjects
        book.cover_id = record.cover_id
        book.source = record.source
        if record.description:
            book.description = record.description
        saved.append(book)

    session.commit()
    for book in saved:
        session.refresh(book)
    return saved


def get_book(session: Session, book_id: int) -> Book | None:
    return session.get(Book, book_id)
