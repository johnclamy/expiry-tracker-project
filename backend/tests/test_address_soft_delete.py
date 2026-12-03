from datetime import datetime
from unittest.mock import AsyncMock

import pytest
from sqlalchemy import create_engine, insert, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import SQLModel

from src.app.model.delivery_address import Address
from src.app.model.enums import PropertyLocationLabel
from src.app.model.customers import Customer
from src.app.exceptions import ValidationException
from src.app.schema.order_item_link import OrderItemCreate
from src.app.schema.orders import OrderCreate
from src.app.service.order_service import create_order
from src.app.service.address_service import delete_address


@pytest.mark.asyncio
async def test_delete_address_marks_it_inactive_without_deleting() -> None:
    address = Address(
        id=1,
        customer_id=1,
        label=PropertyLocationLabel.HOME,
        street="1 Main Street",
        town="Town",
        city="City",
        postal_code="AB1 2CD",
    )
    db = AsyncMock(spec=AsyncSession)
    db.get.return_value = address

    await delete_address(db, 1)

    assert address.is_active is False
    db.flush.assert_awaited_once()
    db.delete.assert_not_awaited()


@pytest.mark.asyncio
async def test_new_order_rejects_an_inactive_address() -> None:
    customer = Customer(
        id=1,
        name="Customer",
        phone="1234567",
        is_active=True,
        created_at=datetime(2026, 12, 3),
        updated_at=datetime(2026, 12, 3),
    )
    address = Address(
        id=1,
        customer_id=1,
        label=PropertyLocationLabel.HOME,
        street="1 Main Street",
        town="Town",
        city="City",
        postal_code="AB1 2CD",
        is_active=False,
    )
    db = AsyncMock(spec=AsyncSession)
    db.get.side_effect = [customer, address]
    payload = OrderCreate(
        customer_id=1,
        address_id=1,
        items=[OrderItemCreate(food_item_id=1, quantity=1)],
    )

    with pytest.raises(ValidationException, match="inactive address"):
        await create_order(db, payload)

    db.execute.assert_not_awaited()


def test_archived_address_label_can_be_reused_but_active_label_is_unique() -> None:
    engine = create_engine("sqlite://")
    table = SQLModel.metadata.tables["delivery_addresses"]
    try:
        table.create(engine)
        with engine.begin() as connection:
            connection.execute(
                insert(table).values(
                    customer_id=1,
                    label=PropertyLocationLabel.HOME,
                    street="1 Main Street",
                    town="Town",
                    city="City",
                    postal_code="AB1 2CD",
                )
            )
            connection.execute(
                update(table).where(table.c.id == 1).values(is_active=False)
            )
            connection.execute(
                insert(table).values(
                    customer_id=1,
                    label=PropertyLocationLabel.HOME,
                    street="2 Main Street",
                    town="Town",
                    city="City",
                    postal_code="AB1 2CD",
                )
            )

        with pytest.raises(IntegrityError):
            with engine.begin() as connection:
                connection.execute(
                    insert(table).values(
                        customer_id=1,
                        label=PropertyLocationLabel.HOME,
                        street="3 Main Street",
                        town="Town",
                        city="City",
                        postal_code="AB1 2CD",
                    )
                )
    finally:
        engine.dispose()
