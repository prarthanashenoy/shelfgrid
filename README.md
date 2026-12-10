# ShelfGrid

ShelfGrid is a small web app for searching public book metadata, keeping reading shelves, and logging the pages you read each day. The interface is a host shell that loads three independent Web Components: catalog, tracker and insights. Each one talks to its own FastAPI service over a shared PostgreSQL database.

## Screenshots

![Catalog results next to the reading shelf](docs/img/catalog-and-shelf.png)

Search results in the catalog with the active reading shelf beside them.

![Book detail with the reading log form](docs/img/book-detail-log.png)

A book opened on the Shelves tab, with metadata, the log form and the entry history.

![Automated test run output](docs/img/test-run-output.png)

Output of the Pytest, Vitest and Playwright suites.

## Quick start

```bash
git clone https://github.com/prarthanashenoy/shelfgrid.git && cd shelfgrid
cp .env.example .env
docker compose up -d --build
docker compose run --rm seed
```

Open http://localhost:8080. The stack runs migrations on start; the seed command loads 30 books, 26 shelf items and 60 reading logs.

## Usage example

```bash
# search the catalog
curl -s "localhost:8080/api/catalog/search?q=dune"

# put a book on the reading shelf
curl -s -X POST localhost:8080/api/tracker/items \
  -H 'Content-Type: application/json' \
  -d '{"book_id": 1, "shelf_slug": "reading"}'

# log 40 pages for that shelf item
curl -s -X POST localhost:8080/api/tracker/logs \
  -H 'Content-Type: application/json' \
  -d '{"shelf_item_id": 1, "log_date": "2026-12-15", "pages_read": 40, "note": "Commute"}'

# read the totals
curl -s localhost:8080/api/insights/summary
```

The same flow in the browser: search on the Catalog tab, open a card, add the book to a shelf, then log pages from the Shelves tab and watch the Insights tab update.

## Architecture

```mermaid
flowchart LR
    Browser[Web Browser] --> Shell[Host Shell - Lit + TypeScript + SCSS]
    Shell --> MFE1[mfe-catalog]
    Shell --> MFE2[mfe-tracker]
    Shell --> MFE3[mfe-insights]

    MFE1 --> Gateway[Nginx]
    MFE2 --> Gateway
    MFE3 --> Gateway

    Gateway -->|/api/catalog| Svc1[catalog-service]
    Gateway -->|/api/tracker| Svc2[tracker-service]
    Gateway -->|/api/insights| Svc3[insights-service]

    Svc1 --> OpenLib[Open Library and Gutendex]
    Svc1 --> DB[(PostgreSQL 16)]
    Svc2 --> DB
    Svc3 --> DB
```

## Configuration

| Variable | Default | Used by |
| --- | --- | --- |
| `DATABASE_URL` | `postgresql+psycopg://shelfgrid:shelfgrid@db:5432/shelfgrid` | all services, scripts |
| `POSTGRES_USER` | `shelfgrid` | db, compose |
| `POSTGRES_PASSWORD` | `shelfgrid` | db, compose |
| `POSTGRES_DB` | `shelfgrid` | db, compose |
| `OPENLIBRARY_BASE_URL` | `https://openlibrary.org` | catalog-service |
| `OPENLIBRARY_TIMEOUT_SECONDS` | `6` | catalog-service |
| `SEED_BOOKS_PATH` | `data/seed_books.json` | catalog-service |
| `WEB_PORT` | `8080` | compose, nginx |
| `CATALOG_PORT` | `8001` | catalog-service |
| `TRACKER_PORT` | `8002` | tracker-service |
| `INSIGHTS_PORT` | `8003` | insights-service |

## Tests

```bash
# backend, per service (needs a PostgreSQL database)
cd services/catalog-service && pytest

# frontend components
cd frontend && npm test

# browser flows against a running stack
cd frontend && npx playwright test --config e2e/playwright.config.ts
```

Backend tests read `TEST_DATABASE_URL` and migrate it themselves. Playwright reads `SHELFGRID_URL` (default `http://127.0.0.1:8080`).

## Project layout

```
services/catalog-service    book search, Open Library client, seed fallback
services/tracker-service    shelves, shelf items, reading logs
services/insights-service   summary, subject and monthly aggregation
frontend/shell              host shell and shared SCSS tokens
frontend/mfe-catalog        <sg-catalog> and <sg-book-card>
frontend/mfe-tracker        <sg-tracker> and <sg-log-form>
frontend/mfe-insights       <sg-insights>, <sg-stat-card>, <sg-bar-chart>
frontend/e2e                Playwright flows and config
frontend/shared             API client, types, SCSS tokens and mixins
migrations                  Alembic migration chain for the whole schema
scripts                     seed, local server, insights benchmark
data                        seed books and reading logs
tests/golden                fixed fixtures for the insights totals
docs                        architecture notes, ADRs, benchmark results
```
