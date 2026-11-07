from __future__ import annotations

import json
import logging
from pathlib import Path

from app.openlibrary import BookRecord

logger = logging.getLogger(__name__)


class SeedCatalog:
    """Offline catalog built from data/seed_books.json.

    Used when Open Library is unreachable, so search and demos never fail
    because of the network.
    """

    def __init__(self, path: str | Path) -> None:
        self._path = Path(path)
        self._records: list[BookRecord] = []
        self._load()

    def _load(self) -> None:
        if not self._path.exists():
            logger.warning("seed catalog not found at %s", self._path)
            return
        raw = json.loads(self._path.read_text(encoding="utf-8"))
        self._records = [
            BookRecord(
                external_key=item["external_key"],
                title=item["title"],
                authors=item.get("authors", ""),
                first_publish_year=item.get("first_publish_year"),
                page_count=item.get("page_count"),
                subjects=item.get("subjects", []),
                cover_id=item.get("cover_id"),
                description=item.get("description"),
                source="seed",
            )
            for item in raw
        ]

    def search(self, query: str, limit: int) -> list[BookRecord]:
        tokens = [t for t in query.lower().split() if t]
        scored: list[tuple[int, BookRecord]] = []
        for record in self._records:
            searchable = f"{record.title} {record.authors} {' '.join(record.subjects)}".lower()
            if not all(token in searchable for token in tokens):
                continue
            score = 0 if record.title.lower().startswith(tokens[0]) else 1
            scored.append((score, record))
        scored.sort(key=lambda pair: (pair[0], pair[1].title))
        return [record for _, record in scored[:limit]]

    def get(self, external_key: str) -> BookRecord | None:
        return next((r for r in self._records if r.external_key == external_key), None)
