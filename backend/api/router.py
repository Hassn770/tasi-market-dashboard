from fastapi import APIRouter

from api.routes import alerts, companies, market, stocks, system, watchlist

api_router = APIRouter()
api_router.include_router(system.router)
api_router.include_router(market.router)
api_router.include_router(stocks.router)
api_router.include_router(watchlist.router)
api_router.include_router(companies.router)
api_router.include_router(alerts.router)
