from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

OrderStatus = Literal["Pending", "Processing", "Shipped", "Delivered", "Cancelled"]


def _strip_required(value: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError("Field cannot be empty or whitespace")
    return cleaned


def _strip_optional(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned if cleaned else None


# ---------------------------------------------------------------------------
# Categories
# ---------------------------------------------------------------------------

class CategoryBase(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    description: str | None = Field(default=None, max_length=1000)

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        cleaned = _strip_required(v)
        if len(cleaned) < 2:
            raise ValueError("Category name must be at least 2 characters")
        return cleaned

    @field_validator("description")
    @classmethod
    def validate_description(cls, v: str | None) -> str | None:
        return _strip_optional(v)


class CategoryCreate(CategoryBase):
    pass


class CategoryUpdate(CategoryBase):
    pass


class CategoryProductSummary(BaseModel):
    id: int
    name: str
    description: str | None = None
    price: Decimal
    stock_quantity: int

    model_config = ConfigDict(from_attributes=True)


class CategoryResponse(BaseModel):
    id: int
    name: str
    description: str | None = None
    product_count: int = 0
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CategoryDetailResponse(CategoryResponse):
    products: list[CategoryProductSummary] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Products
# ---------------------------------------------------------------------------

class ProductBase(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    description: str | None = Field(default=None, max_length=2000)
    price: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    stock_quantity: int = Field(default=0, ge=0)
    category_id: int = Field(gt=0)

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        cleaned = _strip_required(v)
        if len(cleaned) < 2:
            raise ValueError("Product name must be at least 2 characters")
        return cleaned

    @field_validator("description")
    @classmethod
    def validate_description(cls, v: str | None) -> str | None:
        return _strip_optional(v)


class ProductCreate(ProductBase):
    pass


class ProductUpdate(ProductBase):
    pass


class ProductPatch(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=100)
    description: str | None = Field(default=None, max_length=2000)
    price: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)
    stock_quantity: int | None = Field(default=None, ge=0)
    category_id: int | None = Field(default=None, gt=0)

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str | None) -> str | None:
        if v is None:
            return None
        cleaned = _strip_required(v)
        if len(cleaned) < 2:
            raise ValueError("Product name must be at least 2 characters")
        return cleaned

    @field_validator("description")
    @classmethod
    def validate_description(cls, v: str | None) -> str | None:
        return _strip_optional(v)


class ProductResponse(BaseModel):
    id: int
    name: str
    description: str | None = None
    price: Decimal
    stock_quantity: int
    category_id: int
    category_name: str | None = None
    is_low_stock: bool = False
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Orders & Order Items
# ---------------------------------------------------------------------------

class OrderItemInput(BaseModel):
    product_id: int = Field(gt=0)
    quantity: int = Field(gt=0)


class OrderCreate(BaseModel):
    customer_name: str = Field(min_length=2, max_length=120)
    customer_email: EmailStr
    customer_phone: str = Field(min_length=5, max_length=30)
    status: OrderStatus = "Pending"
    items: list[OrderItemInput] = Field(min_length=1)

    @field_validator("customer_name")
    @classmethod
    def validate_customer_name(cls, v: str) -> str:
        cleaned = _strip_required(v)
        if len(cleaned) < 2:
            raise ValueError("Customer name must be at least 2 characters")
        return cleaned

    @field_validator("customer_phone")
    @classmethod
    def validate_customer_phone(cls, v: str) -> str:
        cleaned = _strip_required(v)
        if len(cleaned) < 5:
            raise ValueError("Customer phone must be at least 5 characters")
        return cleaned


class OrderUpdate(BaseModel):
    customer_name: str = Field(min_length=2, max_length=120)
    customer_email: EmailStr
    customer_phone: str = Field(min_length=5, max_length=30)
    status: OrderStatus | None = None
    items: list[OrderItemInput] | None = Field(default=None, min_length=1)

    @field_validator("customer_name")
    @classmethod
    def validate_customer_name(cls, v: str) -> str:
        cleaned = _strip_required(v)
        if len(cleaned) < 2:
            raise ValueError("Customer name must be at least 2 characters")
        return cleaned

    @field_validator("customer_phone")
    @classmethod
    def validate_customer_phone(cls, v: str) -> str:
        cleaned = _strip_required(v)
        if len(cleaned) < 5:
            raise ValueError("Customer phone must be at least 5 characters")
        return cleaned


class OrderStatusUpdate(BaseModel):
    status: OrderStatus


class OrderItemResponse(BaseModel):
    id: int
    product_id: int
    product_name: str
    quantity: int
    unit_price: Decimal
    subtotal: Decimal

    model_config = ConfigDict(from_attributes=True)


class OrderResponse(BaseModel):
    id: int
    customer_name: str
    customer_email: str
    customer_phone: str
    total_amount: Decimal
    status: OrderStatus
    created_at: datetime
    updated_at: datetime
    items: list[OrderItemResponse] = Field(default_factory=list)
    item_count: int = 0

    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------

class DashboardStatsResponse(BaseModel):
    total_products: int
    total_categories: int
    total_orders: int
    pending_orders: int
    processing_orders: int
    shipped_orders: int
    delivered_orders: int
    cancelled_orders: int
    total_inventory_quantity: int
    total_revenue: Decimal
    low_stock_count: int
    low_stock_threshold: int
