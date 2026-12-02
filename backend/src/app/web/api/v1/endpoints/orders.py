from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from .....data.db import get_db
from .....model.enums import OrderStatus
from .....schema.orders import OrderCreate, OrderRead, OrderUpdate
from .....service import order_service


router = APIRouter(prefix="/orders", tags=["Orders"])


@router.post("/", response_model=OrderRead, status_code=status.HTTP_201_CREATED)
async def create_order(payload: OrderCreate, db: AsyncSession = Depends(get_db)):
    return await order_service.create_order(db, payload)


@router.get("/", response_model=list[OrderRead])
async def list_orders(
    customer_id: int | None = Query(None),
    order_status: OrderStatus | None = Query(None, alias="status"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    return await order_service.list_orders(
        db, customer_id=customer_id, status=order_status, skip=skip, limit=limit
    )


@router.get("/{order_id}", response_model=OrderRead)
async def get_order(order_id: int, db: AsyncSession = Depends(get_db)):
    return await order_service.get_order(db, order_id)


@router.patch("/{order_id}", response_model=OrderRead)
async def update_order(order_id: int, payload: OrderUpdate, db: AsyncSession = Depends(get_db)):
    return await order_service.update_order(db, order_id, payload)


@router.delete("/{order_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_order(order_id: int, db: AsyncSession = Depends(get_db)):
    await order_service.delete_order(db, order_id)
