from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import Engine

GOLDEN = Path(__file__).resolve().parents[3] / "tests" / "golden"


def test_summary_is_zeroed_on_an_empty_database(client: TestClient) -> None:
    body = client.get("/api/insights/summary").json()
    assert body == {
        "total_books_finished": 0,
        "total_pages_read": 0,
        "books_tracked": 0,
        "pages_last_7_days": 0,
        "log_entries": 0,
    }


def test_by_subject_and_monthly_are_empty(client: TestClient) -> None:
    assert client.get("/api/insights/by-subject").json() == []
    assert client.get("/api/insights/monthly").json() == []


def test_golden_summary_matches_expected(client: TestClient, golden_data: Engine) -> None:
    """Golden totals must match exactly.

    pages_last_7_days is left out of the fixture because it depends on the day
    the suite runs; the fixed dates in golden_logs.json drive every other total.
    """
    expected = json.loads((GOLDEN / "expected_insights.json").read_text(encoding="utf-8"))
    actual = client.get("/api/insights/summary").json()

    for field, value in expected["summary"].items():
        assert actual[field] == value, f"{field} drifted"
    assert isinstance(actual["pages_last_7_days"], int)


def test_golden_subjects_match_expected(client: TestClient, golden_data: Engine) -> None:
    expected = json.loads((GOLDEN / "expected_insights.json").read_text(encoding="utf-8"))
    actual = client.get("/api/insights/by-subject", params={"limit": 30}).json()
    assert actual == expected["by_subject"]


def test_golden_monthly_matches_expected(client: TestClient, golden_data: Engine) -> None:
    expected = json.loads((GOLDEN / "expected_insights.json").read_text(encoding="utf-8"))
    actual = client.get("/api/insights/monthly", params={"months": 24}).json()
    assert actual == expected["monthly"]


def test_monthly_is_ordered_oldest_first(client: TestClient, golden_data: Engine) -> None:
    months = [row["month"] for row in client.get("/api/insights/monthly").json()]
    assert months == sorted(months)


def test_monthly_limit(client: TestClient, golden_data: Engine) -> None:
    assert len(client.get("/api/insights/monthly", params={"months": 1}).json()) == 1


def test_query_parameters_are_validated(client: TestClient) -> None:
    assert client.get("/api/insights/monthly", params={"months": 0}).status_code == 400
    assert client.get("/api/insights/by-subject", params={"limit": 99}).status_code == 400
