from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://shelfgrid:shelfgrid@localhost:5432/shelfgrid"
    openlibrary_base_url: str = "https://openlibrary.org"
    openlibrary_timeout_seconds: float = 6.0
    seed_books_path: str = "data/seed_books.json"


@lru_cache
def get_settings() -> Settings:
    return Settings()
