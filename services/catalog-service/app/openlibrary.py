from __future__ import annotations

import logging
from dataclasses import dataclass, field

import httpx

logger = logging.getLogger(__name__)


@dataclass(slots=True)
class BookRecord:
    external_key: str
    title: str
    authors: str = ""
    first_publish_year: int | None = None
    page_count: int | None = None
    subjects: list[str] = field(default_factory=list)
    cover_id: int | None = None
    description: str | None = None
    source: str = "openlibrary"


class OpenLibraryError(RuntimeError):
    pass


class OpenLibraryClient:
    """Thin client over the Open Library search API (no API key required)."""

    def __init__(self, base_url: str, timeout: float) -> None:
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout

    async def search(self, query: str, limit: int) -> list[BookRecord]:
        params = {
            "q": query,
            "limit": str(limit),
            "fields": (
                "key,title,author_name,first_publish_year,number_of_pages_median,"
                "subject,cover_i"
            ),
        }
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.get(f"{self._base_url}/search.json", params=params)
                response.raise_for_status()
                payload = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise OpenLibraryError(str(exc)) from exc

        records: list[BookRecord] = []
        for doc in payload.get("docs", []):
            key = doc.get("key")
            title = doc.get("title")
            if not key or not title:
                continue
            records.append(
                BookRecord(
                    external_key=key.removeprefix("/works/"),
                    title=title,
                    authors=", ".join(doc.get("author_name") or [])[:400],
                    first_publish_year=doc.get("first_publish_year"),
                    page_count=doc.get("number_of_pages_median"),
                    subjects=[str(s) for s in (doc.get("subject") or [])][:8],
                    cover_id=doc.get("cover_i"),
                )
            )
        return records

    async def description(self, external_key: str) -> str | None:
        """Best-effort work description; returns None when Open Library is unreachable."""
        url = f"{self._base_url}/works/{external_key}.json"
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.get(url)
                response.raise_for_status()
                payload = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            logger.info("description lookup failed for %s: %s", external_key, exc)
            return None
        description = payload.get("description")
        if isinstance(description, dict):
            description = description.get("value")
        if isinstance(description, str):
            return description.strip()[:2000] or None
        return None
