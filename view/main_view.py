"""Main Window aplikasi Manajemen Stok Gudang menggunakan modul hasil compile pyuic5 (ui/main_window.py)."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from pathlib import Path

from PyQt5 import QtCore, QtWidgets

from config import EXPORTS_DIR
from controller.activity_log_controller import ActivityLogController
from controller.auth_controller import AuthController
from controller.inventory_controller import InventoryController, ValidationError
from controller.report_controller import ReportController
from controller.stock_transaction_controller import StockTransactionController
from controller.user_controller import UserController
from model.database import DatabaseError, DatabaseManager
from model.entities import User
from ui.main_window import Ui_MainWindow
from view.chart_widget import StockChartWidget
from view.dialogs import (
    CategoryDialog,
    InboundDialog,
    OpnameDialog,
    OutboundDialog,
    ProductDialog,
    SupplierDialog,
    UserDialog,
)
from view.styles import configure_table, make_item, set_button_icon


class MainWindow(QtWidgets.QMainWindow, Ui_MainWindow):
    """Dashboard utama berbasis ui/main_window.py dengan kontrol akses Admin, Staf Gudang, dan Manajer Gudang."""

    def __init__(
        self,
        *,
        db: DatabaseManager,
        auth_controller: AuthController,
        user: User,
    ) -> None:
        super().__init__()
        self.setupUi(self)
        self.db = db
        self.auth_controller = auth_controller
        self.user = user
        self._login_window: QtWidgets.QMainWindow | None = None

        self.user_ctrl = UserController(db)
        self.inv_ctrl = InventoryController(db)
        self.tx_ctrl = StockTransactionController(db)
        self.log_ctrl = ActivityLogController(db)
        self.report_ctrl = ReportController(db)

        self._current_report_headers: list[str] = []
        self._current_report_rows: list[list[str]] = []
        self._current_report_summary: list[tuple[str, str]] = []

        self._setup_icons()
        self._setup_tables()
        self._setup_dashboard_chart()
        self._setup_filters()
        self._connect_signals()
        self._apply_rbac()

    def _setup_icons(self) -> None:
        set_button_icon(self.btn_nav_products, "barang.png")
        set_button_icon(self.btn_nav_inbound, "beli.png")
        set_button_icon(self.btn_nav_outbound, "jual.png")
        set_button_icon(self.btn_logout, "logout.png")

        for btn in (
            self.btn_add_user,
            self.btn_add_product,
            self.btn_add_category,
            self.btn_add_supplier,
            self.btn_add_inbound,
            self.btn_add_outbound,
            self.btn_add_opname,
        ):
            set_button_icon(btn, "tambah.png")

        for btn in (
            self.btn_edit_user,
            self.btn_edit_product,
            self.btn_edit_category,
            self.btn_edit_supplier,
        ):
            set_button_icon(btn, "ubah.png")

        for btn in (
            self.btn_delete_user,
            self.btn_delete_product,
            self.btn_delete_category,
            self.btn_delete_supplier,
        ):
            set_button_icon(btn, "hapus.png")

    def _setup_tables(self) -> None:
        configure_table(self.table_low_stock, ["SKU", "Nama Barang", "Kategori", "Stok", "Min Stok", "Satuan", "Lokasi"])
        configure_table(self.table_users, ["ID", "Nama Lengkap", "Username", "Role", "Status", "Dibuat"])
        configure_table(
            self.table_products,
            ["ID", "SKU", "Nama Barang", "Kategori", "Supplier", "Satuan", "Harga Beli", "Harga Jual", "Stok", "Min", "Lokasi"],
        )
        configure_table(self.table_categories, ["ID", "Nama Kategori", "Deskripsi"])
        configure_table(self.table_suppliers, ["ID", "Kode", "Nama Supplier", "Telepon", "Email", "Alamat"])
        configure_table(self.table_inbound_headers, ["ID", "No. Referensi", "Tanggal", "Supplier", "Petugas", "Total Item", "Total Pembelian", "Catatan"])
        configure_table(self.table_inbound_details, ["SKU", "Nama Barang", "Qty", "Harga Beli", "Subtotal"])
        configure_table(self.table_outbound_headers, ["ID", "No. Referensi", "Tanggal", "Tujuan / Penerima", "Petugas", "Total Item", "Total Nilai", "Catatan"])
        configure_table(self.table_outbound_details, ["SKU", "Nama Barang", "Qty", "Harga Satuan", "Subtotal"])
        configure_table(
            self.table_opnames,
            ["No. Opname", "Tanggal", "SKU", "Nama Barang", "Petugas", "Sistem", "Fisik", "Selisih", "Alasan", "Catatan"],
        )
        configure_table(
            self.table_activity_logs,
            ["Waktu", "Username", "Role", "Modul", "Aksi", "Target", "Deskripsi"],
        )
        configure_table(
            self.table_stock_movements,
            ["Waktu", "SKU", "Barang", "Tipe", "Perubahan", "Sebelum", "Sesudah", "Referensi", "Petugas", "Catatan"],
        )

    def _setup_dashboard_chart(self) -> None:
        self.chart_widget = StockChartWidget(self.frame_chart_container)
        self.verticalLayout_chart_container.addWidget(self.chart_widget)

    def _setup_filters(self) -> None:
        self.combo_log_module.addItems(
            ["Semua", "Auth", "Users", "Products", "Categories", "Suppliers", "Inbound", "Outbound", "StockOpname", "Reports"]
        )
        self.combo_movement_type.addItems(["Semua", "IN", "OUT", "OPNAME_ADJUST"])
        self.combo_report_type.addItems(
            ["Laporan Stok Barang", "Laporan Pembelian (Inbound)", "Laporan Stok Opname"]
        )
        today = date.today()
        first_day = today - timedelta(days=30)
        self.dateEdit_report_from.setDate(QtCore.QDate(first_day.year, first_day.month, first_day.day))
        self.dateEdit_report_to.setDate(QtCore.QDate(today.year, today.month, today.day))

    def _connect_signals(self) -> None:
        self._nav_buttons = [
            (self.btn_nav_dashboard, self.page_dashboard, self._load_dashboard),
            (self.btn_nav_users, self.page_users, self._load_users),
            (self.btn_nav_products, self.page_products, self._load_products),
            (self.btn_nav_categories, self.page_categories, self._load_categories),
            (self.btn_nav_suppliers, self.page_suppliers, self._load_suppliers),
            (self.btn_nav_inbound, self.page_inbound, self._load_inbounds),
            (self.btn_nav_outbound, self.page_outbound, self._load_outbounds),
            (self.btn_nav_opname, self.page_opname, self._load_opnames),
            (self.btn_nav_logs, self.page_logs, self._load_logs_and_movements),
            (self.btn_nav_reports, self.page_reports, self._load_report_preview),
        ]

        for btn, page, loader in self._nav_buttons:
            btn.clicked.connect(lambda _checked=False, b=btn, p=page, fn=loader: self._switch_page(b, p, fn))

        self.btn_logout.clicked.connect(self._handle_logout)

        # Dashboard
        self.btn_refresh_dashboard.clicked.connect(self._load_dashboard)

        # Users
        self.lineEdit_search_user.textChanged.connect(lambda _: self._load_users())
        self.btn_refresh_user.clicked.connect(self._load_users)
        self.btn_add_user.clicked.connect(self._add_user)
        self.btn_edit_user.clicked.connect(self._edit_user)
        self.btn_delete_user.clicked.connect(self._delete_user)

        # Products
        self.lineEdit_search_product.textChanged.connect(lambda _: self._load_products())
        self.combo_filter_category.currentIndexChanged.connect(lambda _: self._load_products())
        self.check_low_stock_only.stateChanged.connect(lambda _: self._load_products())
        self.btn_refresh_product.clicked.connect(self._load_products)
        self.btn_add_product.clicked.connect(self._add_product)
        self.btn_edit_product.clicked.connect(self._edit_product)
        self.btn_delete_product.clicked.connect(self._delete_product)

        # Categories
        self.lineEdit_search_category.textChanged.connect(lambda _: self._load_categories())
        self.btn_refresh_category.clicked.connect(self._load_categories)
        self.btn_add_category.clicked.connect(self._add_category)
        self.btn_edit_category.clicked.connect(self._edit_category)
        self.btn_delete_category.clicked.connect(self._delete_category)

        # Suppliers
        self.lineEdit_search_supplier.textChanged.connect(lambda _: self._load_suppliers())
        self.btn_refresh_supplier.clicked.connect(self._load_suppliers)
        self.btn_add_supplier.clicked.connect(self._add_supplier)
        self.btn_edit_supplier.clicked.connect(self._edit_supplier)
        self.btn_delete_supplier.clicked.connect(self._delete_supplier)

        # Inbound
        self.lineEdit_search_inbound.textChanged.connect(lambda _: self._load_inbounds())
        self.btn_refresh_inbound.clicked.connect(self._load_inbounds)
        self.btn_add_inbound.clicked.connect(self._add_inbound)
        self.table_inbound_headers.itemSelectionChanged.connect(self._load_selected_inbound_details)

        # Outbound
        self.lineEdit_search_outbound.textChanged.connect(lambda _: self._load_outbounds())
        self.btn_refresh_outbound.clicked.connect(self._load_outbounds)
        self.btn_add_outbound.clicked.connect(self._add_outbound)
        self.table_outbound_headers.itemSelectionChanged.connect(self._load_selected_outbound_details)

        # Stock Opname
        self.lineEdit_search_opname.textChanged.connect(lambda _: self._load_opnames())
        self.btn_refresh_opname.clicked.connect(self._load_opnames)
        self.btn_add_opname.clicked.connect(self._add_opname)

        # Logs & Movements
        self.btn_filter_log.clicked.connect(self._load_activity_logs)
        self.btn_filter_movement.clicked.connect(self._load_stock_movements)

        # Reports
        self.combo_report_type.currentIndexChanged.connect(lambda _: self._load_report_preview())
        self.btn_preview_report.clicked.connect(self._load_report_preview)
        self.btn_export_csv.clicked.connect(self._export_csv)
        self.btn_export_pdf.clicked.connect(self._export_pdf)

    def _apply_rbac(self) -> None:
        self.label_user_name.setText(self.user.full_name)
        self.label_user_role.setText(f"Role: {self.user.role}")
        self.setWindowTitle(f"Manajemen Stok Gudang - {self.user.role} ({self.user.username})")

        role_permissions: dict[str, set[QtWidgets.QPushButton]] = {
            "Admin": {self.btn_nav_users},
            "Staf Gudang": {
                self.btn_nav_products,
                self.btn_nav_categories,
                self.btn_nav_suppliers,
                self.btn_nav_inbound,
                self.btn_nav_outbound,
                self.btn_nav_opname,
            },
            "Manajer Gudang": {
                self.btn_nav_dashboard,
                self.btn_nav_logs,
                self.btn_nav_reports,
            },
        }
        allowed = role_permissions.get(self.user.role, set())

        first_entry: tuple[QtWidgets.QPushButton, QtWidgets.QWidget, object] | None = None
        for btn, page, loader in self._nav_buttons:
            is_allowed = btn in allowed
            btn.setVisible(is_allowed)
            if is_allowed and first_entry is None:
                first_entry = (btn, page, loader)

        if first_entry is not None:
            self._switch_page(first_entry[0], first_entry[1], first_entry[2])

    def _switch_page(self, active_btn: QtWidgets.QPushButton, page: QtWidgets.QWidget, loader) -> None:
        for btn, _, _ in self._nav_buttons:
            btn.setProperty("active", btn is active_btn)
            btn.style().unpolish(btn)
            btn.style().polish(btn)
        self.stackedWidget_pages.setCurrentWidget(page)
        loader()

    def _handle_logout(self) -> None:
        reply = QtWidgets.QMessageBox.question(
            self,
            "Konfirmasi Logout",
            "Yakin ingin keluar dari sesi saat ini?",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
        )
        if reply == QtWidgets.QMessageBox.Yes:
            try:
                self.auth_controller.logout()
            except DatabaseError:
                pass
            from view.login_view import LoginWindow

            self._login_window = LoginWindow(self.db)
            self._login_window.show()
            self.close()

    # ------------------------------------------------------------------
    # DASHBOARD ANALYTICS (MANAJER GUDANG)
    # ------------------------------------------------------------------
    def _load_dashboard(self) -> None:
        try:
            summary = self.report_ctrl.get_dashboard_summary()
        except DatabaseError as exc:
            QtWidgets.QMessageBox.critical(self, "Error Database", str(exc))
            return

        self.label_kpi_sku.setText(f"{summary['total_sku']:,}")
        self.label_kpi_units.setText(f"{summary['total_units']:,}")
        self.label_kpi_asset.setText(f"Rp {summary['total_asset_value']:,.0f}")
        self.label_kpi_low_stock.setText(f"{summary['low_stock_count']:,}")
        self.label_tx_summary_30d.setText(
            f"Aktivitas 30 Hari Terakhir: {summary['inbound_30d']} Pembelian Masuk (Inbound) | "
            f"{summary['outbound_30d']} Barang Keluar (Outbound) | "
            f"{summary['opname_30d']} Stok Opname"
        )
        self.chart_widget.set_data(summary["movement_series"])

        self.table_low_stock.setRowCount(0)
        for item in summary["low_stock_items"]:
            row = self.table_low_stock.rowCount()
            self.table_low_stock.insertRow(row)
            self.table_low_stock.setItem(row, 0, make_item(item["sku"]))
            self.table_low_stock.setItem(row, 1, make_item(item["name"]))
            self.table_low_stock.setItem(row, 2, make_item(item["category_name"]))
            self.table_low_stock.setItem(
                row,
                3,
                make_item(str(item["stock"]), align=QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter, foreground="#b91c1c"),
            )
            self.table_low_stock.setItem(
                row, 4, make_item(str(item["min_stock"]), align=QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
            )
            self.table_low_stock.setItem(row, 5, make_item(item["unit"]))
            self.table_low_stock.setItem(row, 6, make_item(item["location"] or "-"))

    # ------------------------------------------------------------------
    # KELOLA USER (ADMIN)
    # ------------------------------------------------------------------
    def _load_users(self) -> None:
        try:
            users = self.user_ctrl.list_users(self.lineEdit_search_user.text())
        except DatabaseError as exc:
            QtWidgets.QMessageBox.critical(self, "Error Database", str(exc))
            return

        self.table_users.setRowCount(0)
        for u in users:
            row = self.table_users.rowCount()
            self.table_users.insertRow(row)
            status_text = "Aktif" if u.is_active else "Nonaktif"
            status_color = "#15803d" if u.is_active else "#b91c1c"
            self.table_users.setItem(row, 0, make_item(str(u.id), user_data=u.id))
            self.table_users.setItem(row, 1, make_item(u.full_name))
            self.table_users.setItem(row, 2, make_item(u.username))
            self.table_users.setItem(row, 3, make_item(u.role))
            self.table_users.setItem(row, 4, make_item(status_text, foreground=status_color))
            self.table_users.setItem(row, 5, make_item(str(u.created_at or "-")))

    def _selected_id(self, table: QtWidgets.QTableWidget) -> int | None:
        row = table.currentRow()
        if row < 0:
            return None
        item = table.item(row, 0)
        if not item:
            return None
        val = item.data(QtCore.Qt.UserRole)
        return int(val) if val is not None else int(item.text())

    def _add_user(self) -> None:
        dlg = UserDialog(self.user_ctrl, self.user, parent=self)
        if dlg.exec_() == QtWidgets.QDialog.Accepted:
            self._load_users()

    def _edit_user(self) -> None:
        user_id = self._selected_id(self.table_users)
        if user_id is None:
            QtWidgets.QMessageBox.information(self, "Info", "Pilih user yang ingin diubah terlebih dahulu.")
            return
        target = self.user_ctrl.get_user(user_id)
        if not target:
            return
        dlg = UserDialog(self.user_ctrl, self.user, user_data=target, parent=self)
        if dlg.exec_() == QtWidgets.QDialog.Accepted:
            self._load_users()

    def _delete_user(self) -> None:
        user_id = self._selected_id(self.table_users)
        if user_id is None:
            QtWidgets.QMessageBox.information(self, "Info", "Pilih user yang ingin dihapus terlebih dahulu.")
            return
        reply = QtWidgets.QMessageBox.question(
            self,
            "Konfirmasi Hapus",
            "Yakin ingin menghapus user terpilih?",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
        )
        if reply != QtWidgets.QMessageBox.Yes:
            return
        try:
            self.user_ctrl.delete_user(user_id=user_id, actor=self.user)
            self._load_users()
        except (ValidationError, DatabaseError) as exc:
            QtWidgets.QMessageBox.warning(self, "Gagal Menghapus", str(exc))

    # ------------------------------------------------------------------
    # MASTER BARANG, KATEGORI, SUPPLIER (STAF GUDANG)
    # ------------------------------------------------------------------
    def _refresh_category_filter_combo(self) -> None:
        current_data = self.combo_filter_category.currentData()
        self.combo_filter_category.blockSignals(True)
        self.combo_filter_category.clear()
        self.combo_filter_category.addItem("Semua Kategori", None)
        for cat in self.inv_ctrl.list_categories():
            self.combo_filter_category.addItem(cat.name, cat.id)
        idx = self.combo_filter_category.findData(current_data)
        self.combo_filter_category.setCurrentIndex(idx if idx >= 0 else 0)
        self.combo_filter_category.blockSignals(False)

    def _load_products(self) -> None:
        try:
            self._refresh_category_filter_combo()
            cat_id = self.combo_filter_category.currentData()
            products = self.inv_ctrl.list_products(
                keyword=self.lineEdit_search_product.text(),
                category_id=int(cat_id) if cat_id is not None else None,
                low_stock_only=self.check_low_stock_only.isChecked(),
            )
        except DatabaseError as exc:
            QtWidgets.QMessageBox.critical(self, "Error Database", str(exc))
            return

        self.table_products.setRowCount(0)
        for p in products:
            row = self.table_products.rowCount()
            self.table_products.insertRow(row)
            low = p.stock <= p.min_stock
            stock_color = "#b91c1c" if low else "#15803d"
            self.table_products.setItem(row, 0, make_item(str(p.id), user_data=p.id))
            self.table_products.setItem(row, 1, make_item(p.sku))
            self.table_products.setItem(row, 2, make_item(p.name))
            self.table_products.setItem(row, 3, make_item(p.category_name))
            self.table_products.setItem(row, 4, make_item(p.supplier_name))
            self.table_products.setItem(row, 5, make_item(p.unit))
            self.table_products.setItem(
                row, 6, make_item(f"Rp {p.purchase_price:,.0f}", align=QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
            )
            self.table_products.setItem(
                row, 7, make_item(f"Rp {p.selling_price:,.0f}", align=QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
            )
            self.table_products.setItem(
                row, 8, make_item(str(p.stock), align=QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter, foreground=stock_color)
            )
            self.table_products.setItem(
                row, 9, make_item(str(p.min_stock), align=QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
            )
            self.table_products.setItem(row, 10, make_item(p.location or "-"))

    def _add_product(self) -> None:
        dlg = ProductDialog(self.inv_ctrl, self.user, parent=self)
        if dlg.exec_() == QtWidgets.QDialog.Accepted:
            self._load_products()

    def _edit_product(self) -> None:
        prod_id = self._selected_id(self.table_products)
        if prod_id is None:
            QtWidgets.QMessageBox.information(self, "Info", "Pilih barang yang ingin diubah terlebih dahulu.")
            return
        prod = self.inv_ctrl.get_product(prod_id)
        if not prod:
            return
        dlg = ProductDialog(self.inv_ctrl, self.user, product=prod, parent=self)
        if dlg.exec_() == QtWidgets.QDialog.Accepted:
            self._load_products()

    def _delete_product(self) -> None:
        prod_id = self._selected_id(self.table_products)
        if prod_id is None:
            QtWidgets.QMessageBox.information(self, "Info", "Pilih barang yang ingin dihapus terlebih dahulu.")
            return
        reply = QtWidgets.QMessageBox.question(
            self, "Konfirmasi Hapus", "Yakin ingin menghapus barang terpilih?",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
        )
        if reply != QtWidgets.QMessageBox.Yes:
            return
        try:
            self.inv_ctrl.delete_product(product_id=prod_id, actor=self.user)
            self._load_products()
        except (ValidationError, DatabaseError) as exc:
            QtWidgets.QMessageBox.warning(self, "Gagal Menghapus", str(exc))

    def _load_categories(self) -> None:
        try:
            categories = self.inv_ctrl.list_categories(self.lineEdit_search_category.text())
        except DatabaseError as exc:
            QtWidgets.QMessageBox.critical(self, "Error Database", str(exc))
            return
        self.table_categories.setRowCount(0)
        for c in categories:
            row = self.table_categories.rowCount()
            self.table_categories.insertRow(row)
            self.table_categories.setItem(row, 0, make_item(str(c.id), user_data=c.id))
            self.table_categories.setItem(row, 1, make_item(c.name))
            self.table_categories.setItem(row, 2, make_item(c.description or "-"))

    def _add_category(self) -> None:
        dlg = CategoryDialog(self.inv_ctrl, self.user, parent=self)
        if dlg.exec_() == QtWidgets.QDialog.Accepted:
            self._load_categories()

    def _edit_category(self) -> None:
        cat_id = self._selected_id(self.table_categories)
        if cat_id is None:
            QtWidgets.QMessageBox.information(self, "Info", "Pilih kategori yang ingin diubah terlebih dahulu.")
            return
        matches = [c for c in self.inv_ctrl.list_categories() if c.id == cat_id]
        if not matches:
            return
        dlg = CategoryDialog(self.inv_ctrl, self.user, category=matches[0], parent=self)
        if dlg.exec_() == QtWidgets.QDialog.Accepted:
            self._load_categories()

    def _delete_category(self) -> None:
        cat_id = self._selected_id(self.table_categories)
        if cat_id is None:
            QtWidgets.QMessageBox.information(self, "Info", "Pilih kategori yang ingin dihapus terlebih dahulu.")
            return
        reply = QtWidgets.QMessageBox.question(
            self, "Konfirmasi Hapus", "Yakin ingin menghapus kategori terpilih?",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
        )
        if reply != QtWidgets.QMessageBox.Yes:
            return
        try:
            self.inv_ctrl.delete_category(category_id=cat_id, actor=self.user)
            self._load_categories()
        except (ValidationError, DatabaseError) as exc:
            QtWidgets.QMessageBox.warning(self, "Gagal Menghapus", str(exc))

    def _load_suppliers(self) -> None:
        try:
            suppliers = self.inv_ctrl.list_suppliers(self.lineEdit_search_supplier.text())
        except DatabaseError as exc:
            QtWidgets.QMessageBox.critical(self, "Error Database", str(exc))
            return
        self.table_suppliers.setRowCount(0)
        for s in suppliers:
            row = self.table_suppliers.rowCount()
            self.table_suppliers.insertRow(row)
            self.table_suppliers.setItem(row, 0, make_item(str(s.id), user_data=s.id))
            self.table_suppliers.setItem(row, 1, make_item(s.code))
            self.table_suppliers.setItem(row, 2, make_item(s.name))
            self.table_suppliers.setItem(row, 3, make_item(s.phone or "-"))
            self.table_suppliers.setItem(row, 4, make_item(s.email or "-"))
            self.table_suppliers.setItem(row, 5, make_item(s.address or "-"))

    def _add_supplier(self) -> None:
        dlg = SupplierDialog(self.inv_ctrl, self.user, parent=self)
        if dlg.exec_() == QtWidgets.QDialog.Accepted:
            self._load_suppliers()

    def _edit_supplier(self) -> None:
        sup_id = self._selected_id(self.table_suppliers)
        if sup_id is None:
            QtWidgets.QMessageBox.information(self, "Info", "Pilih supplier yang ingin diubah terlebih dahulu.")
            return
        matches = [s for s in self.inv_ctrl.list_suppliers() if s.id == sup_id]
        if not matches:
            return
        dlg = SupplierDialog(self.inv_ctrl, self.user, supplier=matches[0], parent=self)
        if dlg.exec_() == QtWidgets.QDialog.Accepted:
            self._load_suppliers()

    def _delete_supplier(self) -> None:
        sup_id = self._selected_id(self.table_suppliers)
        if sup_id is None:
            QtWidgets.QMessageBox.information(self, "Info", "Pilih supplier yang ingin dihapus terlebih dahulu.")
            return
        reply = QtWidgets.QMessageBox.question(
            self, "Konfirmasi Hapus", "Yakin ingin menghapus supplier terpilih?",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
        )
        if reply != QtWidgets.QMessageBox.Yes:
            return
        try:
            self.inv_ctrl.delete_supplier(supplier_id=sup_id, actor=self.user)
            self._load_suppliers()
        except (ValidationError, DatabaseError) as exc:
            QtWidgets.QMessageBox.warning(self, "Gagal Menghapus", str(exc))

    # ------------------------------------------------------------------
    # TRANSAKSI INBOUND, OUTBOUND, STOK OPNAME (STAF GUDANG)
    # ------------------------------------------------------------------
    def _load_inbounds(self) -> None:
        try:
            rows = self.tx_ctrl.list_inbounds(self.lineEdit_search_inbound.text())
        except DatabaseError as exc:
            QtWidgets.QMessageBox.critical(self, "Error Database", str(exc))
            return

        self.table_inbound_headers.setRowCount(0)
        self.table_inbound_details.setRowCount(0)
        for tx in rows:
            r = self.table_inbound_headers.rowCount()
            self.table_inbound_headers.insertRow(r)
            self.table_inbound_headers.setItem(r, 0, make_item(str(tx.id), user_data=tx.id))
            self.table_inbound_headers.setItem(r, 1, make_item(tx.reference_no))
            self.table_inbound_headers.setItem(r, 2, make_item(str(tx.transaction_date)))
            self.table_inbound_headers.setItem(r, 3, make_item(tx.supplier_name))
            self.table_inbound_headers.setItem(r, 4, make_item(tx.username))
            self.table_inbound_headers.setItem(r, 5, make_item(str(tx.total_items), align=QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter))
            self.table_inbound_headers.setItem(r, 6, make_item(f"Rp {tx.total_amount:,.0f}", align=QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter))
            self.table_inbound_headers.setItem(r, 7, make_item(tx.notes or "-"))
        if self.table_inbound_headers.rowCount() > 0:
            self.table_inbound_headers.selectRow(0)

    def _load_selected_inbound_details(self) -> None:
        inbound_id = self._selected_id(self.table_inbound_headers)
        self.table_inbound_details.setRowCount(0)
        if inbound_id is None:
            return
        for d in self.tx_ctrl.get_inbound_details(inbound_id):
            r = self.table_inbound_details.rowCount()
            self.table_inbound_details.insertRow(r)
            self.table_inbound_details.setItem(r, 0, make_item(d.product_sku))
            self.table_inbound_details.setItem(r, 1, make_item(d.product_name))
            self.table_inbound_details.setItem(r, 2, make_item(str(d.qty), align=QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter))
            self.table_inbound_details.setItem(r, 3, make_item(f"Rp {d.unit_cost:,.0f}", align=QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter))
            self.table_inbound_details.setItem(r, 4, make_item(f"Rp {d.subtotal:,.0f}", align=QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter))

    def _add_inbound(self) -> None:
        dlg = InboundDialog(self.tx_ctrl, self.inv_ctrl, self.user, parent=self)
        if dlg.exec_() == QtWidgets.QDialog.Accepted:
            self._load_inbounds()

    def _load_outbounds(self) -> None:
        try:
            rows = self.tx_ctrl.list_outbounds(self.lineEdit_search_outbound.text())
        except DatabaseError as exc:
            QtWidgets.QMessageBox.critical(self, "Error Database", str(exc))
            return

        self.table_outbound_headers.setRowCount(0)
        self.table_outbound_details.setRowCount(0)
        for tx in rows:
            r = self.table_outbound_headers.rowCount()
            self.table_outbound_headers.insertRow(r)
            self.table_outbound_headers.setItem(r, 0, make_item(str(tx.id), user_data=tx.id))
            self.table_outbound_headers.setItem(r, 1, make_item(tx.reference_no))
            self.table_outbound_headers.setItem(r, 2, make_item(str(tx.transaction_date)))
            self.table_outbound_headers.setItem(r, 3, make_item(tx.destination))
            self.table_outbound_headers.setItem(r, 4, make_item(tx.username))
            self.table_outbound_headers.setItem(r, 5, make_item(str(tx.total_items), align=QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter))
            self.table_outbound_headers.setItem(r, 6, make_item(f"Rp {tx.total_amount:,.0f}", align=QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter))
            self.table_outbound_headers.setItem(r, 7, make_item(tx.notes or "-"))
        if self.table_outbound_headers.rowCount() > 0:
            self.table_outbound_headers.selectRow(0)

    def _load_selected_outbound_details(self) -> None:
        outbound_id = self._selected_id(self.table_outbound_headers)
        self.table_outbound_details.setRowCount(0)
        if outbound_id is None:
            return
        for d in self.tx_ctrl.get_outbound_details(outbound_id):
            r = self.table_outbound_details.rowCount()
            self.table_outbound_details.insertRow(r)
            self.table_outbound_details.setItem(r, 0, make_item(d.product_sku))
            self.table_outbound_details.setItem(r, 1, make_item(d.product_name))
            self.table_outbound_details.setItem(r, 2, make_item(str(d.qty), align=QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter))
            self.table_outbound_details.setItem(r, 3, make_item(f"Rp {d.unit_price:,.0f}", align=QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter))
            self.table_outbound_details.setItem(r, 4, make_item(f"Rp {d.subtotal:,.0f}", align=QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter))

    def _add_outbound(self) -> None:
        dlg = OutboundDialog(self.tx_ctrl, self.inv_ctrl, self.user, parent=self)
        if dlg.exec_() == QtWidgets.QDialog.Accepted:
            self._load_outbounds()

    def _load_opnames(self) -> None:
        try:
            opnames = self.tx_ctrl.list_opnames(self.lineEdit_search_opname.text())
        except DatabaseError as exc:
            QtWidgets.QMessageBox.critical(self, "Error Database", str(exc))
            return

        self.table_opnames.setRowCount(0)
        for op in opnames:
            r = self.table_opnames.rowCount()
            self.table_opnames.insertRow(r)
            diff_color = "#b91c1c" if op.discrepancy < 0 else ("#15803d" if op.discrepancy > 0 else "#334155")
            self.table_opnames.setItem(r, 0, make_item(op.opname_no))
            self.table_opnames.setItem(r, 1, make_item(str(op.opname_date)))
            self.table_opnames.setItem(r, 2, make_item(op.product_sku))
            self.table_opnames.setItem(r, 3, make_item(op.product_name))
            self.table_opnames.setItem(r, 4, make_item(op.username))
            self.table_opnames.setItem(r, 5, make_item(str(op.system_stock), align=QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter))
            self.table_opnames.setItem(r, 6, make_item(str(op.physical_stock), align=QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter))
            self.table_opnames.setItem(
                r, 7, make_item(f"{op.discrepancy:+d}" if op.discrepancy != 0 else "0", align=QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter, foreground=diff_color)
            )
            self.table_opnames.setItem(r, 8, make_item(op.reason))
            self.table_opnames.setItem(r, 9, make_item(op.notes or "-"))

    def _add_opname(self) -> None:
        dlg = OpnameDialog(self.tx_ctrl, self.inv_ctrl, self.user, parent=self)
        if dlg.exec_() == QtWidgets.QDialog.Accepted:
            self._load_opnames()

    # ------------------------------------------------------------------
    # LOG AKTIVITAS & MUTASI STOK (MANAJER GUDANG)
    # ------------------------------------------------------------------
    def _load_logs_and_movements(self) -> None:
        self._load_activity_logs()
        self._load_stock_movements()

    def _load_activity_logs(self) -> None:
        try:
            logs = self.log_ctrl.list_activity_logs(
                module=self.combo_log_module.currentText(),
                keyword=self.lineEdit_search_log.text(),
            )
        except DatabaseError as exc:
            QtWidgets.QMessageBox.critical(self, "Error Database", str(exc))
            return

        self.table_activity_logs.setRowCount(0)
        for log in logs:
            r = self.table_activity_logs.rowCount()
            self.table_activity_logs.insertRow(r)
            self.table_activity_logs.setItem(r, 0, make_item(str(log.created_at or "-")))
            self.table_activity_logs.setItem(r, 1, make_item(log.username))
            self.table_activity_logs.setItem(r, 2, make_item(log.role))
            self.table_activity_logs.setItem(r, 3, make_item(log.module))
            self.table_activity_logs.setItem(r, 4, make_item(log.action))
            self.table_activity_logs.setItem(r, 5, make_item(log.target_id or "-"))
            self.table_activity_logs.setItem(r, 6, make_item(log.description))

    def _load_stock_movements(self) -> None:
        try:
            movements = self.log_ctrl.list_stock_movements(
                movement_type=self.combo_movement_type.currentText(),
                keyword=self.lineEdit_search_movement.text(),
            )
        except DatabaseError as exc:
            QtWidgets.QMessageBox.critical(self, "Error Database", str(exc))
            return

        self.table_stock_movements.setRowCount(0)
        for mv in movements:
            r = self.table_stock_movements.rowCount()
            self.table_stock_movements.insertRow(r)
            change_color = "#15803d" if mv.qty_change > 0 else "#b91c1c"
            self.table_stock_movements.setItem(r, 0, make_item(str(mv.created_at or "-")))
            self.table_stock_movements.setItem(r, 1, make_item(mv.product_sku))
            self.table_stock_movements.setItem(r, 2, make_item(mv.product_name))
            self.table_stock_movements.setItem(r, 3, make_item(mv.movement_type))
            self.table_stock_movements.setItem(
                r, 4, make_item(f"{mv.qty_change:+d}", align=QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter, foreground=change_color)
            )
            self.table_stock_movements.setItem(r, 5, make_item(str(mv.stock_before), align=QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter))
            self.table_stock_movements.setItem(r, 6, make_item(str(mv.stock_after), align=QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter))
            self.table_stock_movements.setItem(r, 7, make_item(mv.reference_no))
            self.table_stock_movements.setItem(r, 8, make_item(mv.username))
            self.table_stock_movements.setItem(r, 9, make_item(mv.notes or "-"))

    # ------------------------------------------------------------------
    # LAPORAN CSV & PDF (MANAJER GUDANG)
    # ------------------------------------------------------------------
    def _report_date_range(self) -> tuple[date, date]:
        qf = self.dateEdit_report_from.date()
        qt = self.dateEdit_report_to.date()
        return date(qf.year(), qf.month(), qf.day()), date(qt.year(), qt.month(), qt.day())

    def _load_report_preview(self) -> None:
        report_type = self.combo_report_type.currentText()
        date_from, date_to = self._report_date_range()
        is_stock_report = report_type == "Laporan Stok Barang"
        self.dateEdit_report_from.setEnabled(not is_stock_report)
        self.dateEdit_report_to.setEnabled(not is_stock_report)

        try:
            headers, rows, summary = self.report_ctrl.get_report_data(
                report_type,
                date_from=date_from,
                date_to=date_to,
            )
        except DatabaseError as exc:
            QtWidgets.QMessageBox.critical(self, "Error Database", str(exc))
            return

        self._current_report_headers = headers
        self._current_report_rows = rows
        self._current_report_summary = summary

        configure_table(self.table_report_preview, headers)
        self.table_report_preview.setRowCount(0)
        for row_data in rows:
            r = self.table_report_preview.rowCount()
            self.table_report_preview.insertRow(r)
            for col_idx, cell in enumerate(row_data):
                self.table_report_preview.setItem(r, col_idx, make_item(str(cell)))

        summary_text = " | ".join(f"{k}: {v}" for k, v in summary)
        self.label_report_summary.setText(f"Ringkasan Laporan: {summary_text}")

    def _export_csv(self) -> None:
        self._load_report_preview()
        report_type = self.combo_report_type.currentText()
        slug = report_type.lower().replace(" ", "_").replace("(", "").replace(")", "")
        default_file = EXPORTS_DIR / f"{slug}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        filepath, _ = QtWidgets.QFileDialog.getSaveFileName(
            self,
            "Simpan Laporan CSV",
            str(default_file),
            "CSV Files (*.csv)",
        )
        if not filepath:
            return
        saved = self.report_ctrl.export_csv(
            Path(filepath),
            report_type=report_type,
            headers=self._current_report_headers,
            rows=self._current_report_rows,
            actor=self.user,
        )
        QtWidgets.QMessageBox.information(self, "Ekspor Berhasil", f"Laporan CSV disimpan di:\n{saved}")

    def _export_pdf(self) -> None:
        self._load_report_preview()
        report_type = self.combo_report_type.currentText()
        date_from, date_to = self._report_date_range()
        subtitle = (
            "Posisi stok terkini seluruh barang gudang"
            if report_type == "Laporan Stok Barang"
            else f"Periode: {date_from.strftime('%d-%m-%Y')} s/d {date_to.strftime('%d-%m-%Y')}"
        )
        slug = report_type.lower().replace(" ", "_").replace("(", "").replace(")", "")
        default_file = EXPORTS_DIR / f"{slug}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        filepath, _ = QtWidgets.QFileDialog.getSaveFileName(
            self,
            "Simpan Laporan PDF",
            str(default_file),
            "PDF Files (*.pdf)",
        )
        if not filepath:
            return
        saved = self.report_ctrl.export_pdf(
            Path(filepath),
            report_type=report_type,
            subtitle=subtitle,
            headers=self._current_report_headers,
            rows=self._current_report_rows,
            summary_items=self._current_report_summary,
            actor=self.user,
        )
        QtWidgets.QMessageBox.information(self, "Ekspor Berhasil", f"Laporan PDF disimpan di:\n{saved}")

