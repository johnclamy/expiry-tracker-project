from __future__ import annotations
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select
from .....data.db import get_db
from .....model.food_item import FoodItem
from .....schema.food_item import FoodItemCreate, FoodItemRead, FoodItemUpdate


router = APIRouter(prefix="/food-items", tags=["Food Items"])


@router.post(
    "/",
    response_model=FoodItemRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a menu food item",
)
async def create_food_item(
    payload: FoodItemCreate,
    db: AsyncSession = Depends(get_db),
):
    item = FoodItem(**payload.model_dump())
    db.add(item)
    await db.flush()
    await db.refresh(item)
    return item


@router.get(
    "/",
    response_model=list[FoodItemRead],
    summary="List menu items (optionally filter by availability)",
)
async def list_food_items(
    is_available: bool | None = Query(None, description="Filter by availability"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(FoodItem)
    if is_available is not None:
        stmt = stmt.where(FoodItem.is_available == is_available)
        stmt = stmt.offset(skip).limit(limit).order_by(FoodItem.name)
        result = await db.execute(stmt)
        return result.scalars().all()


@router.get(
    "/{food_item_id}",
    response_model=FoodItemRead,
    summary="Get a food item by ID",
)
async def get_food_item(
    food_item_id: int,
    db: AsyncSession = Depends(get_db),
):
    item = await db.get(FoodItem, food_item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Food item not found.")
    return item


@router.patch(
    "/{food_item_id}",
    response_model=FoodItemRead,
    summary="Partially update a food item",
)
async def update_food_item(
    food_item_id: int,
    payload: FoodItemUpdate,
    db: AsyncSession = Depends(get_db),
):
    item = await db.get(FoodItem, food_item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Food item not found.")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(item, field, value)

    await db.flush()
    await db.refresh(item)
    return item
