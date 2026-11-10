from __future__ import annotations

import os
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

ROOT = Path(__file__).resolve().parents[3]
TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+psycopg://shelfgrid:shelfgrid@localhost:5432/shelfgrid_test"
)
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ.setdefault("SEED_BOOKS_PATH", str(ROOT / "data" / "seed_books.json"))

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


@pytest.fixture(autouse=True)
def empty_tables():
    yield
    engine = create_engine(TEST_DATABASE_URL)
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
    engine.dispose()


@pytest.fixture
def client() -> TestClient:
    from app.main import create_app

    with TestClient(create_app()) as test_client:
        yield test_client
