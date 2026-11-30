from fastapi import APIRouter
from .endpoints import customers, addresses, food_items, orders


api_router = APIRouter()


api_router.include_router(
    customers.router,
    prefix="/customers",
    tags=["customers"]
)

api_router.include_router(
    addresses.router,
    prefix="/addresses",
    tags=["addresses"]
)

api_router.include_router(
    food_items.router,
    prefix="/food-items",
    tags=["food-items"]
)

api_router.include_router(
    orders.router,
    prefix="/orders",
    tags=["orders"]
)
