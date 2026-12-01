from __future__ import annotations
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import col, select
from .....data.db import get_db
from .....model.customers import Customer
from .....model.delivery_address import Address
from .....schema.delivery_address import AddressCreate, AddressRead, AddressUpdate


router = APIRouter(prefix="/addresses", tags=["Addresses"])


@router.post(
    "/",
    response_model=AddressRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a delivery address for a customer",
)
async def create_address(
    payload: AddressCreate,
    db: AsyncSession = Depends(get_db),
):
    # Validate parent customer exists
    customer = await db.get(Customer, payload.customer_id)
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found.")

    address = Address(**payload.model_dump())
    db.add(address)
    try:
        await db.flush()
    except Exception:
        # UniqueConstraint("customer_id", "label") violated
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This customer already has an address with this label.",
        )
    await db.refresh(address)
    return address


@router.get(
    "/",
    response_model=list[AddressRead],
    summary="List addresses (optionally by customer)",
)
async def list_addresses(
    customer_id: int | None = Query(None, description="Filter by customer"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Address)
    if customer_id is not None:
        stmt = stmt.where(Address.customer_id == customer_id)
    stmt = stmt.offset(skip).limit(limit).order_by(col(Address.id))
    result = await db.execute(stmt)
    return result.scalars().all()


@router.get(
    "/{address_id}",
    response_model=AddressRead,
    summary="Get an address by ID",
)
async def get_address(
    address_id: int,
    db: AsyncSession = Depends(get_db),
):
    address = await db.get(Address, address_id)
    if not address:
        raise HTTPException(status_code=404, detail="Address not found.")
    return address


@router.patch(
    "/{address_id}",
    response_model=AddressRead,
    summary="Partially update an address",
)
async def update_address(
    address_id: int,
    payload: AddressUpdate,
    db: AsyncSession = Depends(get_db),
):
    address = await db.get(Address, address_id)
    if not address:
        raise HTTPException(status_code=404, detail="Address not found.")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(address, field, value)

    try:
        await db.flush()
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This customer already has an address with this label.",
        )
    await db.refresh(address)
    return address


@router.delete(
    "/{address_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete an address",
)
async def delete_address(
    address_id: int,
    db: AsyncSession = Depends(get_db),
):
    address = await db.get(Address, address_id)
    if not address:
        raise HTTPException(status_code=404, detail="Address not found.")

    # Orders FK uses RESTRICT, so deletes are blocked if any order references this address.
    try:
        await db.delete(address)
        await db.flush()
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot delete an address referenced by existing orders.",
        )
