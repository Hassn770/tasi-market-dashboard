from fastapi import APIRouter

from api.routes import alerts, companies, market, system

api_router = APIRouter()
api_router.include_router(system.router)
api_router.include_router(companies.router)
api_router.include_router(market.router)
api_router.include_router(alerts.router)
