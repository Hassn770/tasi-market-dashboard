"""Seed universe: 20 major, liquid TASI constituents across the key sectors plus the index."""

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

_SECTORS: dict[str, str] = {
    "Energy": "الطاقة",
    "Banks": "البنوك",
    "Telecommunication": "الاتصالات",
    "Materials": "المواد الأساسية",
    "Health Care": "الرعاية الصحية",
    "Retail": "التجزئة",
    "Utilities": "المرافق العامة",
    "Food & Beverages": "الأغذية والمشروبات",
    "Index": "المؤشر",
}


def _company(
    ticker: str, name_en: str, name_ar: str, sector_en: str, watch: bool = False
) -> CompanySeed:
    return CompanySeed(
        ticker=ticker,
        name_en=name_en,
        name_ar=name_ar,
        sector_en=sector_en,
        sector_ar=_SECTORS[sector_en],
        is_watchlist=watch,
        is_index=False,
    )


TASI_INDEX: CompanySeed = CompanySeed(
    ticker=TASI_INDEX_TICKER,
    name_en="Tadawul All Share Index",
    name_ar="مؤشر السوق الرئيسية (تاسي)",
    sector_en="Index",
    sector_ar=_SECTORS["Index"],
    is_watchlist=False,
    is_index=True,
)

COMPANIES: tuple[CompanySeed, ...] = (
    # Energy
    _company("2222.SR", "Saudi Aramco", "أرامكو السعودية", "Energy", watch=True),
    _company("2380.SR", "Petro Rabigh", "بترو رابغ", "Energy"),
    # Banks
    _company("1120.SR", "Al Rajhi Bank", "مصرف الراجحي", "Banks", watch=True),
    _company("1180.SR", "Saudi National Bank", "البنك الأهلي السعودي", "Banks"),
    _company("1010.SR", "Riyad Bank", "بنك الرياض", "Banks"),
    _company("1060.SR", "Saudi Awwal Bank", "البنك السعودي الأول", "Banks"),
    _company("1150.SR", "Alinma Bank", "مصرف الإنماء", "Banks"),
    # Telecommunication
    _company("7010.SR", "stc", "الاتصالات السعودية", "Telecommunication", watch=True),
    _company("7020.SR", "Mobily", "موبايلي", "Telecommunication"),
    _company("7030.SR", "Zain KSA", "زين السعودية", "Telecommunication"),
    # Materials
    _company("2010.SR", "SABIC", "سابك", "Materials", watch=True),
    _company("1211.SR", "Ma'aden", "معادن", "Materials"),
    _company("2020.SR", "SABIC Agri-Nutrients", "سابك للمغذيات الزراعية", "Materials"),
    # Health Care
    _company("4013.SR", "Dr. Sulaiman Al Habib", "سليمان الحبيب", "Health Care"),
    _company("4002.SR", "Mouwasat Medical Services", "المواساة", "Health Care"),
    # Retail
    _company("4190.SR", "Jarir Marketing", "جرير", "Retail"),
    _company("4003.SR", "United Electronics (eXtra)", "إكسترا", "Retail"),
    # Utilities
    _company("2082.SR", "ACWA Power", "أكوا باور", "Utilities"),
    _company("5110.SR", "Saudi Electricity", "الكهرباء السعودية", "Utilities"),
    # Food & Beverages
    _company("2280.SR", "Almarai", "المراعي", "Food & Beverages"),
)

ALL_SEEDS: tuple[CompanySeed, ...] = (TASI_INDEX, *COMPANIES)
