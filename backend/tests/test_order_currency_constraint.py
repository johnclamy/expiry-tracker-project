from decimal import Decimal

import pytest
from sqlalchemy import create_engine, insert
from sqlalchemy.exc import IntegrityError

from src.app.model.enums import OrderStatus
from src.app.model.orders import Order


def test_order_currency_is_restricted_to_gbp() -> None:
    engine = create_engine("sqlite://")
    try:
        Order.__table__.create(engine)  # pyright: ignore[reportAttributeAccessIssue]

        with engine.begin() as connection:
            connection.execute(
                insert(Order).values(
                    customer_id=1,
                    address_id=1,
                    status=OrderStatus.PREPARING,
                    amount=Decimal("1.00"),
                    currency="GBP",
                )
            )

        with pytest.raises(IntegrityError):
            with engine.begin() as connection:
                connection.execute(
                    insert(Order).values(
                        customer_id=1,
                        address_id=1,
                        status=OrderStatus.PREPARING,
                        amount=Decimal("1.00"),
                        currency="USD",
                    )
                )
    finally:
        engine.dispose()
