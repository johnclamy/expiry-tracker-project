from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select
from ..exceptions import NotFoundException
from ..model.food_item import FoodItem
from ..schema.food_item import FoodItemCreate, FoodItemUpdate


async def create_food_item(db: AsyncSession, payload: FoodItemCreate) -> FoodItem:
    food_item = FoodItem(**payload.model_dump())

    db.add(food_item)
    await db.flush()
    await db.refresh(food_item)
    return food_item


async def get_food_item(db: AsyncSession, food_item_id: int) -> FoodItem:
    food_item = await db.get(FoodItem, food_item_id)

    if not food_item:
        raise NotFoundException("FoodItem", food_item_id)

    return food_item


async def list_food_items(
    db: AsyncSession,
    *,
    is_available: bool | None = None,
    include_unavailable: bool = False,
    skip: int = 0,
    limit: int = 50
) -> list[FoodItem]:
    """
    List menu items.

    Default (no flags): only available items — the normal public menu.
    - is_available=False          -> only unavailable items
    - include_unavailable=True    -> everything (admin / staff view)
    """
    stmt = select(FoodItem)

    if include_unavailable:
        # Admin view: no availability filter at all.
        pass
    elif is_available is None:
        # Public menu default: hide soft-deleted items.
        stmt = stmt.where(FoodItem.is_available == True)  # noqa: E712
    else:
        stmt = stmt.where(FoodItem.is_available == is_available)

    stmt = stmt.offset(skip).limit(limit).order_by(FoodItem.name)
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def update_food_item(
    db: AsyncSession, food_item_id: int, payload: FoodItemUpdate
) -> FoodItem:
    food_item = await get_food_item(db, food_item_id)

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(food_item, field, value)

    await db.flush()
    await db.refresh(food_item)

    return food_item


async def soft_delete_food_item(db: AsyncSession, food_item_id: int) -> None:
    food_item = await get_food_item(db, food_item_id)

    food_item.is_available = False

    await db.flush()
    await db.refresh(food_item)
