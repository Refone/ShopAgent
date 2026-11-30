from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from shopagent.common.utils import get_utcnow


class ECOrmBase(DeclarativeBase):
    """SQLAlchemy declarative base for ecommerce service database entities."""


class User(ECOrmBase):
    """Demo shopper or staff account used by the ecommerce service.

    Attributes:
        id: Business user identifier exposed to external systems.
        name: Display name.
        membership: Membership tier or staff label.
        risk_level: Risk level used by demo business rules.
    """

    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    membership: Mapped[str] = mapped_column(String(40), default="普通会员")
    risk_level: Mapped[str] = mapped_column(String(20), default="normal")


class Product(ECOrmBase):
    """Product sold by the demo shop.

    Attributes:
        id: Product identifier.
        name: Product name.
        category: Product category.
        price: Unit price.
        stock: Available stock.
        status: Product status, active or off shelf.
        description: Product description.
        specs: Structured specification map.
    """

    __tablename__ = "products"

    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    name: Mapped[str] = mapped_column(String(160), index=True)
    category: Mapped[str] = mapped_column(String(80), index=True)
    price: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    stock: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(20), default="active")
    description: Mapped[str] = mapped_column(Text)
    specs: Mapped[dict] = mapped_column(JSONB, default=dict)


class Order(ECOrmBase):
    """Order placed by a shopper.

    Attributes:
        id: Order identifier.
        user_id: Owning user id.
        status: Order status, such as paid, shipped, completed or cancelled.
        total_amount: Order total amount.
        address: Shipping address.
        created_at: Creation time in UTC with timezone.
        items: Order line items.
        logistics: Logistics record, only present after the order is shipped.
    """

    __tablename__ = "orders"

    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    status: Mapped[str] = mapped_column(String(30), index=True)
    total_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    address: Mapped[str] = mapped_column(String(300))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=get_utcnow
    )
    items: Mapped[list["OrderItem"]] = relationship(
        back_populates="order", cascade="all, delete-orphan", lazy="selectin"
    )
    logistics: Mapped["Logistics | None"] = relationship(
        back_populates="order", cascade="all, delete-orphan", lazy="selectin"
    )


class OrderItem(ECOrmBase):
    """Order line item snapshot.

    Product name and unit price are copied when the order is placed, so later
    product changes do not alter historical orders.

    Attributes:
        id: Internal auto-increment primary key.
        order_id: Owning order id.
        product_id: Purchased product id.
        product_name: Product name snapshot.
        quantity: Purchased quantity.
        unit_price: Unit price snapshot.
        order: Owning order.
    """

    __tablename__ = "order_items"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    order_id: Mapped[str] = mapped_column(ForeignKey("orders.id"), index=True)
    product_id: Mapped[str] = mapped_column(ForeignKey("products.id"))
    product_name: Mapped[str] = mapped_column(String(160))
    quantity: Mapped[int] = mapped_column(Integer)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    order: Mapped[Order] = relationship(back_populates="items")


class Logistics(ECOrmBase):
    """Logistics information of a shipped order.

    Attributes:
        id: Internal auto-increment primary key.
        order_id: Owning order id; one logistics record per order.
        company: Express company name.
        tracking_number: Tracking number.
        status: Logistics status.
        latest_event: Latest logistics event text.
        events: List of tracking events.
        order: Owning order.
    """

    __tablename__ = "logistics"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    order_id: Mapped[str] = mapped_column(ForeignKey("orders.id"), unique=True)
    company: Mapped[str] = mapped_column(String(80))
    tracking_number: Mapped[str] = mapped_column(String(80))
    status: Mapped[str] = mapped_column(String(30))
    latest_event: Mapped[str] = mapped_column(String(300))
    events: Mapped[list] = mapped_column(JSONB, default=list)
    order: Mapped[Order] = relationship(back_populates="logistics")


class AfterSale(ECOrmBase):
    """After-sale request of an order.

    Attributes:
        id: After-sale identifier.
        user_id: Owning user id.
        order_id: Related order id.
        kind: After-sale kind, one of refund, return or exchange.
        reason: Application reason.
        status: After-sale status, starts as pending.
        created_at: Creation time in UTC with timezone.
    """

    __tablename__ = "after_sales"

    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(40), index=True)
    order_id: Mapped[str] = mapped_column(ForeignKey("orders.id"), index=True)
    kind: Mapped[str] = mapped_column(String(20))
    reason: Mapped[str] = mapped_column(String(300))
    status: Mapped[str] = mapped_column(String(30), default="pending")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=get_utcnow
    )


class IdempotencyRecord(ECOrmBase):
    """Cached response of a write operation keyed by the client idempotency key.

    Attributes:
        key: Client idempotency key.
        user_id: User who performed the operation.
        operation: Operation name, used to reject key reuse across operations.
        response: Cached response payload.
        created_at: Creation time in UTC with timezone.
    """

    __tablename__ = "idempotency_records"

    key: Mapped[str] = mapped_column(String(160), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(40), index=True)
    operation: Mapped[str] = mapped_column(String(80))
    response: Mapped[dict] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=get_utcnow
    )
