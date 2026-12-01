from __future__ import annotations

import itertools
import json
import os
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, text

ROOT = Path(__file__).resolve().parents[3]
TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+psycopg://shelfgrid:shelfgrid@localhost:5432/shelfgrid_test"
)
os.environ["DATABASE_URL"] = TEST_DATABASE_URL

DEFAULT_SHELVES = (
    ("want-to-read", "Want to Read", 1),
    ("reading", "Reading", 2),
    ("finished", "Finished", 3),
)

INSERT_BOOK = text(
    """
    INSERT INTO books (external_key, title, authors, page_count, subjects, source)
    VALUES (:external_key, :title, :authors, :page_count, CAST(:subjects AS jsonb), 'seed')
    RETURNING id
    """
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


@pytest.fixture
def add_book(engine: Engine) -> Callable[..., int]:
    counter = itertools.count(1)

    def _add(
        title: str = "Dune",
        authors: str = "Frank Herbert",
        page_count: int | None = 412,
        subjects: list[str] | None = None,
    ) -> int:
        with engine.begin() as conn:
            return conn.execute(
                INSERT_BOOK,
                {
                    "external_key": f"OL{next(counter)}W",
                    "title": title,
                    "authors": authors,
                    "page_count": page_count,
                    "subjects": json.dumps(subjects or ["Fiction"]),
                },
            ).scalar_one()

    return _add
