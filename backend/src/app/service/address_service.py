# backend/src/app/services/address_service.py
from __future__ import annotations
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from sqlmodel import col, select

from ..exceptions import ConflictException, NotFoundException
from ..model.customers import Customer
from ..model.delivery_address import Address
from ..schema.delivery_address import AddressCreate, AddressUpdate


async def create_address(db: AsyncSession, payload: AddressCreate) -> Address:
    if not await db.get(Customer, payload.customer_id):
        raise NotFoundException("Customer", payload.customer_id)

    address = Address(**payload.model_dump())
    db.add(address)
    try:
        await db.flush()
    except IntegrityError:                 # uq_address_customer_label
        await db.rollback()
        raise ConflictException("This customer already has an address with this label.")
    await db.refresh(address)

    return address


async def get_address(db: AsyncSession, address_id: int) -> Address:
    address = await db.get(Address, address_id)

    if not address:
        raise NotFoundException("Address", address_id)

    return address


async def list_address(
    db: AsyncSession, *, customer_id: int | None = None, skip: int = 0, limit: int = 50
) -> list[Address]:
    stmt = select(Address)

    if customer_id is not None:
        stmt = stmt.where(Address.customer_id == customer_id)

    stmt = stmt.offset(skip).limit(limit).order_by(col(Address.id))
    result = await db.execute(stmt)

    return list(result.scalars().all())


async def update_address(
    db: AsyncSession, address_id: int, payload: AddressUpdate
) -> Address:
    address = await get_address(db, address_id)

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(address, field, value)

    try:
        await db.flush()
    except IntegrityError:                 # uq_address_customer_label
        await db.rollback()
        raise ConflictException("This customer already has an address with this label.")
    await db.refresh(address)

    return address


async def delete_address(db: AsyncSession, address_id: int) -> None:
    address = await get_address(db, address_id)

    if not address:
        raise NotFoundException("Address", address_id)
    try:
        await db.delete(address)
        await db.flush()
    except IntegrityError:                 # FK RESTRICT from orders
        await db.rollback()
        raise ConflictException("Cannot delete an address referenced by existing orders.")
