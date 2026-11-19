from fastapi import Depends, FastAPI, Query
from sqlalchemy.orm import Session

from app import queries
from app.db import get_session
from app.errors import install_error_handlers
from app.schemas import HealthResponse, MonthlyOut, SubjectOut, SummaryOut


def create_app() -> FastAPI:
    app = FastAPI(
        title="ShelfGrid Insights Service",
        version="1.0.0",
        description="Reading totals and breakdowns for ShelfGrid.",
    )
    install_error_handlers(app)

    @app.get("/health", response_model=HealthResponse, tags=["ops"])
    def health() -> HealthResponse:
        return HealthResponse(status="ok", service="insights-service")

    @app.get("/api/insights/summary", response_model=SummaryOut, tags=["insights"])
    def summary(session: Session = Depends(get_session)) -> SummaryOut:
        return queries.summary(session)

    @app.get("/api/insights/by-subject", response_model=list[SubjectOut], tags=["insights"])
    def by_subject(
        limit: int = Query(default=8, ge=1, le=30),
        session: Session = Depends(get_session),
    ) -> list[SubjectOut]:
        return queries.by_subject(session, limit)

    @app.get("/api/insights/monthly", response_model=list[MonthlyOut], tags=["insights"])
    def monthly(
        months: int = Query(default=6, ge=1, le=24),
        session: Session = Depends(get_session),
    ) -> list[MonthlyOut]:
        return queries.monthly(session, months)

    return app


app = create_app()
