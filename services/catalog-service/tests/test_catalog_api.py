from __future__ import annotations

import pytest
from app.openlibrary import BookRecord, OpenLibraryError
from fastapi.testclient import TestClient


def _record(key: str = "OL1W", title: str = "Dune") -> BookRecord:
    return BookRecord(
        external_key=key,
        title=title,
        authors="Frank Herbert",
        first_publish_year=1965,
        page_count=412,
        subjects=["Fiction", "Science Fiction"],
        cover_id=1234,
    )


def test_health(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "catalog-service"}


def test_search_returns_openlibrary_results(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def fake_search(self: object, query: str, limit: int) -> list[BookRecord]:
        assert query == "dune"
        return [_record()]

    monkeypatch.setattr("app.openlibrary.OpenLibraryClient.search", fake_search)

    response = client.get("/api/catalog/search", params={"q": "dune"})
    assert response.status_code == 200
    body = response.json()
    assert body["source"] == "openlibrary"
    assert body["results"][0]["title"] == "Dune"
    assert body["results"][0]["subjects"] == ["Fiction", "Science Fiction"]


def test_repeated_search_updates_instead_of_duplicating(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def fake_search(self: object, query: str, limit: int) -> list[BookRecord]:
        return [_record()]

    monkeypatch.setattr("app.openlibrary.OpenLibraryClient.search", fake_search)

    first = client.get("/api/catalog/search", params={"q": "dune"}).json()
    second = client.get("/api/catalog/search", params={"q": "dune"}).json()
    assert first["results"][0]["id"] == second["results"][0]["id"]


def test_search_falls_back_to_seed_catalog(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def failing_search(self: object, query: str, limit: int) -> list[BookRecord]:
        raise OpenLibraryError("network down")

    monkeypatch.setattr("app.openlibrary.OpenLibraryClient.search", failing_search)

    response = client.get("/api/catalog/search", params={"q": "moby"})
    assert response.status_code == 200
    body = response.json()
    assert body["source"] == "seed"
    assert body["results"][0]["title"] == "Moby-Dick"


def test_search_without_matches_returns_empty_list(client: TestClient) -> None:
    response = client.get("/api/catalog/search", params={"q": "zzzzzz"})
    assert response.status_code == 200
    assert response.json()["results"] == []


def test_search_rejects_blank_query(client: TestClient) -> None:
    assert client.get("/api/catalog/search", params={"q": ""}).status_code == 400


def test_search_rejects_oversized_limit(client: TestClient) -> None:
    response = client.get("/api/catalog/search", params={"q": "dune", "limit": 500})
    assert response.status_code == 400


def test_book_detail_returns_404_for_unknown_id(client: TestClient) -> None:
    assert client.get("/api/catalog/books/9999").status_code == 404


def test_book_detail_returns_stored_book(client: TestClient) -> None:
    search = client.get("/api/catalog/search", params={"q": "frankenstein"}).json()
    book_id = search["results"][0]["id"]

    response = client.get(f"/api/catalog/books/{book_id}")
    assert response.status_code == 200
    body = response.json()
    assert body["title"] == "Frankenstein"
    assert body["authors"] == "Mary Shelley"
    assert body["page_count"] == 280
