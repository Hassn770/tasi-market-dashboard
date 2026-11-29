from core.config import Settings


def test_plain_postgres_urls_are_converted_to_asyncpg():
    s = Settings(database_url="postgres://u:p@host:5432/db")
    assert s.database_url == "postgresql+asyncpg://u:p@host:5432/db"
    assert s.uses_postgres

    s = Settings(database_url="postgresql://u:p@host/db?sslmode=require&channel_binding=require")
    assert s.database_url == "postgresql+asyncpg://u:p@host/db?ssl=require"


def test_asyncpg_url_and_sqlite_are_left_alone():
    url = "postgresql+asyncpg://u:p@db:5432/tasi"
    assert Settings(database_url=url).database_url == url
    assert Settings(database_url="").database_url == ""


def test_cors_origins_accept_json_or_comma_separated(monkeypatch):
    monkeypatch.setenv("CORS_ORIGINS", '["http://localhost:3000"]')
    assert Settings().cors_origins == ["http://localhost:3000"]
    monkeypatch.setenv("CORS_ORIGINS", "https://tasi.vercel.app/, http://localhost:3000")
    assert Settings().cors_origins == ["https://tasi.vercel.app", "http://localhost:3000"]
