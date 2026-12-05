# Architecture

## Services

Three FastAPI services share one PostgreSQL database and are reached through nginx.

- `catalog-service` (port 8001) owns the `books` table. `GET /api/catalog/search` calls Open Library, stores the results, and falls back to `data/seed_books.json` when the upstream API is slow or unreachable.
- `tracker-service` (port 8002) owns `shelves`, `shelf_items` and `reading_logs`, and reads `books` for display.
- `insights-service` (port 8003) only reads. It answers `/api/insights/summary`, `/by-subject` and `/monthly` with SQL aggregation.

Each service exposes `/health` and its own OpenAPI page at `/docs`.

## Frontend

`frontend/shell` renders the header and the three views. It imports the three micro-frontends as ES modules from `/mfe-catalog/mfe-catalog.js`, `/mfe-tracker/mfe-tracker.js` and `/mfe-insights/mfe-insights.js`, then mounts them as custom elements. Every component styles itself inside its shadow root using the SCSS tokens in `frontend/shared/scss/_tokens.scss`, which the shell also sets on `:root`.

The micro-frontends coordinate with DOM events on `window`:

- `book-added` — fired by the catalog after a book lands on a shelf.
- `log-created` — fired by the tracker after a reading log is saved.

The tracker and insights listen for both and refetch, so a log entered in one view updates the totals in another without a page reload.

## Database

One schema, one Alembic chain in `migrations/`. `0001_initial_schema` creates `books`, `shelves`, `shelf_items` and `reading_logs` and inserts the three default shelves. Each service maps only the tables it writes (see `docs/adr-003-service-boundaries.md`).

## Running without Docker

`scripts/serve_local.py` starts the three services with uvicorn and serves `frontend/dist` on one port, proxying `/api/*` the way nginx does:

```bash
npm --prefix frontend run build
python scripts/serve_local.py --port 8080
```

It needs a reachable PostgreSQL 16 with the migrations applied:

```bash
DATABASE_URL=postgresql+psycopg://user:pass@localhost:5432/shelfgrid alembic upgrade head
DATABASE_URL=... python scripts/seed.py
```
