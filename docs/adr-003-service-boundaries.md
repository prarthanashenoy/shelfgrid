# ADR 003: Service boundaries on a shared database

## Context

Catalog, tracker and insights read overlapping data. Splitting into fully isolated databases would mean copying book rows between services and keeping them in sync for a single-user app.

## Decision

Keep one PostgreSQL database and one migration chain. Each service owns the tables it writes: catalog owns `books`, tracker owns `shelves`, `shelf_items` and `reading_logs`. Insights only reads. Tracker maps `books` as a read-only model for its shelf listings.

## Consequence

Joins stay cheap and there is one schema to migrate, which keeps the app simple to self-host. The boundary is a convention rather than a database grant, so a careless query in one service could write another service's table. Moving to per-service schemas later only requires changing the connection settings and the migration chain.
