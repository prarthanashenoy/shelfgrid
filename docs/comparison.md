# Insights query comparison

Seeded dataset: 200 books, 200 shelf items, 5000 reading logs.
Each approach ran 30 times against PostgreSQL 16 on local hardware.

| Approach | p50 (ms) | p95 (ms) | Peak memory (KiB) | Rows pulled into Python |
| --- | --- | --- | --- | --- |
| A. Python aggregation over ORM objects | 152.3 | 171.7 | 5552 | 5200 |
| B. SQL `GROUP BY` in PostgreSQL | 4.4 | 5.5 | 12 | 58 |

SQL aggregation is 34.3x faster at p50 and moves 89x fewer rows over the wire.
The service uses approach B; see `docs/adr-002-sql-aggregation.md`.

Reproduce with:

```bash
python scripts/benchmark_insights.py
```
