from __future__ import annotations

from collections.abc import Callable

from fastapi.testclient import TestClient


def _item(client: TestClient, add_book: Callable[..., int]) -> dict:
    book_id = add_book()
    return client.post(
        "/api/tracker/items", json={"book_id": book_id, "shelf_slug": "reading"}
    ).json()


def test_create_log(client: TestClient, add_book: Callable[..., int]) -> None:
    item = _item(client, add_book)
    response = client.post(
        "/api/tracker/logs",
        json={
            "shelf_item_id": item["id"],
            "log_date": "2026-11-05",
            "pages_read": 40,
            "note": "Morning train",
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["pages_read"] == 40
    assert body["note"] == "Morning train"


def test_log_requires_positive_pages(client: TestClient, add_book: Callable[..., int]) -> None:
    item = _item(client, add_book)
    response = client.post(
        "/api/tracker/logs",
        json={"shelf_item_id": item["id"], "log_date": "2026-11-05", "pages_read": 0},
    )
    assert response.status_code == 400


def test_future_log_date_is_rejected(client: TestClient, add_book: Callable[..., int]) -> None:
    item = _item(client, add_book)
    response = client.post(
        "/api/tracker/logs",
        json={"shelf_item_id": item["id"], "log_date": "2099-01-01", "pages_read": 10},
    )
    assert response.status_code == 400
    assert "future" in response.json()["detail"]


def test_second_log_for_same_date_is_rejected(
    client: TestClient, add_book: Callable[..., int]
) -> None:
    item = _item(client, add_book)
    payload = {"shelf_item_id": item["id"], "log_date": "2026-11-05", "pages_read": 10}
    assert client.post("/api/tracker/logs", json=payload).status_code == 201
    assert client.post("/api/tracker/logs", json=payload).status_code == 400


def test_log_for_unknown_item_returns_404(client: TestClient) -> None:
    response = client.post(
        "/api/tracker/logs",
        json={"shelf_item_id": 4242, "log_date": "2026-11-05", "pages_read": 10},
    )
    assert response.status_code == 404


def test_update_and_delete_log(client: TestClient, add_book: Callable[..., int]) -> None:
    item = _item(client, add_book)
    log = client.post(
        "/api/tracker/logs",
        json={"shelf_item_id": item["id"], "log_date": "2026-11-05", "pages_read": 10},
    ).json()

    updated = client.patch(
        f"/api/tracker/logs/{log['id']}", json={"pages_read": 55, "note": "Reread"}
    )
    assert updated.status_code == 200
    assert updated.json()["pages_read"] == 55
    assert updated.json()["note"] == "Reread"

    assert client.delete(f"/api/tracker/logs/{log['id']}").status_code == 204
    missing = client.patch(f"/api/tracker/logs/{log['id']}", json={"pages_read": 1})
    assert missing.status_code == 404


def test_recent_logs_are_newest_first(client: TestClient, add_book: Callable[..., int]) -> None:
    item = _item(client, add_book)
    for day in ("2026-11-01", "2026-11-03", "2026-11-02"):
        client.post(
            "/api/tracker/logs",
            json={"shelf_item_id": item["id"], "log_date": day, "pages_read": 12},
        )

    logs = client.get("/api/tracker/logs", params={"limit": 3}).json()
    assert [log["log_date"] for log in logs] == ["2026-11-03", "2026-11-02", "2026-11-01"]


def test_log_limit_validation(client: TestClient) -> None:
    assert client.get("/api/tracker/logs", params={"limit": 0}).status_code == 400
