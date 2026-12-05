# ADR 002: Aggregate insights in SQL

## Context

The insights endpoints need totals, pages per month and books per subject. Both totals could be computed in Python after loading rows, or inside PostgreSQL. `scripts/benchmark_insights.py` measures both on 200 books and 5,000 reading logs.

## Decision

Aggregate in PostgreSQL with parameterised `GROUP BY` and `SUM` queries, and return only the summary rows. `docs/comparison.md` holds the measured table.

## Consequence

On the benchmark dataset the SQL path runs at 4.4 ms p50 against 152.3 ms for the Python path and pulls 58 rows instead of 5,200, so the endpoints stay under the 50 ms p95 target as the log table grows. The cost is that the aggregation logic lives in SQL, which is harder to unit test than a Python function; the golden fixtures in `tests/golden/` cover the output instead.
