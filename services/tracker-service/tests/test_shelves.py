from __future__ import annotations

from collections.abc import Callable

from fastapi.testclient import TestClient


def test_health(client: TestClient) -> None:
    assert client.get("/health").json() == {"status": "ok", "service": "tracker-service"}


def test_lists_default_shelves(client: TestClient) -> None:
    shelves = client.get("/api/tracker/shelves").json()
    assert [shelf["slug"] for shelf in shelves] == ["want-to-read", "reading", "finished"]
    assert all(shelf["item_count"] == 0 for shelf in shelves)


def test_create_and_rename_shelf(client: TestClient) -> None:
    created = client.post("/api/tracker/shelves", json={"name": "Slow Reads"})
    assert created.status_code == 201
    shelf = created.json()
    assert shelf["slug"] == "slow-reads"

    renamed = client.patch(
        f"/api/tracker/shelves/{shelf['id']}", json={"name": "Very Slow Reads", "position": 4}
    )
    assert renamed.status_code == 200
    assert renamed.json()["name"] == "Very Slow Reads"
    assert renamed.json()["position"] == 4


def test_duplicate_shelf_name_is_rejected(client: TestClient) -> None:
    client.post("/api/tracker/shelves", json={"name": "Slow Reads"})
    assert client.post("/api/tracker/shelves", json={"name": "slow reads"}).status_code == 400


def test_shelf_validation_errors(client: TestClient) -> None:
    assert client.post("/api/tracker/shelves", json={"name": ""}).status_code == 400
    assert client.patch("/api/tracker/shelves/1", json={"name": "x"}).status_code == 400


def test_default_shelf_cannot_be_deleted(client: TestClient) -> None:
    assert client.delete("/api/tracker/shelves/2").status_code == 400


def test_delete_custom_shelf(client: TestClient) -> None:
    shelf = client.post("/api/tracker/shelves", json={"name": "Someday"}).json()
    assert client.delete(f"/api/tracker/shelves/{shelf['id']}").status_code == 204
    assert client.delete(f"/api/tracker/shelves/{shelf['id']}").status_code == 404


def test_shelf_counts_include_items(client: TestClient, add_book: Callable[..., int]) -> None:
    book_id = add_book()
    client.post("/api/tracker/items", json={"book_id": book_id, "shelf_slug": "reading"})
    shelves = {shelf["slug"]: shelf for shelf in client.get("/api/tracker/shelves").json()}
    assert shelves["reading"]["item_count"] == 1
