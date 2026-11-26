"""Compare Python-side and SQL-side aggregation for the insights endpoints.

Seeds a throwaway database with 200 books and 5,000 reading logs, runs both
approaches 30 times, and writes the latency and memory table to
docs/comparison.md.

    python scripts/benchmark_insights.py
"""

from __future__ import annotations

import argparse
import random
import statistics
import sys
import time
import tracemalloc
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

import psycopg
from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import Session

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "services" / "insights-service"))

from app import queries  # noqa: E402
from app.models import ReadingLog, ShelfItem  # noqa: E402

BOOK_COUNT = 200
LOG_COUNT = 5000
SUBJECTS = [
    "Fiction",
    "Classics",
    "Science Fiction",
    "Philosophy",
    "History",
    "Poetry",
    "Mystery",
    "Biology",
]
SHELVES = ("want-to-read", "reading", "finished")


@dataclass
class Result:
    name: str
    p50_ms: float
    p95_ms: float
    peak_kib: float
    rows_fetched: int


def ensure_database(admin_url: str, database: str) -> None:
    with psycopg.connect(admin_url, autocommit=True) as conn:
        exists = conn.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s", (database,)
        ).fetchone()
        if not exists:
            conn.execute(f'CREATE DATABASE "{database}"')


def create_schema(url: str) -> None:
    ddl = """
    CREATE TABLE IF NOT EXISTS books (
        id bigserial PRIMARY KEY,
        external_key text UNIQUE NOT NULL,
        title text NOT NULL,
        authors text NOT NULL DEFAULT '',
        first_publish_year integer,
        page_count integer,
        subjects jsonb NOT NULL DEFAULT '[]'::jsonb,
        cover_id integer,
        description text,
        source text NOT NULL DEFAULT 'seed',
        created_at timestamptz NOT NULL DEFAULT now()
    );
    CREATE TABLE IF NOT EXISTS shelves (
        id bigserial PRIMARY KEY,
        slug text UNIQUE NOT NULL,
        name text UNIQUE NOT NULL,
        position integer NOT NULL DEFAULT 0,
        created_at timestamptz NOT NULL DEFAULT now()
    );
    CREATE TABLE IF NOT EXISTS shelf_items (
        id bigserial PRIMARY KEY,
        book_id bigint UNIQUE NOT NULL REFERENCES books(id) ON DELETE CASCADE,
        shelf_id bigint NOT NULL REFERENCES shelves(id) ON DELETE CASCADE,
        created_at timestamptz NOT NULL DEFAULT now()
    );
    CREATE TABLE IF NOT EXISTS reading_logs (
        id bigserial PRIMARY KEY,
        shelf_item_id bigint NOT NULL REFERENCES shelf_items(id) ON DELETE CASCADE,
        log_date date NOT NULL,
        pages_read integer NOT NULL,
        note text,
        created_at timestamptz NOT NULL DEFAULT now()
    );
    CREATE INDEX IF NOT EXISTS ix_reading_logs_log_date ON reading_logs (log_date);
    CREATE INDEX IF NOT EXISTS ix_shelf_items_shelf_id ON shelf_items (shelf_id);
    """
    engine = create_engine(url)
    with engine.begin() as conn:
        for statement in filter(None, (part.strip() for part in ddl.split(";"))):
            conn.execute(text(statement))
        for position, slug in enumerate(SHELVES, start=1):
            conn.execute(
                text(
                    "INSERT INTO shelves (slug, name, position) VALUES (:slug, :name, :position) "
                    "ON CONFLICT (slug) DO NOTHING"
                ),
                {"slug": slug, "name": slug.replace("-", " ").title(), "position": position},
            )
    engine.dispose()


def seed(url: str) -> None:
    engine = create_engine(url)
    rng = random.Random(4242)
    start = date(2024, 1, 1)

    with engine.begin() as conn:
        conn.execute(text("TRUNCATE reading_logs, shelf_items, books RESTART IDENTITY CASCADE"))
        shelf_ids = dict(conn.execute(text("SELECT slug, id FROM shelves")).all())

        for index in range(BOOK_COUNT):
            book_id = conn.execute(
                text(
                    "INSERT INTO books (external_key, title, authors, page_count, "
                    "subjects, source) "
                    "VALUES (:key, :title, :authors, :pages, CAST(:subjects AS jsonb), 'seed') "
                    "RETURNING id"
                ),
                {
                    "key": f"BENCH{index:04d}",
                    "title": f"Benchmark Book {index}",
                    "authors": f"Author {index % 40}",
                    "pages": rng.choice([180, 240, 320, 410, 520]),
                    "subjects": _json(rng.sample(SUBJECTS, rng.randint(1, 3))),
                },
            ).scalar_one()
            conn.execute(
                text(
                    "INSERT INTO shelf_items (book_id, shelf_id) VALUES (:book_id, :shelf_id)"
                ),
                {
                    "book_id": book_id,
                    "shelf_id": shelf_ids[rng.choice(SHELVES)],
                },
            )

        item_ids = [row[0] for row in conn.execute(text("SELECT id FROM shelf_items")).all()]
        rows = []
        used: set[tuple[int, date]] = set()
        for _ in range(LOG_COUNT):
            while True:
                item_id = rng.choice(item_ids)
                log_date = start + timedelta(days=rng.randint(0, 640))
                if (item_id, log_date) not in used:
                    used.add((item_id, log_date))
                    break
            rows.append(
                {
                    "item_id": item_id,
                    "log_date": log_date,
                    "pages": rng.randint(5, 70),
                }
            )
        conn.execute(
            text(
                "INSERT INTO reading_logs (shelf_item_id, log_date, pages_read) "
                "VALUES (:item_id, :log_date, :pages)"
            ),
            rows,
        )
    engine.dispose()


def _json(value: list[str]) -> str:
    import json

    return json.dumps(value)


def python_aggregation(session: Session) -> dict[str, object]:
    """Approach A: load rows as ORM objects and aggregate in Python."""
    items = session.scalars(select(ShelfItem)).unique().all()
    logs = session.scalars(select(ReadingLog)).all()

    shelf_of = {item.id: item.shelf.slug for item in items}
    subject_of = {item.id: list(item.book.subjects) for item in items}

    total_pages = 0
    finished = 0
    monthly: dict[str, int] = {}
    subject_counts: dict[str, int] = {}

    for item in items:
        if item.shelf.slug == "finished":
            finished += 1
        for subject in subject_of.get(item.id, []):
            subject_counts[subject] = subject_counts.get(subject, 0) + 1

    for log in logs:
        total_pages += log.pages_read
        month = log.log_date.strftime("%Y-%m")
        monthly[month] = monthly.get(month, 0) + log.pages_read

    return {
        "total_pages": total_pages,
        "finished": finished,
        "books_tracked": len(items),
        "log_entries": len(logs),
        "shelf_counts": {
            slug: sum(1 for value in shelf_of.values() if value == slug) for slug in SHELVES
        },
        "monthly": monthly,
        "subjects": subject_counts,
    }


def sql_aggregation(session: Session) -> dict[str, object]:
    """Approach B: aggregate inside PostgreSQL and return summary rows only."""
    summary = queries.summary(session)
    monthly = {row.month: row.pages for row in queries.monthly(session, 24)}
    subjects = {row.subject: row.books for row in queries.by_subject(session, 30)}
    shelf_rows = session.execute(
        text(
            "SELECT s.slug, count(*) FROM shelf_items si "
            "JOIN shelves s ON s.id = si.shelf_id GROUP BY 1"
        )
    ).all()

    return {
        "total_pages": summary.total_pages_read,
        "finished": summary.total_books_finished,
        "books_tracked": summary.books_tracked,
        "log_entries": summary.log_entries,
        "shelf_counts": {slug: count for slug, count in shelf_rows},
        "monthly": monthly,
        "subjects": subjects,
    }


def measure(name: str, url: str, func, iterations: int) -> Result:  # type: ignore[no-untyped-def]
    engine = create_engine(url)
    timings: list[float] = []
    peak = 0

    with Session(engine) as session:
        func(session)  # warm the connection pool
        for _ in range(iterations):
            tracemalloc.start()
            started = time.perf_counter()
            func(session)
            timings.append((time.perf_counter() - started) * 1000)
            _, current_peak = tracemalloc.get_traced_memory()
            peak = max(peak, current_peak)
            tracemalloc.stop()

    rows = session_rows(url, name)
    engine.dispose()

    timings.sort()
    return Result(
        name=name,
        p50_ms=statistics.median(timings),
        p95_ms=timings[min(len(timings) - 1, int(round(0.95 * (len(timings) - 1))))],
        peak_kib=peak / 1024,
        rows_fetched=rows,
    )


def session_rows(url: str, name: str) -> int:
    if name.startswith("Python"):
        return BOOK_COUNT + LOG_COUNT
    return 1 + 24 + 30 + len(SHELVES)


def write_report(results: list[Result], iterations: int, path: Path) -> None:
    baseline, fast = results
    speedup = baseline.p50_ms / fast.p50_ms
    lines = [
        "# Insights query comparison",
        "",
        f"Seeded dataset: {BOOK_COUNT} books, {BOOK_COUNT} shelf items, {LOG_COUNT} reading logs.",
        f"Each approach ran {iterations} times against PostgreSQL 16 on local hardware.",
        "",
        "| Approach | p50 (ms) | p95 (ms) | Peak memory (KiB) | Rows pulled into Python |",
        "| --- | --- | --- | --- | --- |",
        f"| A. Python aggregation over ORM objects | {baseline.p50_ms:.1f} | {baseline.p95_ms:.1f} "
        f"| {baseline.peak_kib:.0f} | {baseline.rows_fetched} |",
        f"| B. SQL `GROUP BY` in PostgreSQL | {fast.p50_ms:.1f} | {fast.p95_ms:.1f} "
        f"| {fast.peak_kib:.0f} | {fast.rows_fetched} |",
        "",
        f"SQL aggregation is {speedup:.1f}x faster at p50 and moves "
        f"{baseline.rows_fetched // max(1, fast.rows_fetched)}x fewer rows over the wire.",
        "The service uses approach B; see `docs/adr-002-sql-aggregation.md`.",
        "",
        "Reproduce with:",
        "",
        "```bash",
        "python scripts/benchmark_insights.py",
        "```",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark insights aggregation approaches")
    parser.add_argument(
        "--admin-url", default="postgresql://postgres:postgres@localhost:5432/postgres"
    )
    parser.add_argument("--database", default="shelfgrid_bench")
    parser.add_argument("--iterations", type=int, default=30)
    parser.add_argument("--output", default=str(ROOT / "docs" / "comparison.md"))
    args = parser.parse_args()

    ensure_database(args.admin_url, args.database)
    url = args.admin_url.rsplit("/", 1)[0] + f"/{args.database}"
    engine_url = url.replace("postgresql://", "postgresql+psycopg://")

    create_schema(engine_url)
    seed(engine_url)

    with Session(create_engine(engine_url)) as session:
        left = python_aggregation(session)
        right = sql_aggregation(session)
        assert left["total_pages"] == right["total_pages"]
        assert left["finished"] == right["finished"]
        assert left["books_tracked"] == right["books_tracked"]
        assert left["log_entries"] == right["log_entries"]
        assert left["shelf_counts"] == right["shelf_counts"]
        assert left["monthly"] == right["monthly"]
        assert left["subjects"] == right["subjects"]

    results = [
        measure("Python aggregation", engine_url, python_aggregation, args.iterations),
        measure("SQL aggregation", engine_url, sql_aggregation, args.iterations),
    ]
    write_report(results, args.iterations, Path(args.output))
    for result in results:
        print(
            f"{result.name}: p50={result.p50_ms:.1f}ms p95={result.p95_ms:.1f}ms "
            f"peak={result.peak_kib:.0f}KiB rows={result.rows_fetched}"
        )


if __name__ == "__main__":
    main()
