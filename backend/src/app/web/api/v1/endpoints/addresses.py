from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from .....data.db import get_db
from .....schema.delivery_address import AddressCreate, AddressRead, AddressUpdate
from .....service import address_service


router = APIRouter(prefix="/addresses", tags=["Addresses"])


@router.post("/",response_model=AddressRead, status_code=status.HTTP_201_CREATED)
async def create_address(payload: AddressCreate, db: AsyncSession = Depends(get_db)):
    return await address_service.create_address(db, payload)


@router.get("/", response_model=list[AddressRead])
async def list_addresses(
    customer_id: int | None = Query(None, description="Filter by customer"),
    is_active: bool | None = Query(None, description="Filter by active status"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    return await address_service.list_address(
        db, customer_id=customer_id, is_active=is_active, skip=skip, limit=limit
    )


@router.get("/{address_id}", response_model=AddressRead)
async def get_address(address_id: int, db: AsyncSession = Depends(get_db)):
    return await address_service.get_address(db, address_id)


@router.patch("/{address_id}", response_model=AddressRead)
async def update_address(address_id: int, payload: AddressUpdate, db: AsyncSession = Depends(get_db)):
    return await address_service.update_address(db, address_id, payload)
       


@router.delete("/{address_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_address(address_id: int, db: AsyncSession = Depends(get_db)):
    return await address_service.delete_address(db, address_id)
