"""Seed universe: every company listed on the Tadawul Main Market (TASI), plus the index.

The company list lives in `universe.json` (symbol, English and Arabic trading names and
the Tadawul sector), taken from the Saudi Exchange company directory. Nomu (the parallel
market) and REITs are excluded.
"""

import json
from pathlib import Path
from typing import TypedDict


class CompanySeed(TypedDict):
    ticker: str
    name_en: str
    name_ar: str
    sector_en: str
    sector_ar: str
    is_watchlist: bool
    is_index: bool


TASI_INDEX_TICKER = "^TASI.SR"
UNIVERSE_FILE = Path(__file__).with_name("universe.json")

# Tadawul sector classification: short English label shown in the UI -> Arabic name.
SECTORS: dict[str, str] = {
    "Energy": "الطاقة",
    "Materials": "المواد الأساسية",
    "Capital Goods": "السلع الرأسمالية",
    "Commercial Services": "الخدمات التجارية والمهنية",
    "Transportation": "النقل",
    "Consumer Durables": "السلع طويلة الأجل",
    "Consumer Services": "الخدمات الاستهلاكية",
    "Media": "الإعلام والترفيه",
    "Discretionary Retail": "تجزئة وتوزيع السلع الكمالية",
    "Staples Retail": "تجزئة وتوزيع السلع الاستهلاكية",
    "Food & Beverages": "إنتاج الأغذية",
    "Household Products": "المنتجات المنزلية والشخصية",
    "Health Care": "الرعاية الصحية",
    "Pharma": "الأدوية",
    "Banks": "البنوك",
    "Financial Services": "الخدمات المالية",
    "Insurance": "التأمين",
    "Software & Services": "التطبيقات وخدمات التقنية",
    "Telecom": "الاتصالات",
    "Utilities": "المرافق العامة",
    "Real Estate": "إدارة وتطوير العقارات",
    "Index": "المؤشر",
}

# Starred by default on a fresh database (users can change the watchlist in the UI).
DEFAULT_WATCHLIST = frozenset({"2222.SR", "1120.SR", "7010.SR", "2010.SR"})


TASI_INDEX: CompanySeed = CompanySeed(
    ticker=TASI_INDEX_TICKER,
    name_en="Tadawul All Share Index",
    name_ar="مؤشر السوق الرئيسية (تاسي)",
    sector_en="Index",
    sector_ar=SECTORS["Index"],
    is_watchlist=False,
    is_index=True,
)


def load_universe(path: Path = UNIVERSE_FILE) -> tuple[CompanySeed, ...]:
    """Read the company list. Unknown sectors fail loudly so a bad file never ships."""
    rows = json.loads(path.read_text(encoding="utf-8"))
    seeds: list[CompanySeed] = []
    for row in rows:
        sector = row["sector"]
        if sector not in SECTORS or sector == "Index":
            raise ValueError(f"Unknown sector {sector!r} for {row['symbol']}")
        ticker = f"{row['symbol']}.SR"
        seeds.append(
            CompanySeed(
                ticker=ticker,
                name_en=row["name_en"],
                name_ar=row["name_ar"],
                sector_en=sector,
                sector_ar=SECTORS[sector],
                is_watchlist=ticker in DEFAULT_WATCHLIST,
                is_index=False,
            )
        )
    tickers = [s["ticker"] for s in seeds]
    if len(tickers) != len(set(tickers)):
        raise ValueError("Duplicate symbols in universe.json")
    return tuple(sorted(seeds, key=lambda s: s["ticker"]))


COMPANIES: tuple[CompanySeed, ...] = load_universe()
ALL_SEEDS: tuple[CompanySeed, ...] = (TASI_INDEX, *COMPANIES)
