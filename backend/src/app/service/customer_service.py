# backend/src/app/services/customer_service.py
from __future__ import annotations
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import col, select
from ..exceptions import ConflictException, NotFoundException
from ..model.customers import Customer
from ..schema.customers import CustomerCreate, CustomerUpdate


async def create_customer(db: AsyncSession, payload: CustomerCreate) -> Customer:
    if payload.email:
        existing = await db.execute(select(Customer).where(Customer.email == payload.email))
        if existing.scalar_one_or_none():
            raise ConflictException("A customer with this email already exists.")
        
    customer = Customer(**payload.model_dump())
    db.add(customer)
    await db.flush()
    await db.refresh(customer)
    return customer


async def get_customer(db: AsyncSession, customer_id: int) -> Customer:
    customer = await db.get(Customer, customer_id)

    if not customer:
        raise NotFoundException("Customer", customer_id)

    return customer


async def list_customers(
    db: AsyncSession, *, is_active: bool | None = None, skip: int = 0, limit: int = 50
) -> list[Customer]:
    stmt = select(Customer)

    if is_active is not None:
        stmt = stmt.where(Customer.is_active == is_active)

    stmt = stmt.offset(skip).limit(limit).order_by(col(Customer.created_at).desc())
    result = await db.execute(stmt)

    return list(result.scalars().all())


async def update_customer(
    db: AsyncSession, customer_id: int, payload: CustomerUpdate
) -> Customer:
    customer = await get_customer(db, customer_id)

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(customer, field, value)

    await db.flush()
    await db.refresh(customer)
    return customer


async def soft_delete_customer(db: AsyncSession, customer_id: int) -> None:
    customer = await get_customer(db, customer_id)
    customer.is_active = False
    await db.flush()