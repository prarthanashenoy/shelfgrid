from __future__ import annotations

from datetime import date

from pydantic import BaseModel, ConfigDict, Field


class BookSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    authors: str
    page_count: int | None = None
    cover_id: int | None = None
    subjects: list[str] = Field(default_factory=list)


class ShelfOut(BaseModel):
    id: int
    slug: str
    name: str
    position: int
    item_count: int
    pages_read: int


class ShelfCreate(BaseModel):
    name: str = Field(min_length=1, max_length=60)


class ShelfUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    position: int = Field(ge=0, le=99)


class ReadingLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    shelf_item_id: int
    log_date: date
    pages_read: int
    note: str | None = None


class ShelfItemOut(BaseModel):
    id: int
    shelf_id: int
    shelf_slug: str
    created_at: str
    book: BookSummary
    pages_read: int
    last_logged_on: date | None = None
    logs: list[ReadingLogOut] = Field(default_factory=list)


class ShelfItemCreate(BaseModel):
    book_id: int = Field(gt=0)
    shelf_slug: str = Field(min_length=1, max_length=40)


class ShelfItemUpdate(BaseModel):
    shelf_slug: str = Field(min_length=1, max_length=40)


class ReadingLogCreate(BaseModel):
    shelf_item_id: int = Field(gt=0)
    log_date: date
    pages_read: int = Field(ge=1, le=5000)
    note: str | None = Field(default=None, max_length=500)


class ReadingLogUpdate(BaseModel):
    pages_read: int | None = Field(default=None, ge=1, le=5000)
    note: str | None = Field(default=None, max_length=500)


class HealthResponse(BaseModel):
    status: str
    service: str
