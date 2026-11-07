from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class BookOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    external_key: str
    title: str
    authors: str
    first_publish_year: int | None = None
    page_count: int | None = None
    subjects: list[str] = Field(default_factory=list)
    cover_id: int | None = None
    description: str | None = None
    source: str


class SearchResponse(BaseModel):
    query: str
    source: Literal["openlibrary", "seed"]
    results: list[BookOut]


class HealthResponse(BaseModel):
    status: str
    service: str
