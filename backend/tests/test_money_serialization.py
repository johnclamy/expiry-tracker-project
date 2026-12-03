import json
from datetime import datetime
from decimal import Decimal

import pytest

from src.app.model.enums import OrderStatus
from src.app.schema.food_item import FoodItemRead
from src.app.schema.order_item_link import OrderItemRead
from src.app.schema.orders import OrderRead


@pytest.mark.parametrize(
    ("model", "field_path", "expected"),
    [
        (
            FoodItemRead(id=1, name="Pizza", price=Decimal("12")),
            ("price",),
            "12.00",
        ),
        (
            FoodItemRead(id=2, name="Salad", price=Decimal("12.5")),
            ("price",),
            "12.50",
        ),
        (
            FoodItemRead(id=3, name="Large order", price=Decimal("9007199254740993.01")),
            ("price",),
            "9007199254740993.01",
        ),
        (
            OrderItemRead(
                food_item_id=1,
                quantity=1,
                unit_price=Decimal("3.4"),
            ),
            ("unit_price",),
            "3.40",
        ),
        (
            OrderItemRead(
                food_item_id=1,
                quantity=1,
                unit_price=Decimal("3.45"),
                food_item=FoodItemRead(id=1, name="Pizza", price=Decimal("3")),
            ),
            ("food_item", "price"),
            "3.00",
        ),
        (
            OrderRead(
                id=1,
                customer_id=1,
                address_id=1,
                status=OrderStatus.PREPARING,
                amount=Decimal("6.9"),
                currency="GBP",
                created_at=datetime(2026, 12, 3),
                updated_at=datetime(2026, 12, 3),
            ),
            ("amount",),
            "6.90",
        ),
    ],
)
def test_money_fields_serialize_as_two_decimal_strings(
    model: FoodItemRead | OrderItemRead | OrderRead,
    field_path: tuple[str, ...],
    expected: str,
) -> None:
    payload = json.loads(model.model_dump_json())
    field_value = payload
    for field in field_path:
        field_value = field_value[field]

    assert field_value == expected
    assert isinstance(field_value, str)
    assert len(field_value.rsplit(".", maxsplit=1)[-1]) == 2


@pytest.mark.parametrize(
    ("model", "field_name"),
    [
        (FoodItemRead, "price"),
        (OrderItemRead, "unit_price"),
        (OrderRead, "amount"),
    ],
)
def test_money_serialization_schema_advertises_strings(
    model: type[FoodItemRead] | type[OrderItemRead] | type[OrderRead],
    field_name: str,
) -> None:
    schema = model.model_json_schema(mode="serialization")

    assert schema["properties"][field_name]["type"] == "string"
