from pydantic import BaseModel


class SummaryOut(BaseModel):
    total_books_finished: int
    total_pages_read: int
    books_tracked: int
    pages_last_7_days: int
    log_entries: int


class SubjectOut(BaseModel):
    subject: str
    books: int
    pages: int


class MonthlyOut(BaseModel):
    month: str
    pages: int
    entries: int


class HealthResponse(BaseModel):
    status: str
    service: str
