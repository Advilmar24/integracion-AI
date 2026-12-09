"""Esquemas Pydantic de productos y ventas."""
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

MAX_INT = 2_147_483_647
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
Category = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]
Price = Annotated[int, Field(strict=True, gt=0, le=MAX_INT)]
Quantity = Annotated[int, Field(strict=True, ge=0, le=MAX_INT)]


class ProductCreate(BaseModel):
    name: Name
    category: Category
    price: Price
    stock: Quantity
    min_stock: Quantity = 5


class ProductUpdate(BaseModel):
    name: Name
    category: Category
    price: Price
    stock: Quantity
    min_stock: Quantity


class ProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    category: str
    price: int
    stock: int
    min_stock: int
    active: bool


PaymentMethod = Literal["efectivo", "tarjeta", "transferencia"]
PositiveId = Annotated[int, Field(strict=True, ge=1, le=MAX_INT)]
SaleQuantity = Annotated[int, Field(strict=True, gt=0, le=MAX_INT)]


class SaleItemIn(BaseModel):
    product_id: PositiveId
    quantity: SaleQuantity


class SaleCreate(BaseModel):
    payment_method: PaymentMethod
    items: Annotated[list[SaleItemIn], Field(min_length=1)]


class LowStockOut(BaseModel):
    id: int
    name: str
    stock: int
    min_stock: int


class SaleCreatedOut(BaseModel):
    sale_id: int
    total: int
    created_at: str
    low_stock: list[LowStockOut]


class SaleItemOut(BaseModel):
    product_id: int
    product_name: str
    quantity: int
    unit_price: int
    subtotal: int


class SaleOut(BaseModel):
    id: int
    created_at: str
    total: int
    payment_method: str
    items: list[SaleItemOut]


class ByPayment(BaseModel):
    efectivo: int
    tarjeta: int
    transferencia: int


class SummaryOut(BaseModel):
    date: str
    total: int
    sales_count: int
    low_stock_count: int
    by_payment: ByPayment


class TopProductOut(BaseModel):
    name: str
    units: int
    revenue: int
