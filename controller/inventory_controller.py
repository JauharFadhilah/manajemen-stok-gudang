"""Controller master data gudang: kategori, supplier, dan barang (products)."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from controller.activity_log_controller import ActivityLogController
from model.database import DatabaseManager
from model.entities import Category, Product, Supplier, User


class ValidationError(Exception):
    """Exception untuk validasi input bisnis."""


class InventoryController:
    """Mengelola CRUD kategori, supplier, dan produk/barang gudang."""

    def __init__(self, db: DatabaseManager) -> None:
        self.db = db
        self.activity_log = ActivityLogController(db)

    # ------------------------------------------------------------------
    # KATEGORI
    # ------------------------------------------------------------------
    def list_categories(self, keyword: str = "") -> list[Category]:
        if keyword.strip():
            like = f"%{keyword.strip()}%"
            rows = self.db.fetch_all(
                """
                SELECT id, name, description, created_at, updated_at
                FROM categories
                WHERE name LIKE %s OR description LIKE %s
                ORDER BY name ASC
                """,
                (like, like),
            )
        else:
            rows = self.db.fetch_all(
                """
                SELECT id, name, description, created_at, updated_at
                FROM categories
                ORDER BY name ASC
                """
            )
        return [
            Category(
                id=row["id"],
                name=row["name"],
                description=row["description"] or "",
                created_at=row["created_at"],
                updated_at=row["updated_at"],
            )
            for row in rows
        ]

    def create_category(self, *, name: str, description: str, actor: User) -> int:
        clean_name = name.strip()
        if not clean_name:
            raise ValidationError("Nama kategori wajib diisi.")
        exists = self.db.fetch_one("SELECT id FROM categories WHERE name = %s", (clean_name,))
        if exists:
            raise ValidationError(f"Kategori '{clean_name}' sudah ada.")

        with self.db.transaction() as cursor:
            cursor.execute(
                "INSERT INTO categories (name, description) VALUES (%s, %s)",
                (clean_name, description.strip() or None),
            )
            new_id = int(cursor.lastrowid)
            self.activity_log.record_with_cursor(
                cursor,
                user=actor,
                action="CREATE_CATEGORY",
                module="Categories",
                target_id=new_id,
                description=f"Menambah kategori '{clean_name}'",
            )
            return new_id

    def update_category(self, *, category_id: int, name: str, description: str, actor: User) -> None:
        clean_name = name.strip()
        if not clean_name:
            raise ValidationError("Nama kategori wajib diisi.")
        duplicate = self.db.fetch_one(
            "SELECT id FROM categories WHERE name = %s AND id <> %s",
            (clean_name, category_id),
        )
        if duplicate:
            raise ValidationError(f"Kategori '{clean_name}' sudah dipakai.")

        with self.db.transaction() as cursor:
            cursor.execute(
                "UPDATE categories SET name = %s, description = %s WHERE id = %s",
                (clean_name, description.strip() or None, category_id),
            )
            self.activity_log.record_with_cursor(
                cursor,
                user=actor,
                action="UPDATE_CATEGORY",
                module="Categories",
                target_id=category_id,
                description=f"Memperbarui kategori '{clean_name}'",
            )

    def delete_category(self, *, category_id: int, actor: User) -> None:
        cat = self.db.fetch_one("SELECT id, name FROM categories WHERE id = %s", (category_id,))
        if not cat:
            raise ValidationError("Kategori tidak ditemukan.")
        used = self.db.fetch_one(
            "SELECT COUNT(*) AS total FROM products WHERE category_id = %s", (category_id,)
        )
        if used and int(used["total"]) > 0:
            raise ValidationError(
                f"Kategori '{cat['name']}' masih digunakan oleh {used['total']} barang."
            )

        with self.db.transaction() as cursor:
            cursor.execute("DELETE FROM categories WHERE id = %s", (category_id,))
            self.activity_log.record_with_cursor(
                cursor,
                user=actor,
                action="DELETE_CATEGORY",
                module="Categories",
                target_id=category_id,
                description=f"Menghapus kategori '{cat['name']}'",
            )

    # ------------------------------------------------------------------
    # SUPPLIER
    # ------------------------------------------------------------------
    def list_suppliers(self, keyword: str = "") -> list[Supplier]:
        if keyword.strip():
            like = f"%{keyword.strip()}%"
            rows = self.db.fetch_all(
                """
                SELECT id, code, name, phone, email, address, created_at, updated_at
                FROM suppliers
                WHERE code LIKE %s OR name LIKE %s OR phone LIKE %s
                ORDER BY name ASC
                """,
                (like, like, like),
            )
        else:
            rows = self.db.fetch_all(
                """
                SELECT id, code, name, phone, email, address, created_at, updated_at
                FROM suppliers
                ORDER BY name ASC
                """
            )
        return [
            Supplier(
                id=row["id"],
                code=row["code"],
                name=row["name"],
                phone=row["phone"] or "",
                email=row["email"] or "",
                address=row["address"] or "",
                created_at=row["created_at"],
                updated_at=row["updated_at"],
            )
            for row in rows
        ]

    def create_supplier(
        self,
        *,
        code: str,
        name: str,
        phone: str,
        email: str,
        address: str,
        actor: User,
    ) -> int:
        clean_code = code.strip().upper()
        clean_name = name.strip()
        if not clean_code or not clean_name:
            raise ValidationError("Kode dan nama supplier wajib diisi.")
        exists = self.db.fetch_one("SELECT id FROM suppliers WHERE code = %s", (clean_code,))
        if exists:
            raise ValidationError(f"Kode supplier '{clean_code}' sudah terdaftar.")

        with self.db.transaction() as cursor:
            cursor.execute(
                """
                INSERT INTO suppliers (code, name, phone, email, address)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (
                    clean_code,
                    clean_name,
                    phone.strip() or None,
                    email.strip() or None,
                    address.strip() or None,
                ),
            )
            new_id = int(cursor.lastrowid)
            self.activity_log.record_with_cursor(
                cursor,
                user=actor,
                action="CREATE_SUPPLIER",
                module="Suppliers",
                target_id=new_id,
                description=f"Menambah supplier '{clean_code} - {clean_name}'",
            )
            return new_id

    def update_supplier(
        self,
        *,
        supplier_id: int,
        code: str,
        name: str,
        phone: str,
        email: str,
        address: str,
        actor: User,
    ) -> None:
        clean_code = code.strip().upper()
        clean_name = name.strip()
        if not clean_code or not clean_name:
            raise ValidationError("Kode dan nama supplier wajib diisi.")
        duplicate = self.db.fetch_one(
            "SELECT id FROM suppliers WHERE code = %s AND id <> %s",
            (clean_code, supplier_id),
        )
        if duplicate:
            raise ValidationError(f"Kode supplier '{clean_code}' sudah dipakai supplier lain.")

        with self.db.transaction() as cursor:
            cursor.execute(
                """
                UPDATE suppliers
                SET code = %s, name = %s, phone = %s, email = %s, address = %s
                WHERE id = %s
                """,
                (
                    clean_code,
                    clean_name,
                    phone.strip() or None,
                    email.strip() or None,
                    address.strip() or None,
                    supplier_id,
                ),
            )
            self.activity_log.record_with_cursor(
                cursor,
                user=actor,
                action="UPDATE_SUPPLIER",
                module="Suppliers",
                target_id=supplier_id,
                description=f"Memperbarui supplier '{clean_code} - {clean_name}'",
            )

    def delete_supplier(self, *, supplier_id: int, actor: User) -> None:
        sup = self.db.fetch_one("SELECT id, code, name FROM suppliers WHERE id = %s", (supplier_id,))
        if not sup:
            raise ValidationError("Supplier tidak ditemukan.")
        used_tx = self.db.fetch_one(
            "SELECT COUNT(*) AS total FROM inbound_transactions WHERE supplier_id = %s",
            (supplier_id,),
        )
        if used_tx and int(used_tx["total"]) > 0:
            raise ValidationError(
                f"Supplier '{sup['name']}' memiliki {used_tx['total']} transaksi pembelian sehingga tidak dapat dihapus."
            )

        with self.db.transaction() as cursor:
            cursor.execute("DELETE FROM suppliers WHERE id = %s", (supplier_id,))
            self.activity_log.record_with_cursor(
                cursor,
                user=actor,
                action="DELETE_SUPPLIER",
                module="Suppliers",
                target_id=supplier_id,
                description=f"Menghapus supplier '{sup['code']} - {sup['name']}'",
            )

    # ------------------------------------------------------------------
    # PRODUK / BARANG
    # ------------------------------------------------------------------
    def list_products(self, keyword: str = "", category_id: int | None = None, low_stock_only: bool = False) -> list[Product]:
        conditions: list[str] = []
        params: list[Any] = []
        if keyword.strip():
            like = f"%{keyword.strip()}%"
            conditions.append("(p.sku LIKE %s OR p.name LIKE %s OR p.location LIKE %s)")
            params.extend([like, like, like])
        if category_id is not None:
            conditions.append("p.category_id = %s")
            params.append(category_id)
        if low_stock_only:
            conditions.append("p.stock <= p.min_stock")

        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        sql = f"""
            SELECT p.id, p.sku, p.name, p.category_id, p.supplier_id, p.unit,
                   p.purchase_price, p.selling_price, p.stock, p.min_stock, p.location,
                   p.created_at, p.updated_at,
                   c.name AS category_name,
                   COALESCE(s.name, '-') AS supplier_name
            FROM products p
            JOIN categories c ON c.id = p.category_id
            LEFT JOIN suppliers s ON s.id = p.supplier_id
            {where_clause}
            ORDER BY p.sku ASC
        """
        rows = self.db.fetch_all(sql, params)
        return [self._row_to_product(row) for row in rows]

    def get_product(self, product_id: int) -> Product | None:
        row = self.db.fetch_one(
            """
            SELECT p.id, p.sku, p.name, p.category_id, p.supplier_id, p.unit,
                   p.purchase_price, p.selling_price, p.stock, p.min_stock, p.location,
                   p.created_at, p.updated_at,
                   c.name AS category_name,
                   COALESCE(s.name, '-') AS supplier_name
            FROM products p
            JOIN categories c ON c.id = p.category_id
            LEFT JOIN suppliers s ON s.id = p.supplier_id
            WHERE p.id = %s
            """,
            (product_id,),
        )
        return self._row_to_product(row) if row else None

    def create_product(
        self,
        *,
        sku: str,
        name: str,
        category_id: int,
        supplier_id: int | None,
        unit: str,
        purchase_price: Decimal,
        selling_price: Decimal,
        stock: int,
        min_stock: int,
        location: str,
        actor: User,
    ) -> int:
        clean_sku = sku.strip().upper()
        clean_name = name.strip()
        if not clean_sku or not clean_name:
            raise ValidationError("SKU dan nama barang wajib diisi.")
        if stock < 0 or min_stock < 0:
            raise ValidationError("Stok dan stok minimum tidak boleh bernilai negatif.")
        if purchase_price < 0 or selling_price < 0:
            raise ValidationError("Harga beli dan harga jual tidak boleh negatif.")

        exists = self.db.fetch_one("SELECT id FROM products WHERE sku = %s", (clean_sku,))
        if exists:
            raise ValidationError(f"SKU '{clean_sku}' sudah digunakan barang lain.")

        with self.db.transaction() as cursor:
            cursor.execute(
                """
                INSERT INTO products (
                    sku, name, category_id, supplier_id, unit,
                    purchase_price, selling_price, stock, min_stock, location
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    clean_sku,
                    clean_name,
                    category_id,
                    supplier_id,
                    unit.strip() or "Pcs",
                    purchase_price,
                    selling_price,
                    stock,
                    min_stock,
                    location.strip() or None,
                ),
            )
            new_id = int(cursor.lastrowid)
            self.activity_log.record_with_cursor(
                cursor,
                user=actor,
                action="CREATE_PRODUCT",
                module="Products",
                target_id=new_id,
                description=f"Menambah barang '{clean_sku} - {clean_name}' (stok awal: {stock})",
            )
            return new_id

    def update_product(
        self,
        *,
        product_id: int,
        sku: str,
        name: str,
        category_id: int,
        supplier_id: int | None,
        unit: str,
        purchase_price: Decimal,
        selling_price: Decimal,
        min_stock: int,
        location: str,
        actor: User,
    ) -> None:
        """Memperbarui master barang; perubahan stok dilakukan via transaksi/opname."""
        clean_sku = sku.strip().upper()
        clean_name = name.strip()
        if not clean_sku or not clean_name:
            raise ValidationError("SKU dan nama barang wajib diisi.")
        if min_stock < 0 or purchase_price < 0 or selling_price < 0:
            raise ValidationError("Stok minimum dan harga tidak boleh negatif.")

        duplicate = self.db.fetch_one(
            "SELECT id FROM products WHERE sku = %s AND id <> %s",
            (clean_sku, product_id),
        )
        if duplicate:
            raise ValidationError(f"SKU '{clean_sku}' sudah dipakai barang lain.")

        with self.db.transaction() as cursor:
            cursor.execute(
                """
                UPDATE products
                SET sku = %s, name = %s, category_id = %s, supplier_id = %s,
                    unit = %s, purchase_price = %s, selling_price = %s,
                    min_stock = %s, location = %s
                WHERE id = %s
                """,
                (
                    clean_sku,
                    clean_name,
                    category_id,
                    supplier_id,
                    unit.strip() or "Pcs",
                    purchase_price,
                    selling_price,
                    min_stock,
                    location.strip() or None,
                    product_id,
                ),
            )
            self.activity_log.record_with_cursor(
                cursor,
                user=actor,
                action="UPDATE_PRODUCT",
                module="Products",
                target_id=product_id,
                description=f"Memperbarui master barang '{clean_sku} - {clean_name}'",
            )

    def delete_product(self, *, product_id: int, actor: User) -> None:
        prod = self.db.fetch_one("SELECT id, sku, name FROM products WHERE id = %s", (product_id,))
        if not prod:
            raise ValidationError("Barang tidak ditemukan.")

        used = self.db.fetch_one(
            """
            SELECT (
                (SELECT COUNT(*) FROM inbound_details WHERE product_id = %s) +
                (SELECT COUNT(*) FROM outbound_details WHERE product_id = %s) +
                (SELECT COUNT(*) FROM stock_opnames WHERE product_id = %s)
            ) AS total_ref
            """,
            (product_id, product_id, product_id),
        )
        if used and int(used["total_ref"]) > 0:
            raise ValidationError(
                f"Barang '{prod['sku']}' sudah memiliki riwayat transaksi sehingga tidak dapat dihapus."
            )

        with self.db.transaction() as cursor:
            cursor.execute("DELETE FROM products WHERE id = %s", (product_id,))
            self.activity_log.record_with_cursor(
                cursor,
                user=actor,
                action="DELETE_PRODUCT",
                module="Products",
                target_id=product_id,
                description=f"Menghapus barang '{prod['sku']} - {prod['name']}'",
            )

    @staticmethod
    def _row_to_product(row: dict[str, Any]) -> Product:
        return Product(
            id=row["id"],
            sku=row["sku"],
            name=row["name"],
            category_id=row["category_id"],
            supplier_id=row["supplier_id"],
            unit=row["unit"],
            purchase_price=Decimal(str(row["purchase_price"])),
            selling_price=Decimal(str(row["selling_price"])),
            stock=int(row["stock"]),
            min_stock=int(row["min_stock"]),
            location=row["location"] or "",
            category_name=row.get("category_name", ""),
            supplier_name=row.get("supplier_name", "-"),
            created_at=row.get("created_at"),
            updated_at=row.get("updated_at"),
        )
