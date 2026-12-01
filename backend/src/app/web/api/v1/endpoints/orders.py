# backend/src/app/web/api/v1/endpoints/orders.py
from __future__ import annotations
from decimal import Decimal
from typing import cast
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute, selectinload
from sqlmodel import col, select
from .....data.db import get_db
from .....model.customers import Customer
from .....model.delivery_address import Address
from .....model.enums import OrderStatus
from .....model.food_item import FoodItem
from .....model.order_item_link import OrderItemLink
from .....model.orders import Order
from .....schema.orders import OrderCreate, OrderRead, OrderUpdate


router = APIRouter(prefix="/orders", tags=["Orders"])


def _order_items_with_food():
    order_items = cast(InstrumentedAttribute[list[OrderItemLink]], Order.items)
    item_food = cast(InstrumentedAttribute[FoodItem], OrderItemLink.food_item)
    return selectinload(order_items).selectinload(item_food)


@router.post(
    "/",
    response_model=OrderRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create an order (server calculates totals)",
)
async def create_order(
    payload: OrderCreate,
    db: AsyncSession = Depends(get_db),
):
    # Validate customer
    customer = await db.get(Customer, payload.customer_id)
    if not customer or not customer.is_active:
        raise HTTPException(status_code=404, detail="Active customer not found.")

    # Validate address belongs to this customer (composite FK check)
    address = await db.get(Address, payload.address_id)
    if not address or address.customer_id != payload.customer_id:
        raise HTTPException(
            status_code=400,
            detail="Address does not belong to the given customer.",
        )

    # Fetch all requested food items in one query
    food_ids = [i.food_item_id for i in payload.items]
    if len(food_ids) != len(set(food_ids)):
        raise HTTPException(
            status_code=400,
            detail="Duplicate food_item_id in items; use quantity instead.",
        )

    result = await db.execute(select(FoodItem).where(col(FoodItem.id).in_(food_ids)))
    food_map: dict[int, FoodItem] = {
        food.id: food for food in result.scalars().all() if food.id is not None
    }

    missing = [fid for fid in food_ids if fid not in food_map]
    if missing:
        raise HTTPException(
            status_code=404,
            detail=f"Food item(s) not found: {missing}",
        )
    unavailable = [fid for fid, f in food_map.items() if not f.is_available]
    if unavailable:
        raise HTTPException(
            status_code=400,
            detail=f"Food item(s) not available: {unavailable}",
        )

    # Build order lines and total (never trust client)
    total = Decimal("0.00")
    links: list[OrderItemLink] = []
    for line in payload.items:
        food = food_map[line.food_item_id]
        unit_price = food.price
        total += unit_price * line.quantity
        links.append(
            OrderItemLink(
                food_item_id=line.food_item_id,
                quantity=line.quantity,
                unit_price=unit_price,
            )
        )

    # Create order (status defaults to PREPARING via model default)
    order = Order(
        customer_id=payload.customer_id,
        address_id=payload.address_id,
        amount=total,
        currency="GBP",
        reference=payload.reference,
        items=links,
    )
    db.add(order)
    await db.flush()

    # Reload with items + food_item for the response
    result = await db.execute(
        select(Order)
        .where(Order.id == order.id)
        .options(_order_items_with_food())
    )
    return result.scalar_one()


@router.get(
    "/",
    response_model=list[OrderRead],
    summary="List orders (filterable by customer / status)",
)
async def list_orders(
    customer_id: int | None = Query(None),
    order_status: OrderStatus | None = Query(None, alias="status"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Order).options(
        _order_items_with_food()
    )
    if customer_id is not None:
        stmt = stmt.where(Order.customer_id == customer_id)
    if order_status is not None:
        stmt = stmt.where(Order.status == order_status)
    stmt = (
        stmt.order_by(col(Order.created_at).desc())
        .offset(skip)
        .limit(limit)
    )
    result = await db.execute(stmt)
    return result.scalars().all()


@router.get(
    "/{order_id}",
    response_model=OrderRead,
    summary="Get an order by ID (with items)",
)
async def get_order(
    order_id: int,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Order)
        .where(Order.id == order_id)
        .options(_order_items_with_food())
    )
    order = result.scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found.")
    return order


@router.patch(
    "/{order_id}",
    response_model=OrderRead,
    summary="Update order status / reference",
)
async def update_order(
    order_id: int,
    payload: OrderUpdate,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Order)
        .where(Order.id == order_id)
        .options(_order_items_with_food())
    )
    order = result.scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found.")

    data = payload.model_dump(exclude_unset=True)
    for field, value in data.items():
        setattr(order, field, value)

    await db.flush()
    await db.refresh(order)
    return order


@router.delete(
    "/{order_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Cancel / delete an order",
)
async def delete_order(
    order_id: int,
    db: AsyncSession = Depends(get_db),
):
    order = await db.get(Order, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found.")
    # Consider guarding: only allow delete if status in {PREPARING, CANCELLED}
    await db.delete(order)
    await db.flush()
