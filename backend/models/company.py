"""Company: a tracked TASI-listed security (or the TASI index itself)."""

from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column

from models.base import Base


class Company(Base):
    __tablename__ = "companies"

    ticker: Mapped[str] = mapped_column(String(16), primary_key=True)
    name_ar: Mapped[str] = mapped_column(String(128), nullable=False)
    name_en: Mapped[str] = mapped_column(String(128), nullable=False)
    sector_ar: Mapped[str] = mapped_column(String(64), nullable=False)
    sector_en: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    is_watchlist: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_index: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    def __repr__(self) -> str:
        return f"<Company {self.ticker} {self.name_en}>"
