# Contributing

## Setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt ruff mypy
npm --prefix frontend install
```

Backend tests need a PostgreSQL database named in `TEST_DATABASE_URL`. The fixtures migrate it on the first run.

## Branch names

- `feat/<short-name>` for features
- `fix/<short-name>` for bug fixes
- `refactor/<short-name>` for cleanup
- `test/<short-name>` for test additions
- `docs/<short-name>` for documentation

## Commits

Use `<type>(<scope>): <short description>`, lowercase imperative. Allowed types: `feat`, `fix`, `refactor`, `test`, `perf`, `docs`, `chore`, `ci`.

```
feat(tracker): add endpoint to log pages read per day
fix(catalog): fall back to seed catalog on timeout
```

## Review checklist

- The change does one thing, and the pull request says which.
- Linters, type checks and the test suites ran locally before pushing.
- New behaviour has a test at the lowest level that can catch a regression.
- Public endpoints keep their status codes: 200, 201, 204, 400 for bad input, 404 for missing rows.
- Migrations are additive where possible, and `alembic upgrade head` runs on a fresh database.

## Working with code assistants

- Treat generated code as a draft until it has been read line by line.
- Run the linters, type checks and tests before every commit, not after review.
- Never paste credentials, connection strings or private data into an external tool.
- Keep pull requests small enough to review in one sitting.
