from __future__ import annotations

from collections.abc import Callable

from fastapi.testclient import TestClient


def _add_item(client: TestClient, book_id: int, shelf: str = "reading") -> dict:
    response = client.post("/api/tracker/items", json={"book_id": book_id, "shelf_slug": shelf})
    assert response.status_code == 201
    return response.json()


def test_add_book_to_shelf(client: TestClient, add_book: Callable[..., int]) -> None:
    book_id = add_book(title="Dune")
    item = _add_item(client, book_id)
    assert item["shelf_slug"] == "reading"
    assert item["book"]["title"] == "Dune"
    assert item["pages_read"] == 0
    assert item["logs"] == []


def test_book_can_only_be_on_one_shelf(
    client: TestClient, add_book: Callable[..., int]
) -> None:
    book_id = add_book()
    _add_item(client, book_id)
    duplicate = client.post(
        "/api/tracker/items", json={"book_id": book_id, "shelf_slug": "finished"}
    )
    assert duplicate.status_code == 400


def test_unknown_book_or_shelf_returns_404(
    client: TestClient, add_book: Callable[..., int]
) -> None:
    unknown_book = client.post(
        "/api/tracker/items", json={"book_id": 9999, "shelf_slug": "reading"}
    )
    assert unknown_book.status_code == 404
    book_id = add_book()
    unknown_shelf = client.post(
        "/api/tracker/items", json={"book_id": book_id, "shelf_slug": "no-such-shelf"}
    )
    assert unknown_shelf.status_code == 404


def test_item_payload_validation(client: TestClient) -> None:
    zero_book = client.post("/api/tracker/items", json={"book_id": 0, "shelf_slug": "reading"})
    missing_book = client.post("/api/tracker/items", json={"shelf_slug": "reading"})
    assert zero_book.status_code == 400
    assert missing_book.status_code == 400


def test_move_item_between_shelves(client: TestClient, add_book: Callable[..., int]) -> None:
    item = _add_item(client, add_book())
    moved = client.patch(f"/api/tracker/items/{item['id']}", json={"shelf_slug": "finished"})
    assert moved.status_code == 200
    assert moved.json()["shelf_slug"] == "finished"


def test_list_items_filtered_by_shelf(client: TestClient, add_book: Callable[..., int]) -> None:
    _add_item(client, add_book(title="Dune"), "reading")
    _add_item(client, add_book(title="Neuromancer"), "finished")

    reading = client.get("/api/tracker/items", params={"shelf_slug": "reading"}).json()
    assert [item["book"]["title"] for item in reading] == ["Dune"]
    assert len(client.get("/api/tracker/items").json()) == 2


def test_item_detail_includes_logs(client: TestClient, add_book: Callable[..., int]) -> None:
    item = _add_item(client, add_book())
    client.post(
        "/api/tracker/logs",
        json={"shelf_item_id": item["id"], "log_date": "2026-11-02", "pages_read": 40},
    )

    detail = client.get(f"/api/tracker/items/{item['id']}").json()
    assert detail["pages_read"] == 40
    assert detail["last_logged_on"] == "2026-11-02"
    assert len(detail["logs"]) == 1


def test_delete_item_removes_its_logs(
    client: TestClient, add_book: Callable[..., int]
) -> None:
    item = _add_item(client, add_book())
    client.post(
        "/api/tracker/logs",
        json={"shelf_item_id": item["id"], "log_date": "2026-11-02", "pages_read": 40},
    )
    assert client.delete(f"/api/tracker/items/{item['id']}").status_code == 204
    assert client.get(f"/api/tracker/items/{item['id']}").status_code == 404
    assert client.get("/api/tracker/logs").json() == []
