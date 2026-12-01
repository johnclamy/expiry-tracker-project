# backend/src/app/web/api/v1/endpoints/router.py
from fastapi import APIRouter
from .endpoints import addresses, customers, food_items, orders


api_router = APIRouter(prefix="/api/v1")
api_router.include_router(customers.router)
api_router.include_router(addresses.router)
api_router.include_router(food_items.router)
api_router.include_router(orders.router)
