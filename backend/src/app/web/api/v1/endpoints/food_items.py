from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select
from .....data.db import get_db
from .....model.food_item import FoodItem
from .....schema.food_item import FoodItemCreate, FoodItemRead, FoodItemUpdate
from .....service import food_item_service


router = APIRouter(prefix="/food-items", tags=["Food Items"])


@router.post("/", response_model=FoodItemRead, status_code=status.HTTP_201_CREATED)
async def create_food_item(payload: FoodItemCreate, db: AsyncSession = Depends(get_db)):
    return await food_item_service.create_food_item(db, payload)


@router.get("/", response_model=list[FoodItemRead])
async def list_food_items(
    is_available: bool | None = Query(None, description="Filter by availability"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    return await food_item_service.list_food_items(
        db, is_available=is_available, skip=skip, limit=limit
    )


@router.get("/{food_item_id}", response_model=FoodItemRead)
async def get_food_item(
    food_item_id: int,
    db: AsyncSession = Depends(get_db),
):
    return await food_item_service.get_food_item(db, food_item_id)


@router.patch("/{food_item_id}", response_model=FoodItemRead)
async def update_food_item(
    food_item_id: int,
    payload: FoodItemUpdate,
    db: AsyncSession = Depends(get_db),
):
    return await food_item_service.update_food_item(db, food_item_id, payload)


@router.delete("/{food_item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_food_item(food_item_id: int, db: AsyncSession = Depends(get_db)) -> None:
    await food_item_service.soft_delete_food_item(db, food_item_id)
