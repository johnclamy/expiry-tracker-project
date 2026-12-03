from decimal import Decimal
from typing import cast
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute, selectinload
from sqlmodel import col, select
from ..exceptions import NotFoundException, ValidationException
from ..model.customers import Customer
from ..model.delivery_address import Address
from ..model.enums import OrderStatus
from ..model.food_item import FoodItem
from ..model.order_item_link import OrderItemLink
from ..model.orders import Order
from ..schema.orders import OrderCreate, OrderUpdate


def _order_items_with_food():
    order_items = cast(InstrumentedAttribute[list[OrderItemLink]], Order.items)
    item_food = cast(InstrumentedAttribute[FoodItem], OrderItemLink.food_item)
    return selectinload(order_items).selectinload(item_food)


async def _load_order_with_items(db: AsyncSession, order_id: int) -> Order:
    result = await db.execute(
        select(Order)
        .where(Order.id == order_id)
        .options(_order_items_with_food())
    )

    order = result.scalar_one_or_none()
    if not order:
        raise NotFoundException("Order", order_id)

    return order


async def create_order(db: AsyncSession, payload: OrderCreate) -> Order:
    # Customer must exist and be active
    customer = await db.get(Customer, payload.customer_id)

    if not customer or not customer.is_active:
        raise NotFoundException("Active customer", payload.customer_id)

    # Address must belong to that customer (composite-FK rule)
    address = await db.get(Address, payload.address_id)

    if not address or address.customer_id != payload.customer_id:
        raise ValidationException("Address does not belong to the given customer.")

    if not address.is_active:
        raise ValidationException("Cannot place an order using an inactive address.")

    if not payload.items:
        raise ValidationException("An order must contain at least one item.")

    # Reject duplicate lines (composite PK forbids them at DB level)
    food_ids = [i.food_item_id for i in payload.items]
    if len(food_ids) != len(set(food_ids)):
        raise ValidationException("Duplicate food_item_id in items; use quantity instead.")

    # Load & validate food items
    result = await db.execute(
        select(FoodItem).where(col(FoodItem.id).in_(food_ids))
    )
    food_map: dict[int, FoodItem] = {
        food.id: food
        for food in result.scalars().all()
        if food.id is not None
    }
    missing = [fid for fid in food_ids if fid not in food_map]

    if missing:
        raise NotFoundException("Food item(s)", missing)
    unavailable = [fid for fid, food in food_map.items() if not food.is_available]

    if unavailable:
        raise ValidationException(f"Food item(s) not available: {unavailable}")

    # Server-side price calculation (never trust client)
    total = Decimal("0.00")
    links: list[OrderItemLink] = []

    for line in payload.items:
        food = food_map[line.food_item_id]
        total += food.price * line.quantity
        links.append(
            OrderItemLink(
                food_item_id=line.food_item_id,
                quantity=line.quantity,
                unit_price=food.price,
            )
        )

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
    if order.id is None:
        raise RuntimeError("Order ID was not assigned after flush.")
    return await _load_order_with_items(db, order.id)


async def list_orders(
    db: AsyncSession,
    *,
    customer_id: int | None = None,
    status: OrderStatus | None = None,
    skip: int = 0,
    limit: int = 50,
) -> list[Order]:
    if skip < 0:
        raise ValidationException("skip must be greater than or equal to 0.")
    if limit < 1 or limit > 200:
        raise ValidationException("limit must be between 1 and 200.")

    stmt = select(Order).options(
        _order_items_with_food()
    )

    if customer_id is not None:
        stmt = stmt.where(Order.customer_id == customer_id)

    if status is not None:
        stmt = stmt.where(Order.status == status)

    stmt = stmt.order_by(col(Order.created_at).desc()).offset(skip).limit(limit)
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def get_order(db: AsyncSession, order_id: int) -> Order:
    return await _load_order_with_items(db, order_id)


async def update_order(db: AsyncSession, order_id: int, payload: OrderUpdate) -> Order:
    order = await _load_order_with_items(db, order_id)

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(order, field, value)
    await db.flush()
    if order.id is None:
        raise RuntimeError("Order ID is missing.")
    return await _load_order_with_items(db, order.id)


async def delete_order(db: AsyncSession, order_id: int) -> None:
    order = await db.get(Order, order_id)

    if not order:
        raise NotFoundException("Order", order_id)
    await db.delete(order)
    await db.flush()
