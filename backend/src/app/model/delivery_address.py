from typing import TYPE_CHECKING
from sqlalchemy import Index, text
from sqlmodel import Field, Relationship, SQLModel
from .enums import PropertyLocationLabel


# =========================================
#       RELATIVE IMPORTS (TYPE CHECKING)
# =========================================
if TYPE_CHECKING:
    from .customers import Customer
    from .orders import Order


# ===========================================
#      CUSTOMER ADDRESS TABLE DEFINITION                
# ===========================================

class Address(SQLModel, table=True):
    """Represents a specific delivery location saved by a customer."""

    __tablename__ = "delivery_addresses" # type: ignore
    __table_args__ = (
        # A customer can reuse a label after its previous address is archived.
        Index(
            "uq_address_customer_label_active",
            "customer_id",
            "label",
            unique=True,
            sqlite_where=text("is_active = 1"),
        ),
    )

    id: int | None = Field(default=None, primary_key=True)
    customer_id: int = Field(
        foreign_key="customers.id",
        nullable=False,
        ondelete="CASCADE",
    )
    
    label: PropertyLocationLabel = Field(default=PropertyLocationLabel.HOME)
    street: str= Field(max_length=200)
    town: str = Field(max_length=120)
    city: str = Field(max_length=120)
    postal_code: str = Field(max_length=32)
    is_active: bool = Field(default=True, index=True)

    # Relationships
    customer: "Customer" = Relationship(back_populates="addresses")
    orders: list["Order"] = Relationship(
        back_populates="address",
        sa_relationship_kwargs={
            "cascade": "all, delete-orphan",
            "foreign_keys": "Order.address_id",
        },
    )
