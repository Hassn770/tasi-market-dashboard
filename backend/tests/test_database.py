from core.config import Settings
from core.database import create_engine_with_fallback


async def test_falls_back_to_sqlite_when_postgres_unreachable(tmp_path):
    settings = Settings(
        database_url="postgresql+asyncpg://tasi:tasi@127.0.0.1:1/tasi",
        sqlite_url=f"sqlite+aiosqlite:///{tmp_path / 'fb.db'}",
        database_connect_timeout_seconds=2,
    )
    engine = await create_engine_with_fallback(settings)
    try:
        assert engine.dialect.name == "sqlite"
    finally:
        await engine.dispose()


async def test_empty_url_uses_sqlite(tmp_path):
    settings = Settings(database_url="", sqlite_url=f"sqlite+aiosqlite:///{tmp_path / 'x.db'}")
    engine = await create_engine_with_fallback(settings)
    assert engine.dialect.name == "sqlite"
    await engine.dispose()


def test_telegram_optional():
    assert Settings(telegram_bot_token="", telegram_chat_id="").telegram_enabled is False
    assert Settings(telegram_bot_token="t", telegram_chat_id="1").telegram_enabled is True
