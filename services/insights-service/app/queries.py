"""SQL aggregation for the insights endpoints.

Aggregation happens in PostgreSQL: the browser only ever receives summary rows,
and the query plans stay the same as the log table grows.
"""

from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.schemas import MonthlyOut, SubjectOut, SummaryOut

SUMMARY_SQL = text(
    """
    SELECT
        (SELECT count(*) FROM shelf_items si
           JOIN shelves s ON s.id = si.shelf_id
          WHERE s.slug = 'finished')::int AS total_books_finished,
        (SELECT coalesce(sum(pages_read), 0) FROM reading_logs)::int AS total_pages_read,
        (SELECT count(*) FROM shelf_items)::int AS books_tracked,
        (SELECT coalesce(sum(pages_read), 0) FROM reading_logs
          WHERE log_date >= current_date - 6)::int AS pages_last_7_days,
        (SELECT count(*) FROM reading_logs)::int AS log_entries
    """
)

SUBJECT_SQL = text(
    """
    SELECT subject, count(*)::int AS books, coalesce(sum(pages.pages), 0)::int AS pages
      FROM shelf_items si
      JOIN books b ON b.id = si.book_id
      CROSS JOIN LATERAL jsonb_array_elements_text(b.subjects) AS subject
      LEFT JOIN (
            SELECT shelf_item_id, sum(pages_read) AS pages
              FROM reading_logs
             GROUP BY shelf_item_id
      ) AS pages ON pages.shelf_item_id = si.id
     GROUP BY subject
     ORDER BY books DESC, subject
     LIMIT :limit
    """
)

MONTHLY_SQL = text(
    """
    SELECT to_char(date_trunc('month', log_date), 'YYYY-MM') AS month,
           sum(pages_read)::int AS pages,
           count(*)::int AS entries
      FROM reading_logs
     GROUP BY 1
     ORDER BY 1 DESC
     LIMIT :months
    """
)


def summary(session: Session) -> SummaryOut:
    row = session.execute(SUMMARY_SQL).one()
    return SummaryOut(
        total_books_finished=row.total_books_finished,
        total_pages_read=row.total_pages_read,
        books_tracked=row.books_tracked,
        pages_last_7_days=row.pages_last_7_days,
        log_entries=row.log_entries,
    )


def by_subject(session: Session, limit: int) -> list[SubjectOut]:
    rows = session.execute(SUBJECT_SQL, {"limit": limit}).all()
    return [SubjectOut(subject=row.subject, books=row.books, pages=row.pages) for row in rows]


def monthly(session: Session, months: int) -> list[MonthlyOut]:
    rows = session.execute(MONTHLY_SQL, {"months": months}).all()
    return [
        MonthlyOut(month=row.month, pages=row.pages, entries=row.entries)
        for row in reversed(rows)
    ]
