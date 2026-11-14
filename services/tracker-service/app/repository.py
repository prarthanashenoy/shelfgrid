from __future__ import annotations

from collections.abc import Sequence
from datetime import date

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session, selectinload

from app.models import Book, ReadingLog, Shelf, ShelfItem
from app.schemas import BookSummary, ReadingLogOut, ShelfItemOut, ShelfOut


class TrackerError(Exception):
    """Business rule violation that maps to a 400 response."""


def _shelf_by_slug(session: Session, slug: str) -> Shelf:
    shelf = session.scalar(select(Shelf).where(Shelf.slug == slug))
    if shelf is None:
        raise LookupError(f"shelf '{slug}' does not exist")
    return shelf


def list_shelves(session: Session) -> list[ShelfOut]:
    counts = (
        select(
            Shelf.id,
            Shelf.slug,
            Shelf.name,
            Shelf.position,
            func.count(ShelfItem.id).label("item_count"),
            func.coalesce(func.sum(ReadingLog.pages_read), 0).label("pages_read"),
        )
        .outerjoin(ShelfItem, ShelfItem.shelf_id == Shelf.id)
        .outerjoin(ReadingLog, ReadingLog.shelf_item_id == ShelfItem.id)
        .group_by(Shelf.id)
        .order_by(Shelf.position, Shelf.id)
    )
    return [
        ShelfOut(
            id=row.id,
            slug=row.slug,
            name=row.name,
            position=row.position,
            item_count=int(row.item_count),
            pages_read=int(row.pages_read),
        )
        for row in session.execute(counts)
    ]


def create_shelf(session: Session, name: str) -> ShelfOut:
    slug = name.strip().lower().replace(" ", "-")
    if session.scalar(select(Shelf).where(Shelf.slug == slug)) is not None:
        raise TrackerError(f"shelf '{slug}' already exists")
    position = session.scalar(select(func.coalesce(func.max(Shelf.position), 0))) or 0
    shelf = Shelf(slug=slug, name=name.strip(), position=int(position) + 1)
    session.add(shelf)
    session.commit()
    session.refresh(shelf)
    return ShelfOut(
        id=shelf.id,
        slug=shelf.slug,
        name=shelf.name,
        position=shelf.position,
        item_count=0,
        pages_read=0,
    )


def update_shelf(session: Session, shelf_id: int, name: str, position: int) -> ShelfOut:
    shelf = session.get(Shelf, shelf_id)
    if shelf is None:
        raise LookupError("shelf not found")
    shelf.name = name.strip()
    shelf.position = position
    session.commit()
    for entry in list_shelves(session):
        if entry.id == shelf.id:
            return entry
    raise LookupError("shelf not found")


def delete_shelf(session: Session, shelf_id: int) -> None:
    shelf = session.get(Shelf, shelf_id)
    if shelf is None:
        raise LookupError("shelf not found")
    if shelf.slug in {"want-to-read", "reading", "finished"}:
        raise TrackerError("default shelves cannot be deleted")
    session.delete(shelf)
    session.commit()


def _item_out(item: ShelfItem, include_logs: bool) -> ShelfItemOut:
    logs = sorted(item.logs, key=lambda log: log.log_date, reverse=True)
    return ShelfItemOut(
        id=item.id,
        shelf_id=item.shelf_id,
        shelf_slug=item.shelf.slug,
        created_at=item.created_at.isoformat(),
        book=BookSummary.model_validate(item.book),
        pages_read=sum(log.pages_read for log in logs),
        last_logged_on=logs[0].log_date if logs else None,
        logs=[ReadingLogOut.model_validate(log) for log in logs] if include_logs else [],
    )


def _load_items(session: Session, statement: Select[ShelfItem]) -> Sequence[ShelfItem]:
    return list(
        session.scalars(
            statement.options(
                selectinload(ShelfItem.book),
                selectinload(ShelfItem.shelf),
                selectinload(ShelfItem.logs),
            )
        )
        .unique()
        .all()
    )


def list_items(session: Session, shelf_slug: str | None = None) -> list[ShelfItemOut]:
    statement = select(ShelfItem).join(Shelf)
    if shelf_slug:
        statement = statement.where(Shelf.slug == shelf_slug)
    statement = statement.order_by(Shelf.position, ShelfItem.created_at.desc())
    return [_item_out(item, include_logs=False) for item in _load_items(session, statement)]


def get_item(session: Session, item_id: int) -> ShelfItemOut:
    item = next(iter(_load_items(session, select(ShelfItem).where(ShelfItem.id == item_id))), None)
    if item is None:
        raise LookupError("shelf item not found")
    return _item_out(item, include_logs=True)


def create_item(session: Session, book_id: int, shelf_slug: str) -> ShelfItemOut:
    shelf = _shelf_by_slug(session, shelf_slug)
    if session.get(Book, book_id) is None:
        raise LookupError("book not found")
    if session.scalar(select(ShelfItem).where(ShelfItem.book_id == book_id)) is not None:
        raise TrackerError("book is already on a shelf")
    item = ShelfItem(book_id=book_id, shelf_id=shelf.id)
    session.add(item)
    session.commit()
    return get_item(session, item.id)


def move_item(session: Session, item_id: int, shelf_slug: str) -> ShelfItemOut:
    item = session.get(ShelfItem, item_id)
    if item is None:
        raise LookupError("shelf item not found")
    item.shelf_id = _shelf_by_slug(session, shelf_slug).id
    session.commit()
    return get_item(session, item_id)


def delete_item(session: Session, item_id: int) -> None:
    item = session.get(ShelfItem, item_id)
    if item is None:
        raise LookupError("shelf item not found")
    session.delete(item)
    session.commit()


def create_log(
    session: Session,
    shelf_item_id: int,
    log_date: date,
    pages_read: int,
    note: str | None,
) -> ReadingLogOut:
    if session.get(ShelfItem, shelf_item_id) is None:
        raise LookupError("shelf item not found")
    if log_date > date.today():
        raise TrackerError("log date cannot be in the future")
    existing = session.scalar(
        select(ReadingLog).where(
            ReadingLog.shelf_item_id == shelf_item_id,
            ReadingLog.log_date == log_date,
        )
    )
    if existing is not None:
        raise TrackerError("a log already exists for that date; update it instead")
    log = ReadingLog(
        shelf_item_id=shelf_item_id,
        log_date=log_date,
        pages_read=pages_read,
        note=note,
    )
    session.add(log)
    session.commit()
    session.refresh(log)
    return ReadingLogOut.model_validate(log)


def update_log(
    session: Session, log_id: int, pages_read: int | None, note: str | None
) -> ReadingLogOut:
    log = session.get(ReadingLog, log_id)
    if log is None:
        raise LookupError("reading log not found")
    if pages_read is not None:
        log.pages_read = pages_read
    if note is not None:
        log.note = note
    session.commit()
    session.refresh(log)
    return ReadingLogOut.model_validate(log)


def delete_log(session: Session, log_id: int) -> None:
    log = session.get(ReadingLog, log_id)
    if log is None:
        raise LookupError("reading log not found")
    session.delete(log)
    session.commit()


def recent_logs(session: Session, limit: int) -> list[ReadingLogOut]:
    statement = select(ReadingLog).order_by(ReadingLog.log_date.desc(), ReadingLog.id.desc())
    return [ReadingLogOut.model_validate(log) for log in session.scalars(statement.limit(limit))]
