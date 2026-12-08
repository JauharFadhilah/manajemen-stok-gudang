"""Controller transaksi stok atomik: Inbound, Outbound, dan Stock Opname."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any

from controller.activity_log_controller import ActivityLogController
from controller.inventory_controller import ValidationError
from model.database import DatabaseManager
from model.entities import (
    OPNAME_REASONS,
    InboundDetail,
    InboundTransaction,
    OutboundDetail,
    OutboundTransaction,
    StockOpname,
    User,
)


class InsufficientStockError(ValidationError):
    """Exception ketika stok barang tidak mencukupi untuk transaksi keluar."""


class StockTransactionController:
    """Mengelola transaksi pembelian (inbound), barang keluar (outbound), dan stok opname."""

    def __init__(self, db: DatabaseManager) -> None:
        self.db = db
        self.activity_log = ActivityLogController(db)

    def generate_reference_no(self, prefix: str, table: str, column: str, tx_date: date) -> str:
        """Membuat nomor referensi otomatis berformat PREFIX-YYYYMMDD-XXX."""
        date_part = tx_date.strftime("%Y%m%d")
        like_pattern = f"{prefix}-{date_part}-%"
        row = self.db.fetch_one(
            f"SELECT COUNT(*) AS total FROM `{table}` WHERE `{column}` LIKE %s",
            (like_pattern,),
        )
        seq = (int(row["total"]) if row else 0) + 1
        candidate = f"{prefix}-{date_part}-{seq:03d}"
        while self.db.fetch_one(f"SELECT id FROM `{table}` WHERE `{column}` = %s", (candidate,)):
            seq += 1
            candidate = f"{prefix}-{date_part}-{seq:03d}"
        return candidate

    # ------------------------------------------------------------------
    # TRANSAKSI INBOUND (PEMBELIAN / KULAAN)
    # ------------------------------------------------------------------
    def list_inbounds(self, keyword: str = "") -> list[InboundTransaction]:
        params: list[Any] = []
        where_clause = ""
        if keyword.strip():
            like = f"%{keyword.strip()}%"
            where_clause = "WHERE it.reference_no LIKE %s OR s.name LIKE %s OR it.notes LIKE %s"
            params.extend([like, like, like])

        rows = self.db.fetch_all(
            f"""
            SELECT it.id, it.reference_no, it.transaction_date, it.supplier_id, it.user_id,
                   it.total_items, it.total_amount, it.notes, it.created_at,
                   s.name AS supplier_name, u.username AS username
            FROM inbound_transactions it
            JOIN suppliers s ON s.id = it.supplier_id
            JOIN users u ON u.id = it.user_id
            {where_clause}
            ORDER BY it.transaction_date DESC, it.id DESC
            """,
            params,
        )
        return [
            InboundTransaction(
                id=row["id"],
                reference_no=row["reference_no"],
                transaction_date=row["transaction_date"],
                supplier_id=row["supplier_id"],
                user_id=row["user_id"],
                total_items=int(row["total_items"]),
                total_amount=Decimal(str(row["total_amount"])),
                notes=row["notes"] or "",
                supplier_name=row["supplier_name"],
                username=row["username"],
                created_at=row["created_at"],
            )
            for row in rows
        ]

    def get_inbound_details(self, inbound_id: int) -> list[InboundDetail]:
        rows = self.db.fetch_all(
            """
            SELECT idet.id, idet.inbound_id, idet.product_id, idet.qty, idet.unit_cost, idet.subtotal,
                   p.sku AS product_sku, p.name AS product_name
            FROM inbound_details idet
            JOIN products p ON p.id = idet.product_id
            WHERE idet.inbound_id = %s
            ORDER BY idet.id ASC
            """,
            (inbound_id,),
        )
        return [
            InboundDetail(
                id=row["id"],
                inbound_id=row["inbound_id"],
                product_id=row["product_id"],
                qty=int(row["qty"]),
                unit_cost=Decimal(str(row["unit_cost"])),
                subtotal=Decimal(str(row["subtotal"])),
                product_sku=row["product_sku"],
                product_name=row["product_name"],
            )
            for row in rows
        ]

    def create_inbound(
        self,
        *,
        reference_no: str,
        transaction_date: date,
        supplier_id: int,
        notes: str,
        items: list[dict[str, Any]],
        actor: User,
    ) -> int:
        """Menyimpan transaksi inbound, detail, penambahan stok, mutasi, dan log secara atomik."""
        clean_ref = reference_no.strip().upper()
        if not clean_ref:
            raise ValidationError("Nomor referensi transaksi masuk wajib diisi.")
        if not items:
            raise ValidationError("Tambahkan minimal 1 barang pada transaksi masuk.")
        if actor.id is None:
            raise ValidationError("Sesi pengguna tidak valid.")

        existing = self.db.fetch_one(
            "SELECT id FROM inbound_transactions WHERE reference_no = %s",
            (clean_ref,),
        )
        if existing:
            raise ValidationError(f"Nomor referensi '{clean_ref}' sudah digunakan.")

        total_items = sum(int(item["qty"]) for item in items)
        total_amount = sum(Decimal(str(item["qty"])) * Decimal(str(item["unit_cost"])) for item in items)

        with self.db.transaction() as cursor:
            cursor.execute(
                """
                INSERT INTO inbound_transactions (
                    reference_no, transaction_date, supplier_id, user_id,
                    total_items, total_amount, notes
                ) VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    clean_ref,
                    transaction_date,
                    supplier_id,
                    actor.id,
                    total_items,
                    total_amount,
                    notes.strip() or None,
                ),
            )
            inbound_id = int(cursor.lastrowid)

            for item in items:
                product_id = int(item["product_id"])
                qty = int(item["qty"])
                unit_cost = Decimal(str(item["unit_cost"]))
                if qty <= 0:
                    raise ValidationError("Jumlah (qty) barang masuk harus lebih dari 0.")
                if unit_cost < 0:
                    raise ValidationError("Harga beli satuan tidak boleh negatif.")

                cursor.execute(
                    "SELECT id, sku, name, stock FROM products WHERE id = %s FOR UPDATE",
                    (product_id,),
                )
                product = cursor.fetchone()
                if not product:
                    raise ValidationError(f"Barang dengan ID {product_id} tidak ditemukan.")

                stock_before = int(product["stock"])
                stock_after = stock_before + qty
                subtotal = unit_cost * qty

                cursor.execute(
                    """
                    INSERT INTO inbound_details (inbound_id, product_id, qty, unit_cost, subtotal)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (inbound_id, product_id, qty, unit_cost, subtotal),
                )
                cursor.execute(
                    "UPDATE products SET stock = %s WHERE id = %s",
                    (stock_after, product_id),
                )
                self._insert_stock_movement(
                    cursor,
                    product_id=product_id,
                    user_id=actor.id,
                    movement_type="IN",
                    qty_change=qty,
                    stock_before=stock_before,
                    stock_after=stock_after,
                    reference_type="INBOUND",
                    reference_id=inbound_id,
                    reference_no=clean_ref,
                    notes=f"Pembelian / barang masuk ({product['sku']})",
                )

            self.activity_log.record_with_cursor(
                cursor,
                user=actor,
                action="CREATE_INBOUND",
                module="Inbound",
                target_id=clean_ref,
                description=(
                    f"Transaksi masuk '{clean_ref}' sebanyak {total_items} unit "
                    f"senilai Rp {total_amount:,.2f}"
                ),
            )
            return inbound_id

    # ------------------------------------------------------------------
    # TRANSAKSI OUTBOUND (BARANG KELUAR)
    # ------------------------------------------------------------------
    def list_outbounds(self, keyword: str = "") -> list[OutboundTransaction]:
        params: list[Any] = []
        where_clause = ""
        if keyword.strip():
            like = f"%{keyword.strip()}%"
            where_clause = "WHERE ot.reference_no LIKE %s OR ot.destination LIKE %s OR ot.notes LIKE %s"
            params.extend([like, like, like])

        rows = self.db.fetch_all(
            f"""
            SELECT ot.id, ot.reference_no, ot.transaction_date, ot.destination, ot.user_id,
                   ot.total_items, ot.total_amount, ot.notes, ot.created_at,
                   u.username AS username
            FROM outbound_transactions ot
            JOIN users u ON u.id = ot.user_id
            {where_clause}
            ORDER BY ot.transaction_date DESC, ot.id DESC
            """,
            params,
        )
        return [
            OutboundTransaction(
                id=row["id"],
                reference_no=row["reference_no"],
                transaction_date=row["transaction_date"],
                destination=row["destination"],
                user_id=row["user_id"],
                total_items=int(row["total_items"]),
                total_amount=Decimal(str(row["total_amount"])),
                notes=row["notes"] or "",
                username=row["username"],
                created_at=row["created_at"],
            )
            for row in rows
        ]

    def get_outbound_details(self, outbound_id: int) -> list[OutboundDetail]:
        rows = self.db.fetch_all(
            """
            SELECT odet.id, odet.outbound_id, odet.product_id, odet.qty, odet.unit_price, odet.subtotal,
                   p.sku AS product_sku, p.name AS product_name
            FROM outbound_details odet
            JOIN products p ON p.id = odet.product_id
            WHERE odet.outbound_id = %s
            ORDER BY odet.id ASC
            """,
            (outbound_id,),
        )
        return [
            OutboundDetail(
                id=row["id"],
                outbound_id=row["outbound_id"],
                product_id=row["product_id"],
                qty=int(row["qty"]),
                unit_price=Decimal(str(row["unit_price"])),
                subtotal=Decimal(str(row["subtotal"])),
                product_sku=row["product_sku"],
                product_name=row["product_name"],
            )
            for row in rows
        ]

    def create_outbound(
        self,
        *,
        reference_no: str,
        transaction_date: date,
        destination: str,
        notes: str,
        items: list[dict[str, Any]],
        actor: User,
    ) -> int:
        """Menyimpan transaksi outbound dengan validasi stok mencukupi secara atomik."""
        clean_ref = reference_no.strip().upper()
        clean_dest = destination.strip()
        if not clean_ref:
            raise ValidationError("Nomor referensi barang keluar wajib diisi.")
        if not clean_dest:
            raise ValidationError("Tujuan / penerima barang keluar wajib diisi.")
        if not items:
            raise ValidationError("Tambahkan minimal 1 barang pada transaksi keluar.")
        if actor.id is None:
            raise ValidationError("Sesi pengguna tidak valid.")

        existing = self.db.fetch_one(
            "SELECT id FROM outbound_transactions WHERE reference_no = %s",
            (clean_ref,),
        )
        if existing:
            raise ValidationError(f"Nomor referensi '{clean_ref}' sudah digunakan.")

        total_items = sum(int(item["qty"]) for item in items)
        total_amount = sum(Decimal(str(item["qty"])) * Decimal(str(item["unit_price"])) for item in items)

        with self.db.transaction() as cursor:
            cursor.execute(
                """
                INSERT INTO outbound_transactions (
                    reference_no, transaction_date, destination, user_id,
                    total_items, total_amount, notes
                ) VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    clean_ref,
                    transaction_date,
                    clean_dest,
                    actor.id,
                    total_items,
                    total_amount,
                    notes.strip() or None,
                ),
            )
            outbound_id = int(cursor.lastrowid)

            for item in items:
                product_id = int(item["product_id"])
                qty = int(item["qty"])
                unit_price = Decimal(str(item["unit_price"]))
                if qty <= 0:
                    raise ValidationError("Jumlah (qty) barang keluar harus lebih dari 0.")
                if unit_price < 0:
                    raise ValidationError("Harga satuan tidak boleh negatif.")

                cursor.execute(
                    "SELECT id, sku, name, stock FROM products WHERE id = %s FOR UPDATE",
                    (product_id,),
                )
                product = cursor.fetchone()
                if not product:
                    raise ValidationError(f"Barang dengan ID {product_id} tidak ditemukan.")

                stock_before = int(product["stock"])
                if stock_before < qty:
                    raise InsufficientStockError(
                        f"Stok '{product['sku']} - {product['name']}' tidak mencukupi "
                        f"(tersedia: {stock_before}, diminta: {qty})."
                    )

                stock_after = stock_before - qty
                subtotal = unit_price * qty

                cursor.execute(
                    """
                    INSERT INTO outbound_details (outbound_id, product_id, qty, unit_price, subtotal)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (outbound_id, product_id, qty, unit_price, subtotal),
                )
                cursor.execute(
                    "UPDATE products SET stock = %s WHERE id = %s",
                    (stock_after, product_id),
                )
                self._insert_stock_movement(
                    cursor,
                    product_id=product_id,
                    user_id=actor.id,
                    movement_type="OUT",
                    qty_change=-qty,
                    stock_before=stock_before,
                    stock_after=stock_after,
                    reference_type="OUTBOUND",
                    reference_id=outbound_id,
                    reference_no=clean_ref,
                    notes=f"Barang keluar ke {clean_dest} ({product['sku']})",
                )

            self.activity_log.record_with_cursor(
                cursor,
                user=actor,
                action="CREATE_OUTBOUND",
                module="Outbound",
                target_id=clean_ref,
                description=(
                    f"Transaksi keluar '{clean_ref}' tujuan '{clean_dest}' "
                    f"sebanyak {total_items} unit"
                ),
            )
            return outbound_id

    # ------------------------------------------------------------------
    # STOK OPNAME
    # ------------------------------------------------------------------
    def list_opnames(self, keyword: str = "") -> list[StockOpname]:
        params: list[Any] = []
        where_clause = ""
        if keyword.strip():
            like = f"%{keyword.strip()}%"
            where_clause = (
                "WHERE so.opname_no LIKE %s OR p.sku LIKE %s "
                "OR p.name LIKE %s OR so.reason LIKE %s"
            )
            params.extend([like, like, like, like])

        rows = self.db.fetch_all(
            f"""
            SELECT so.id, so.opname_no, so.opname_date, so.product_id, so.user_id,
                   so.system_stock, so.physical_stock, so.discrepancy, so.reason,
                   so.notes, so.created_at,
                   p.sku AS product_sku, p.name AS product_name,
                   u.username AS username
            FROM stock_opnames so
            JOIN products p ON p.id = so.product_id
            JOIN users u ON u.id = so.user_id
            {where_clause}
            ORDER BY so.opname_date DESC, so.id DESC
            """,
            params,
        )
        return [
            StockOpname(
                id=row["id"],
                opname_no=row["opname_no"],
                opname_date=row["opname_date"],
                product_id=row["product_id"],
                user_id=row["user_id"],
                system_stock=int(row["system_stock"]),
                physical_stock=int(row["physical_stock"]),
                discrepancy=int(row["discrepancy"]),
                reason=row["reason"],
                notes=row["notes"] or "",
                product_sku=row["product_sku"],
                product_name=row["product_name"],
                username=row["username"],
                created_at=row["created_at"],
            )
            for row in rows
        ]

    def create_stock_opname(
        self,
        *,
        opname_no: str,
        opname_date: date,
        product_id: int,
        physical_stock: int,
        reason: str,
        notes: str,
        actor: User,
    ) -> int:
        """Mencatat stok opname, menghitung selisih otomatis, dan menyesuaikan stok sistem."""
        clean_no = opname_no.strip().upper()
        if not clean_no:
            raise ValidationError("Nomor stok opname wajib diisi.")
        if physical_stock < 0:
            raise ValidationError("Stok fisik tidak boleh bernilai negatif.")
        if reason not in OPNAME_REASONS:
            raise ValidationError(f"Alasan selisih tidak valid: {reason}")
        if actor.id is None:
            raise ValidationError("Sesi pengguna tidak valid.")

        exists = self.db.fetch_one(
            "SELECT id FROM stock_opnames WHERE opname_no = %s", (clean_no,)
        )
        if exists:
            raise ValidationError(f"Nomor stok opname '{clean_no}' sudah digunakan.")

        with self.db.transaction() as cursor:
            cursor.execute(
                "SELECT id, sku, name, stock FROM products WHERE id = %s FOR UPDATE",
                (product_id,),
            )
            product = cursor.fetchone()
            if not product:
                raise ValidationError("Barang tidak ditemukan.")

            system_stock = int(product["stock"])
            discrepancy = physical_stock - system_stock

            cursor.execute(
                """
                INSERT INTO stock_opnames (
                    opname_no, opname_date, product_id, user_id,
                    system_stock, physical_stock, discrepancy, reason, notes
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    clean_no,
                    opname_date,
                    product_id,
                    actor.id,
                    system_stock,
                    physical_stock,
                    discrepancy,
                    reason,
                    notes.strip() or None,
                ),
            )
            opname_id = int(cursor.lastrowid)

            if discrepancy != 0:
                cursor.execute(
                    "UPDATE products SET stock = %s WHERE id = %s",
                    (physical_stock, product_id),
                )
                self._insert_stock_movement(
                    cursor,
                    product_id=product_id,
                    user_id=actor.id,
                    movement_type="OPNAME_ADJUST",
                    qty_change=discrepancy,
                    stock_before=system_stock,
                    stock_after=physical_stock,
                    reference_type="OPNAME",
                    reference_id=opname_id,
                    reference_no=clean_no,
                    notes=f"Penyesuaian opname ({reason}): {notes.strip() or '-'}",
                )

            self.activity_log.record_with_cursor(
                cursor,
                user=actor,
                action="CREATE_OPNAME",
                module="StockOpname",
                target_id=clean_no,
                description=(
                    f"Stok opname '{clean_no}' untuk {product['sku']} ({product['name']}): "
                    f"sistem={system_stock}, fisik={physical_stock}, selisih={discrepancy:+d} ({reason})"
                ),
            )
            return opname_id

    @staticmethod
    def _insert_stock_movement(
        cursor: Any,
        *,
        product_id: int,
        user_id: int,
        movement_type: str,
        qty_change: int,
        stock_before: int,
        stock_after: int,
        reference_type: str,
        reference_id: int,
        reference_no: str,
        notes: str,
    ) -> None:
        cursor.execute(
            """
            INSERT INTO stock_movements (
                product_id, user_id, movement_type, qty_change,
                stock_before, stock_after, reference_type, reference_id, reference_no, notes
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                product_id,
                user_id,
                movement_type,
                qty_change,
                stock_before,
                stock_after,
                reference_type,
                reference_id,
                reference_no,
                notes[:255],
            ),
        )
