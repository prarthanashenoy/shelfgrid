from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Query
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.db import get_session
from app.errors import install_error_handlers
from app.openlibrary import BookRecord, OpenLibraryClient, OpenLibraryError
from app.repository import get_book, upsert_books
from app.schemas import BookOut, HealthResponse, SearchResponse
from app.seed_source import SeedCatalog

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    resolved = settings or get_settings()
    state: dict[str, object] = {}

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        state["seed"] = SeedCatalog(resolved.seed_books_path)
        state["client"] = OpenLibraryClient(
            resolved.openlibrary_base_url, resolved.openlibrary_timeout_seconds
        )
        yield
        state.clear()

    app = FastAPI(
        title="ShelfGrid Catalog Service",
        version="1.0.0",
        description="Book search and metadata for ShelfGrid.",
        lifespan=lifespan,
    )
    install_error_handlers(app)

    def seed_catalog() -> SeedCatalog:
        if "seed" not in state:
            state["seed"] = SeedCatalog(resolved.seed_books_path)
        return state["seed"]  # type: ignore[return-value]

    def openlibrary_client() -> OpenLibraryClient:
        if "client" not in state:
            state["client"] = OpenLibraryClient(
                resolved.openlibrary_base_url, resolved.openlibrary_timeout_seconds
            )
        return state["client"]  # type: ignore[return-value]

    @app.get("/health", response_model=HealthResponse, tags=["ops"])
    def health() -> HealthResponse:
        return HealthResponse(status="ok", service="catalog-service")

    @app.get("/api/catalog/search", response_model=SearchResponse, tags=["catalog"])
    async def search(
        q: str = Query(min_length=1, max_length=120),
        limit: int = Query(default=20, ge=1, le=40),
        session: Session = Depends(get_session),
    ) -> SearchResponse:
        client = openlibrary_client()
        seed = seed_catalog()
        source = "openlibrary"
        try:
            records: list[BookRecord] = await client.search(q, limit)
        except OpenLibraryError as exc:
            logger.warning("falling back to seed catalog for %r: %s", q, exc)
            records = seed.search(q, limit)
            source = "seed"

        if not records:
            records = seed.search(q, limit)
            if records:
                source = "seed"

        books = upsert_books(session, records)
        return SearchResponse(
            query=q,
            source="openlibrary" if source == "openlibrary" else "seed",
            results=[BookOut.model_validate(book) for book in books],
        )

    @app.get("/api/catalog/books/{book_id}", response_model=BookOut, tags=["catalog"])
    async def book_detail(book_id: int, session: Session = Depends(get_session)) -> BookOut:
        book = get_book(session, book_id)
        if book is None:
            raise HTTPException(status_code=404, detail="book not found")
        if not book.description and book.source == "openlibrary":
            description = await openlibrary_client().description(book.external_key)
            if description:
                book.description = description
                session.commit()
                session.refresh(book)
        return BookOut.model_validate(book)

    return app


app = create_app()
