from __future__ import annotations

import json
import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, text

ROOT = Path(__file__).resolve().parents[3]
GOLDEN = ROOT / "tests" / "golden"
TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+psycopg://shelfgrid:shelfgrid@localhost:5432/shelfgrid_test"
)
os.environ["DATABASE_URL"] = TEST_DATABASE_URL

DEFAULT_SHELVES = (
    ("want-to-read", "Want to Read", 1),
    ("reading", "Reading", 2),
    ("finished", "Finished", 3),
)


@pytest.fixture(scope="session", autouse=True)
def migrated_database() -> None:
    config = Config(str(ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(ROOT / "migrations"))
    config.set_main_option("sqlalchemy.url", TEST_DATABASE_URL)
    command.upgrade(config, "head")


@pytest.fixture
def engine() -> Iterator[Engine]:
    engine = create_engine(TEST_DATABASE_URL)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture(autouse=True)
def empty_tables(engine: Engine):
    yield
    with engine.begin() as conn:
        conn.execute(text("TRUNCATE reading_logs, shelf_items, books RESTART IDENTITY CASCADE"))
        conn.execute(
            text("DELETE FROM shelves WHERE slug NOT IN ('want-to-read', 'reading', 'finished')")
        )
        for slug, name, position in DEFAULT_SHELVES:
            conn.execute(
                text(
                    "INSERT INTO shelves (slug, name, position) VALUES (:slug, :name, :position) "
                    "ON CONFLICT (slug) DO NOTHING"
                ),
                {"slug": slug, "name": name, "position": position},
            )


@pytest.fixture
def client() -> Iterator[TestClient]:
    from app.main import create_app

    with TestClient(create_app()) as test_client:
        yield test_client


def load_golden(engine: Engine) -> None:
    books = json.loads((GOLDEN / "golden_books.json").read_text(encoding="utf-8"))
    logs = json.loads((GOLDEN / "golden_logs.json").read_text(encoding="utf-8"))

    with engine.begin() as conn:
        book_ids: dict[str, int] = {}
        for book in books:
            book_ids[book["external_key"]] = conn.execute(
                text(
                    "INSERT INTO books (external_key, title, authors, first_publish_year, "
                    "page_count, subjects, source) VALUES (:external_key, :title, :authors, "
                    ":first_publish_year, :page_count, CAST(:subjects AS jsonb), :source) "
                    "RETURNING id"
                ),
                {**book, "subjects": json.dumps(book["subjects"])},
            ).scalar_one()

        item_ids: dict[str, int] = {}
        for item in logs["shelf_items"]:
            item_ids[item["book_key"]] = conn.execute(
                text(
                    "INSERT INTO shelf_items (book_id, shelf_id) VALUES "
                    "(:book_id, (SELECT id FROM shelves WHERE slug = :slug)) RETURNING id"
                ),
                {"book_id": book_ids[item["book_key"]], "slug": item["shelf"]},
            ).scalar_one()

        for log in logs["logs"]:
            conn.execute(
                text(
                    "INSERT INTO reading_logs (shelf_item_id, log_date, pages_read, note) "
                    "VALUES (:item_id, CAST(:log_date AS date), :pages_read, :note)"
                ),
                {
                    "item_id": item_ids[log["book_key"]],
                    "log_date": log["log_date"],
                    "pages_read": log["pages_read"],
                    "note": log.get("note"),
                },
            )


@pytest.fixture
def golden_data(engine: Engine) -> Engine:
    load_golden(engine)
    return engine
