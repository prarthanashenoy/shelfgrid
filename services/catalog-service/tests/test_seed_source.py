from pathlib import Path

from app.seed_source import SeedCatalog

ROOT = Path(__file__).resolve().parents[3]
SEED_PATH = ROOT / "data" / "seed_books.json"


def test_matches_title_tokens() -> None:
    catalog = SeedCatalog(SEED_PATH)
    titles = [record.title for record in catalog.search("time machine", 5)]
    assert "The Time Machine" in titles


def test_matches_author_and_subject() -> None:
    catalog = SeedCatalog(SEED_PATH)
    assert any(r.authors == "Jane Austen" for r in catalog.search("austen", 5))
    poetry = catalog.search("poetry", 10)
    assert poetry, "subject search should return books tagged Poetry"


def test_respects_limit_and_unknown_queries() -> None:
    catalog = SeedCatalog(SEED_PATH)
    assert len(catalog.search("the", 3)) <= 3
    assert catalog.search("qwertyuiop", 5) == []


def test_missing_file_returns_empty_catalog(tmp_path: Path) -> None:
    catalog = SeedCatalog(tmp_path / "absent.json")
    assert catalog.search("dune", 5) == []
