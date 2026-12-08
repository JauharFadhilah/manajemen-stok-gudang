"""Controller analytics dashboard manajer dan ekspor laporan CSV/PDF."""

from __future__ import annotations

import csv
import html
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any, Sequence

from PyQt5.QtGui import QTextDocument
from PyQt5.QtPrintSupport import QPrinter

from controller.activity_log_controller import ActivityLogController
from model.database import DatabaseManager
from model.entities import User


class ReportController:
    """Menyediakan metrik dashboard manajer serta ekspor laporan stok, inbound, dan opname."""

    def __init__(self, db: DatabaseManager) -> None:
        self.db = db
        self.activity_log = ActivityLogController(db)

    def get_dashboard_summary(self) -> dict[str, Any]:
        """Mengambil ringkasan aset/stok, peringatan stok minimum, dan tren mutasi 7 hari."""
        stats = self.db.fetch_one(
            """
            SELECT COUNT(*) AS total_sku,
                   COALESCE(SUM(stock), 0) AS total_units,
                   COALESCE(SUM(stock * purchase_price), 0) AS total_asset_value,
                   COALESCE(SUM(CASE WHEN stock <= min_stock THEN 1 ELSE 0 END), 0) AS low_stock_count
            FROM products
            """
        ) or {}

        tx_counts = self.db.fetch_one(
            """
            SELECT
                (SELECT COUNT(*) FROM inbound_transactions WHERE transaction_date >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)) AS inbound_30d,
                (SELECT COUNT(*) FROM outbound_transactions WHERE transaction_date >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)) AS outbound_30d,
                (SELECT COUNT(*) FROM stock_opnames WHERE opname_date >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)) AS opname_30d
            """
        ) or {}

        low_stock_items = self.db.fetch_all(
            """
            SELECT p.sku, p.name, c.name AS category_name, p.stock, p.min_stock, p.unit, p.location
            FROM products p
            JOIN categories c ON c.id = p.category_id
            WHERE p.stock <= p.min_stock
            ORDER BY (p.stock - p.min_stock) ASC, p.stock ASC
            """
        )

        # Agregasi mutasi 7 hari terakhir untuk grafik
        today = date.today()
        start_day = today - timedelta(days=6)
        raw_series = self.db.fetch_all(
            """
            SELECT DATE(created_at) AS mv_date,
                   COALESCE(SUM(CASE WHEN movement_type = 'IN' THEN qty_change ELSE 0 END), 0) AS total_in,
                   COALESCE(SUM(CASE WHEN movement_type = 'OUT' THEN ABS(qty_change) ELSE 0 END), 0) AS total_out,
                   COALESCE(SUM(CASE WHEN movement_type = 'OPNAME_ADJUST' THEN ABS(qty_change) ELSE 0 END), 0) AS total_opname
            FROM stock_movements
            WHERE DATE(created_at) >= %s
            GROUP BY DATE(created_at)
            ORDER BY DATE(created_at) ASC
            """,
            (start_day,),
        )
        by_date = {row["mv_date"]: row for row in raw_series}
        movement_series: list[dict[str, Any]] = []
        for offset in range(7):
            current = start_day + timedelta(days=offset)
            row = by_date.get(current, {})
            movement_series.append(
                {
                    "label": current.strftime("%d/%m"),
                    "in": int(row.get("total_in", 0)),
                    "out": int(row.get("total_out", 0)),
                    "opname": int(row.get("total_opname", 0)),
                }
            )

        return {
            "total_sku": int(stats.get("total_sku", 0)),
            "total_units": int(stats.get("total_units", 0)),
            "total_asset_value": Decimal(str(stats.get("total_asset_value", 0))),
            "low_stock_count": int(stats.get("low_stock_count", 0)),
            "inbound_30d": int(tx_counts.get("inbound_30d", 0)),
            "outbound_30d": int(tx_counts.get("outbound_30d", 0)),
            "opname_30d": int(tx_counts.get("opname_30d", 0)),
            "low_stock_items": low_stock_items,
            "movement_series": movement_series,
        }

    def get_report_data(
        self,
        report_type: str,
        *,
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> tuple[list[str], list[list[str]], list[tuple[str, str]]]:
        """Mengembalikan (headers, rows, summary_items) sesuai jenis laporan."""
        if report_type == "Laporan Stok Barang":
            rows = self.db.fetch_all(
                """
                SELECT p.sku, p.name, c.name AS category_name, COALESCE(s.name, '-') AS supplier_name,
                       p.unit, p.stock, p.min_stock, p.purchase_price,
                       (p.stock * p.purchase_price) AS asset_value,
                       CASE WHEN p.stock <= p.min_stock THEN 'Stok Menipis' ELSE 'Aman' END AS status_stok
                FROM products p
                JOIN categories c ON c.id = p.category_id
                LEFT JOIN suppliers s ON s.id = p.supplier_id
                ORDER BY p.sku ASC
                """
            )
            headers = [
                "SKU", "Nama Barang", "Kategori", "Supplier", "Satuan",
                "Stok", "Min Stok", "Harga Beli", "Nilai Aset", "Status",
            ]
            table_rows = [
                [
                    r["sku"],
                    r["name"],
                    r["category_name"],
                    r["supplier_name"],
                    r["unit"],
                    str(r["stock"]),
                    str(r["min_stock"]),
                    f"Rp {Decimal(str(r['purchase_price'])):,.0f}",
                    f"Rp {Decimal(str(r['asset_value'])):,.0f}",
                    r["status_stok"],
                ]
                for r in rows
            ]
            total_units = sum(int(r["stock"]) for r in rows)
            total_asset = sum(Decimal(str(r["asset_value"])) for r in rows)
            low_count = sum(1 for r in rows if r["status_stok"] == "Stok Menipis")
            summary = [
                ("Total SKU", str(len(rows))),
                ("Total Unit", f"{total_units:,}"),
                ("Total Nilai Aset", f"Rp {total_asset:,.0f}"),
                ("Perlu Restock", str(low_count)),
            ]
            return headers, table_rows, summary

        if report_type == "Laporan Pembelian (Inbound)":
            conditions: list[str] = []
            params: list[Any] = []
            if date_from is not None:
                conditions.append("it.transaction_date >= %s")
                params.append(date_from)
            if date_to is not None:
                conditions.append("it.transaction_date <= %s")
                params.append(date_to)
            where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
            rows = self.db.fetch_all(
                f"""
                SELECT it.reference_no, it.transaction_date, s.name AS supplier_name,
                       u.username, p.sku, p.name AS product_name,
                       idet.qty, idet.unit_cost, idet.subtotal
                FROM inbound_transactions it
                JOIN inbound_details idet ON idet.inbound_id = it.id
                JOIN products p ON p.id = idet.product_id
                JOIN suppliers s ON s.id = it.supplier_id
                JOIN users u ON u.id = it.user_id
                {where_clause}
                ORDER BY it.transaction_date DESC, it.id DESC, idet.id ASC
                """,
                params,
            )
            headers = [
                "No. Referensi", "Tanggal", "Supplier", "Petugas",
                "SKU", "Nama Barang", "Qty", "Harga Satuan", "Subtotal",
            ]
            table_rows = [
                [
                    r["reference_no"],
                    str(r["transaction_date"]),
                    r["supplier_name"],
                    r["username"],
                    r["sku"],
                    r["product_name"],
                    str(r["qty"]),
                    f"Rp {Decimal(str(r['unit_cost'])):,.0f}",
                    f"Rp {Decimal(str(r['subtotal'])):,.0f}",
                ]
                for r in rows
            ]
            total_qty = sum(int(r["qty"]) for r in rows)
            total_amt = sum(Decimal(str(r["subtotal"])) for r in rows)
            summary = [
                ("Total Baris Item", str(len(rows))),
                ("Total Qty Masuk", f"{total_qty:,}"),
                ("Total Nilai Pembelian", f"Rp {total_amt:,.0f}"),
            ]
            return headers, table_rows, summary

        # Default: Laporan Stok Opname
        conditions = []
        params = []
        if date_from is not None:
            conditions.append("so.opname_date >= %s")
            params.append(date_from)
        if date_to is not None:
            conditions.append("so.opname_date <= %s")
            params.append(date_to)
        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        rows = self.db.fetch_all(
            f"""
            SELECT so.opname_no, so.opname_date, p.sku, p.name AS product_name,
                   u.username, so.system_stock, so.physical_stock, so.discrepancy,
                   so.reason, COALESCE(so.notes, '-') AS notes
            FROM stock_opnames so
            JOIN products p ON p.id = so.product_id
            JOIN users u ON u.id = so.user_id
            {where_clause}
            ORDER BY so.opname_date DESC, so.id DESC
            """,
            params,
        )
        headers = [
            "No. Opname", "Tanggal", "SKU", "Nama Barang", "Petugas",
            "Stok Sistem", "Stok Fisik", "Selisih", "Alasan", "Catatan",
        ]
        table_rows = [
            [
                r["opname_no"],
                str(r["opname_date"]),
                r["sku"],
                r["product_name"],
                r["username"],
                str(r["system_stock"]),
                str(r["physical_stock"]),
                f"{int(r['discrepancy']):+d}",
                r["reason"],
                r["notes"],
            ]
            for r in rows
        ]
        selisih_net = sum(int(r["discrepancy"]) for r in rows)
        summary = [
            ("Total Sesi Opname", str(len(rows))),
            ("Total Selisih Bersih", f"{selisih_net:+d}"),
        ]
        return headers, table_rows, summary

    def export_csv(
        self,
        filepath: Path,
        *,
        report_type: str,
        headers: Sequence[str],
        rows: Sequence[Sequence[str]],
        actor: User,
    ) -> Path:
        """Mengekspor tabel laporan ke file CSV (UTF-8 BOM) dan mencatat audit log."""
        filepath.parent.mkdir(parents=True, exist_ok=True)
        with filepath.open("w", newline="", encoding="utf-8-sig") as handle:
            writer = csv.writer(handle)
            writer.writerow(headers)
            writer.writerows(rows)

        self.activity_log.record(
            user=actor,
            action="EXPORT_CSV",
            module="Reports",
            target_id=filepath.name,
            description=f"Mengekspor {report_type} ke CSV: {filepath.name} ({len(rows)} baris)",
        )
        return filepath

    def export_pdf(
        self,
        filepath: Path,
        *,
        report_type: str,
        subtitle: str,
        headers: Sequence[str],
        rows: Sequence[Sequence[str]],
        summary_items: Sequence[tuple[str, str]],
        actor: User,
    ) -> Path:
        """Mengekspor laporan terformat ke file PDF menggunakan QTextDocument + QPrinter."""
        filepath.parent.mkdir(parents=True, exist_ok=True)
        doc_html = self._build_report_html(report_type, subtitle, headers, rows, summary_items, actor)

        printer = QPrinter(QPrinter.HighResolution)
        printer.setOutputFormat(QPrinter.PdfFormat)
        printer.setOutputFileName(str(filepath))
        printer.setPageSize(QPrinter.A4)
        printer.setOrientation(QPrinter.Landscape if len(headers) > 7 else QPrinter.Portrait)

        document = QTextDocument()
        document.setHtml(doc_html)
        document.print_(printer)

        self.activity_log.record(
            user=actor,
            action="EXPORT_PDF",
            module="Reports",
            target_id=filepath.name,
            description=f"Mengekspor {report_type} ke PDF: {filepath.name} ({len(rows)} baris)",
        )
        return filepath

    @staticmethod
    def _build_report_html(
        title: str,
        subtitle: str,
        headers: Sequence[str],
        rows: Sequence[Sequence[str]],
        summary_items: Sequence[tuple[str, str]],
        actor: User,
    ) -> str:
        generated_at = datetime.now().strftime("%d-%m-%Y %H:%M:%S")
        summary_html = "".join(
            f"<span class='chip'><b>{html.escape(k)}:</b> {html.escape(v)}</span> "
            for k, v in summary_items
        )
        th_html = "".join(f"<th>{html.escape(h)}</th>" for h in headers)
        tr_html = "".join(
            "<tr>" + "".join(f"<td>{html.escape(str(cell))}</td>" for cell in row) + "</tr>"
            for row in rows
        )
        if not tr_html:
            tr_html = f"<tr><td colspan='{len(headers)}' align='center'>Tidak ada data untuk periode ini.</td></tr>"

        return f"""
        <html>
        <head>
        <style>
            body {{ font-family: 'Segoe UI', Arial, sans-serif; font-size: 9pt; color: #1e293b; }}
            h1 {{ font-size: 15pt; margin: 0 0 4px 0; color: #0f172a; }}
            .meta {{ font-size: 8.5pt; color: #475569; margin-bottom: 10px; }}
            .summary {{ margin-bottom: 12px; }}
            .chip {{ background-color: #f1f5f9; border: 1px solid #cbd5e1; padding: 3px 8px; margin-right: 6px; }}
            table {{ width: 100%; border-collapse: collapse; margin-top: 6px; }}
            th {{ background-color: #1e3a5f; color: #ffffff; text-align: left; padding: 6px; border: 1px solid #cbd5e1; font-size: 8.5pt; }}
            td {{ padding: 5px 6px; border: 1px solid #cbd5e1; font-size: 8.5pt; }}
            tr:nth-child(even) td {{ background-color: #f8fafc; }}
        </style>
        </head>
        <body>
            <h1>{html.escape(title)}</h1>
            <div class="meta">
                {html.escape(subtitle)} | Dicetak oleh: {html.escape(actor.full_name)} ({html.escape(actor.role)}) | {generated_at}
            </div>
            <div class="summary">{summary_html}</div>
            <table>
                <thead><tr>{th_html}</tr></thead>
                <tbody>{tr_html}</tbody>
            </table>
        </body>
        </html>
        """
