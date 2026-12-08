"""Entitas domain untuk aplikasi Manajemen Stok Gudang."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal

ROLES: tuple[str, ...] = ("Admin", "Staf Gudang", "Manajer Gudang")
OPNAME_REASONS: tuple[str, ...] = (
    "Tidak Ada",
    "Barang Hilang",
    "Barang Rusak",
    "Barang Expired",
)


@dataclass
class User:
    id: int | None
    full_name: str
    username: str
    role: str
    is_active: bool = True
    password_hash: str = ""
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass
class Category:
    id: int | None
    name: str
    description: str = ""
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass
class Supplier:
    id: int | None
    code: str
    name: str
    phone: str = ""
    email: str = ""
    address: str = ""
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass
class Product:
    id: int | None
    sku: str
    name: str
    category_id: int
    supplier_id: int | None = None
    unit: str = "Pcs"
    purchase_price: Decimal = Decimal("0.00")
    selling_price: Decimal = Decimal("0.00")
    stock: int = 0
    min_stock: int = 5
    location: str = ""
    category_name: str = ""
    supplier_name: str = ""
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass
class InboundDetail:
    product_id: int
    qty: int
    unit_cost: Decimal
    subtotal: Decimal
    id: int | None = None
    inbound_id: int | None = None
    product_sku: str = ""
    product_name: str = ""


@dataclass
class InboundTransaction:
    id: int | None
    reference_no: str
    transaction_date: date
    supplier_id: int
    user_id: int
    total_items: int = 0
    total_amount: Decimal = Decimal("0.00")
    notes: str = ""
    supplier_name: str = ""
    username: str = ""
    details: list[InboundDetail] = field(default_factory=list)
    created_at: datetime | None = None


@dataclass
class OutboundDetail:
    product_id: int
    qty: int
    unit_price: Decimal
    subtotal: Decimal
    id: int | None = None
    outbound_id: int | None = None
    product_sku: str = ""
    product_name: str = ""


@dataclass
class OutboundTransaction:
    id: int | None
    reference_no: str
    transaction_date: date
    destination: str
    user_id: int
    total_items: int = 0
    total_amount: Decimal = Decimal("0.00")
    notes: str = ""
    username: str = ""
    details: list[OutboundDetail] = field(default_factory=list)
    created_at: datetime | None = None


@dataclass
class StockOpname:
    id: int | None
    opname_no: str
    opname_date: date
    product_id: int
    user_id: int
    system_stock: int
    physical_stock: int
    discrepancy: int
    reason: str = "Tidak Ada"
    notes: str = ""
    product_sku: str = ""
    product_name: str = ""
    username: str = ""
    created_at: datetime | None = None


@dataclass
class StockMovement:
    id: int | None
    product_id: int
    user_id: int
    movement_type: str
    qty_change: int
    stock_before: int
    stock_after: int
    reference_type: str
    reference_id: int
    reference_no: str
    notes: str = ""
    product_sku: str = ""
    product_name: str = ""
    username: str = ""
    created_at: datetime | None = None


@dataclass
class ActivityLog:
    id: int | None
    user_id: int | None
    username: str
    role: str
    action: str
    module: str
    target_id: str | None
    description: str
    created_at: datetime | None = None
