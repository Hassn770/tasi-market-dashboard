"""Domain exceptions, translated into HTTP responses in `main.py`."""


class TasiTrackerError(Exception):
    """Base exception for the application."""


class CompanyNotFoundError(TasiTrackerError):
    def __init__(self, ticker: str) -> None:
        super().__init__(f"Company '{ticker}' is not tracked")
        self.ticker = ticker


class MarketDataUnavailableError(TasiTrackerError):
    def __init__(self, ticker: str, reason: str = "no data from provider or database") -> None:
        super().__init__(f"Market data unavailable for '{ticker}': {reason}")
        self.ticker = ticker
        self.reason = reason


class ProviderRateLimitedError(TasiTrackerError):
    """Raised by a price provider when the upstream API throttles us."""


class InsufficientHistoryError(TasiTrackerError):
    def __init__(self, ticker: str, required: int, available: int) -> None:
        super().__init__(
            f"'{ticker}' needs at least {required} sessions of history, only {available} available"
        )
        self.ticker = ticker
        self.required = required
        self.available = available
