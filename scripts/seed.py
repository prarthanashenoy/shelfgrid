"""Load the demo catalog, shelves and reading logs into PostgreSQL.

Run after migrations:  python scripts/seed.py
Safe to run more than once; rows are upserted on their natural keys.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from sqlalchemy import create_engine, text

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_URL = "postgresql+psycopg://shelfgrid:shelfgrid@localhost:5432/shelfgrid"

UPSERT_BOOK = text(
    """
    INSERT INTO books (external_key, title, authors, first_publish_year, page_count,
                       subjects, cover_id, description, source)
    VALUES (:external_key, :title, :authors, :first_publish_year, :page_count,
            CAST(:subjects AS jsonb), :cover_id, :description, :source)
    ON CONFLICT (external_key) DO UPDATE SET
        title = EXCLUDED.title,
        authors = EXCLUDED.authors,
        first_publish_year = EXCLUDED.first_publish_year,
        page_count = EXCLUDED.page_count,
        subjects = EXCLUDED.subjects,
        cover_id = EXCLUDED.cover_id,
        description = EXCLUDED.description,
        source = EXCLUDED.source
    RETURNING id
    """
)

UPSERT_ITEM = text(
    """
    INSERT INTO shelf_items (book_id, shelf_id)
    VALUES (:book_id, (SELECT id FROM shelves WHERE slug = :shelf_slug))
    ON CONFLICT (book_id) DO UPDATE SET shelf_id = EXCLUDED.shelf_id
    RETURNING id
    """
)

UPSERT_LOG = text(
    """
    INSERT INTO reading_logs (shelf_item_id, log_date, pages_read, note)
    VALUES (:shelf_item_id, CAST(:log_date AS date), :pages_read, :note)
    ON CONFLICT (shelf_item_id, log_date) DO UPDATE SET
        pages_read = EXCLUDED.pages_read,
        note = EXCLUDED.note
    """
)


def seed(database_url: str, data_dir: Path) -> tuple[int, int, int]:
    books = json.loads((data_dir / "seed_books.json").read_text(encoding="utf-8"))
    logs = json.loads((data_dir / "seed_logs.json").read_text(encoding="utf-8"))

    engine = create_engine(database_url)
    with engine.begin() as conn:
        book_ids: dict[str, int] = {}
        for book in books:
            book_ids[book["external_key"]] = conn.execute(
                UPSERT_BOOK,
                {
                    "external_key": book["external_key"],
                    "title": book["title"],
                    "authors": book.get("authors", ""),
                    "first_publish_year": book.get("first_publish_year"),
                    "page_count": book.get("page_count"),
                    "subjects": json.dumps(book.get("subjects", [])),
                    "cover_id": book.get("cover_id"),
                    "description": book.get("description"),
                    "source": book.get("source", "seed"),
                },
            ).scalar_one()

        item_ids: dict[str, int] = {}
        for item in logs["shelf_items"]:
            item_ids[item["book_key"]] = conn.execute(
                UPSERT_ITEM,
                {"book_id": book_ids[item["book_key"]], "shelf_slug": item["shelf"]},
            ).scalar_one()

        for log in logs["logs"]:
            conn.execute(
                UPSERT_LOG,
                {
                    "shelf_item_id": item_ids[log["book_key"]],
                    "log_date": log["log_date"],
                    "pages_read": log["pages_read"],
                    "note": log.get("note"),
                },
            )
    engine.dispose()
    return len(books), len(logs["shelf_items"]), len(logs["logs"])


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed the ShelfGrid database")
    parser.add_argument("--database-url", default=os.environ.get("DATABASE_URL", DEFAULT_URL))
    parser.add_argument("--data-dir", default=str(ROOT / "data"))
    args = parser.parse_args()

    books, items, logs = seed(args.database_url, Path(args.data_dir))
    print(f"seeded {books} books, {items} shelf items, {logs} reading logs")


if __name__ == "__main__":
    main()
