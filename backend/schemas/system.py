from pydantic import BaseModel


class HealthOut(BaseModel):
    status: str
    database: str
    database_backend: str
    redis: str
    market_open: bool
    cache_ttl_seconds: int
    provider_rate_limited: bool
    telegram_enabled: bool
