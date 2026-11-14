from __future__ import annotations

from fastapi import Depends, FastAPI, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app import repository
from app.db import get_session
from app.errors import install_error_handlers
from app.schemas import (
    HealthResponse,
    ReadingLogCreate,
    ReadingLogOut,
    ReadingLogUpdate,
    ShelfCreate,
    ShelfItemCreate,
    ShelfItemOut,
    ShelfItemUpdate,
    ShelfOut,
    ShelfUpdate,
)


def create_app() -> FastAPI:
    app = FastAPI(
        title="ShelfGrid Tracker Service",
        version="1.0.0",
        description="Shelves, shelf items and reading logs for ShelfGrid.",
    )
    install_error_handlers(app)

    @app.get("/health", response_model=HealthResponse, tags=["ops"])
    def health() -> HealthResponse:
        return HealthResponse(status="ok", service="tracker-service")

    @app.get("/api/tracker/shelves", response_model=list[ShelfOut], tags=["shelves"])
    def list_shelves(session: Session = Depends(get_session)) -> list[ShelfOut]:
        return repository.list_shelves(session)

    @app.post(
        "/api/tracker/shelves",
        response_model=ShelfOut,
        status_code=status.HTTP_201_CREATED,
        tags=["shelves"],
    )
    def create_shelf(payload: ShelfCreate, session: Session = Depends(get_session)) -> ShelfOut:
        try:
            return repository.create_shelf(session, payload.name)
        except repository.TrackerError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.patch("/api/tracker/shelves/{shelf_id}", response_model=ShelfOut, tags=["shelves"])
    def update_shelf(
        shelf_id: int, payload: ShelfUpdate, session: Session = Depends(get_session)
    ) -> ShelfOut:
        try:
            return repository.update_shelf(session, shelf_id, payload.name, payload.position)
        except LookupError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except repository.TrackerError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.delete(
        "/api/tracker/shelves/{shelf_id}",
        status_code=status.HTTP_204_NO_CONTENT,
        tags=["shelves"],
    )
    def delete_shelf(shelf_id: int, session: Session = Depends(get_session)) -> Response:
        try:
            repository.delete_shelf(session, shelf_id)
        except LookupError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except repository.TrackerError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    @app.get("/api/tracker/items", response_model=list[ShelfItemOut], tags=["items"])
    def list_items(
        shelf_slug: str | None = Query(default=None, max_length=40),
        session: Session = Depends(get_session),
    ) -> list[ShelfItemOut]:
        return repository.list_items(session, shelf_slug)

    @app.get("/api/tracker/items/{item_id}", response_model=ShelfItemOut, tags=["items"])
    def get_item(item_id: int, session: Session = Depends(get_session)) -> ShelfItemOut:
        try:
            return repository.get_item(session, item_id)
        except LookupError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.post(
        "/api/tracker/items",
        response_model=ShelfItemOut,
        status_code=status.HTTP_201_CREATED,
        tags=["items"],
    )
    def create_item(
        payload: ShelfItemCreate, session: Session = Depends(get_session)
    ) -> ShelfItemOut:
        try:
            return repository.create_item(session, payload.book_id, payload.shelf_slug)
        except LookupError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except repository.TrackerError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.patch("/api/tracker/items/{item_id}", response_model=ShelfItemOut, tags=["items"])
    def move_item(
        item_id: int, payload: ShelfItemUpdate, session: Session = Depends(get_session)
    ) -> ShelfItemOut:
        try:
            return repository.move_item(session, item_id, payload.shelf_slug)
        except LookupError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.delete(
        "/api/tracker/items/{item_id}",
        status_code=status.HTTP_204_NO_CONTENT,
        tags=["items"],
    )
    def delete_item(item_id: int, session: Session = Depends(get_session)) -> Response:
        try:
            repository.delete_item(session, item_id)
        except LookupError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    @app.get("/api/tracker/logs", response_model=list[ReadingLogOut], tags=["logs"])
    def list_logs(
        limit: int = Query(default=20, ge=1, le=200),
        session: Session = Depends(get_session),
    ) -> list[ReadingLogOut]:
        return repository.recent_logs(session, limit)

    @app.post(
        "/api/tracker/logs",
        response_model=ReadingLogOut,
        status_code=status.HTTP_201_CREATED,
        tags=["logs"],
    )
    def create_log(
        payload: ReadingLogCreate, session: Session = Depends(get_session)
    ) -> ReadingLogOut:
        try:
            return repository.create_log(
                session,
                payload.shelf_item_id,
                payload.log_date,
                payload.pages_read,
                payload.note,
            )
        except LookupError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except repository.TrackerError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.patch("/api/tracker/logs/{log_id}", response_model=ReadingLogOut, tags=["logs"])
    def update_log(
        log_id: int, payload: ReadingLogUpdate, session: Session = Depends(get_session)
    ) -> ReadingLogOut:
        try:
            return repository.update_log(session, log_id, payload.pages_read, payload.note)
        except LookupError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.delete(
        "/api/tracker/logs/{log_id}",
        status_code=status.HTTP_204_NO_CONTENT,
        tags=["logs"],
    )
    def delete_log(log_id: int, session: Session = Depends(get_session)) -> Response:
        try:
            repository.delete_log(session, log_id)
        except LookupError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    return app


app = create_app()
