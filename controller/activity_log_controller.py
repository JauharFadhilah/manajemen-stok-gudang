"""Controller untuk pencatatan dan pembacaan audit trail serta mutasi stok."""

from __future__ import annotations

from datetime import date
from typing import Any

from model.database import DatabaseManager
from model.entities import ActivityLog, StockMovement, User


class ActivityLogController:
    """Mengelola pembacaan dan penulisan `activity_logs` serta `stock_movements`."""

    def __init__(self, db: DatabaseManager) -> None:
        self.db = db

    @staticmethod
    def record_with_cursor(
        cursor: Any,
        *,
        user: User | None,
        action: str,
        module: str,
        target_id: str | int | None,
        description: str,
    ) -> None:
        """Mencatat log aktivitas menggunakan cursor transaksi yang sedang berjalan."""
        sql = """
            INSERT INTO activity_logs (user_id, username, role, action, module, target_id, description)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """
        cursor.execute(
            sql,
            (
                user.id if user else None,
                user.username if user else "system",
                user.role if user else "System",
                action,
                module,
                str(target_id) if target_id is not None else None,
                description,
            ),
        )

    def record(
        self,
        *,
        user: User | None,
        action: str,
        module: str,
        target_id: str | int | None,
        description: str,
    ) -> None:
        """Mencatat log aktivitas dalam transaksi terpisah."""
        with self.db.transaction() as cursor:
            self.record_with_cursor(
                cursor,
                user=user,
                action=action,
                module=module,
                target_id=target_id,
                description=description,
            )

    def list_activity_logs(
        self,
        *,
        module: str = "",
        keyword: str = "",
        date_from: date | None = None,
        date_to: date | None = None,
        limit: int = 300,
    ) -> list[ActivityLog]:
        """Mengambil daftar log aktivitas dengan filter opsional."""
        conditions: list[str] = []
        params: list[Any] = []

        if module and module != "Semua":
            conditions.append("module = %s")
            params.append(module)
        if keyword.strip():
            like = f"%{keyword.strip()}%"
            conditions.append("(username LIKE %s OR action LIKE %s OR description LIKE %s OR target_id LIKE %s)")
            params.extend([like, like, like, like])
        if date_from is not None:
            conditions.append("DATE(created_at) >= %s")
            params.append(date_from)
        if date_to is not None:
            conditions.append("DATE(created_at) <= %s")
            params.append(date_to)

        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        sql = f"""
            SELECT id, user_id, username, role, action, module, target_id, description, created_at
            FROM activity_logs
            {where_clause}
            ORDER BY created_at DESC, id DESC
            LIMIT %s
        """
        params.append(limit)
        rows = self.db.fetch_all(sql, params)
        return [
            ActivityLog(
                id=row["id"],
                user_id=row["user_id"],
                username=row["username"],
                role=row["role"],
                action=row["action"],
                module=row["module"],
                target_id=row["target_id"],
                description=row["description"],
                created_at=row["created_at"],
            )
            for row in rows
        ]

    def list_stock_movements(
        self,
        *,
        movement_type: str = "",
        keyword: str = "",
        date_from: date | None = None,
        date_to: date | None = None,
        limit: int = 300,
    ) -> list[StockMovement]:
        """Mengambil daftar riwayat mutasi stok barang."""
        conditions: list[str] = []
        params: list[Any] = []

        if movement_type and movement_type != "Semua":
            conditions.append("sm.movement_type = %s")
            params.append(movement_type)
        if keyword.strip():
            like = f"%{keyword.strip()}%"
            conditions.append("(p.sku LIKE %s OR p.name LIKE %s OR sm.reference_no LIKE %s OR sm.notes LIKE %s)")
            params.extend([like, like, like, like])
        if date_from is not None:
            conditions.append("DATE(sm.created_at) >= %s")
            params.append(date_from)
        if date_to is not None:
            conditions.append("DATE(sm.created_at) <= %s")
            params.append(date_to)

        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        sql = f"""
            SELECT sm.id, sm.product_id, sm.user_id, sm.movement_type,
                   sm.qty_change, sm.stock_before, sm.stock_after,
                   sm.reference_type, sm.reference_id, sm.reference_no,
                   sm.notes, sm.created_at,
                   p.sku AS product_sku, p.name AS product_name,
                   u.username AS username
            FROM stock_movements sm
            JOIN products p ON p.id = sm.product_id
            JOIN users u ON u.id = sm.user_id
            {where_clause}
            ORDER BY sm.created_at DESC, sm.id DESC
            LIMIT %s
        """
        params.append(limit)
        rows = self.db.fetch_all(sql, params)
        return [
            StockMovement(
                id=row["id"],
                product_id=row["product_id"],
                user_id=row["user_id"],
                movement_type=row["movement_type"],
                qty_change=row["qty_change"],
                stock_before=row["stock_before"],
                stock_after=row["stock_after"],
                reference_type=row["reference_type"],
                reference_id=row["reference_id"],
                reference_no=row["reference_no"],
                notes=row["notes"] or "",
                product_sku=row["product_sku"],
                product_name=row["product_name"],
                username=row["username"],
                created_at=row["created_at"],
            )
            for row in rows
        ]
