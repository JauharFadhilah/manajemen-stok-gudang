"""Dialog CRUD dan transaksi menggunakan modul hasil compile pyuic5 (ui/*.py)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any

from PyQt5 import QtCore, QtWidgets

from controller.inventory_controller import InventoryController, ValidationError
from controller.stock_transaction_controller import (
    InsufficientStockError,
    StockTransactionController,
)
from controller.user_controller import UserController
from model.database import DatabaseError
from model.entities import OPNAME_REASONS, ROLES, Category, Product, Supplier, User
from ui.dialog_category import Ui_DialogCategory
from ui.dialog_inbound import Ui_DialogInbound
from ui.dialog_opname import Ui_DialogOpname
from ui.dialog_outbound import Ui_DialogOutbound
from ui.dialog_product import Ui_DialogProduct
from ui.dialog_supplier import Ui_DialogSupplier
from ui.dialog_user import Ui_DialogUser
from view.styles import configure_table, make_item, set_button_icon


class UserDialog(QtWidgets.QDialog, Ui_DialogUser):
    """Dialog tambah/ubah data user (Admin)."""

    def __init__(
        self,
        controller: UserController,
        actor: User,
        user_data: User | None = None,
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setupUi(self)
        self.controller = controller
        self.actor = actor
        self.user_data = user_data

        set_button_icon(self.btn_save, "simpan.png")
        set_button_icon(self.btn_cancel, "kembali.png")
        self.combo_role.addItems(list(ROLES))

        if user_data is not None:
            self.setWindowTitle("Ubah Data User")
            self.label_dialog_title.setText(f"Ubah User: {user_data.username}")
            self.lineEdit_full_name.setText(user_data.full_name)
            self.lineEdit_username.setText(user_data.username)
            self.combo_role.setCurrentText(user_data.role)
            self.checkBox_active.setChecked(user_data.is_active)
            self.lineEdit_password.setPlaceholderText("Kosongkan jika password tidak diubah")
        else:
            self.setWindowTitle("Tambah User Baru")
            self.label_dialog_title.setText("Tambah User Baru")
            self.lineEdit_password.setPlaceholderText("Minimal 4 karakter")

        self.btn_save.clicked.connect(self._save)
        self.btn_cancel.clicked.connect(self.reject)

    def _save(self) -> None:
        try:
            full_name = self.lineEdit_full_name.text()
            username = self.lineEdit_username.text()
            password = self.lineEdit_password.text()
            role = self.combo_role.currentText()
            is_active = self.checkBox_active.isChecked()

            if self.user_data is None:
                self.controller.create_user(
                    full_name=full_name,
                    username=username,
                    password=password,
                    role=role,
                    is_active=is_active,
                    actor=self.actor,
                )
            else:
                assert self.user_data.id is not None
                self.controller.update_user(
                    user_id=self.user_data.id,
                    full_name=full_name,
                    username=username,
                    role=role,
                    is_active=is_active,
                    new_password=password,
                    actor=self.actor,
                )
            self.accept()
        except (ValidationError, DatabaseError) as exc:
            QtWidgets.QMessageBox.warning(self, "Validasi", str(exc))


class CategoryDialog(QtWidgets.QDialog, Ui_DialogCategory):
    """Dialog tambah/ubah kategori barang."""

    def __init__(
        self,
        controller: InventoryController,
        actor: User,
        category: Category | None = None,
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setupUi(self)
        self.controller = controller
        self.actor = actor
        self.category = category

        set_button_icon(self.btn_save, "simpan.png")
        set_button_icon(self.btn_cancel, "kembali.png")

        if category is not None:
            self.setWindowTitle("Ubah Kategori")
            self.label_dialog_title.setText("Ubah Kategori Barang")
            self.lineEdit_name.setText(category.name)
            self.textEdit_description.setPlainText(category.description)
        else:
            self.setWindowTitle("Tambah Kategori")
            self.label_dialog_title.setText("Tambah Kategori Barang")

        self.btn_save.clicked.connect(self._save)
        self.btn_cancel.clicked.connect(self.reject)

    def _save(self) -> None:
        try:
            name = self.lineEdit_name.text()
            desc = self.textEdit_description.toPlainText()
            if self.category is None:
                self.controller.create_category(name=name, description=desc, actor=self.actor)
            else:
                assert self.category.id is not None
                self.controller.update_category(
                    category_id=self.category.id,
                    name=name,
                    description=desc,
                    actor=self.actor,
                )
            self.accept()
        except (ValidationError, DatabaseError) as exc:
            QtWidgets.QMessageBox.warning(self, "Validasi", str(exc))


class SupplierDialog(QtWidgets.QDialog, Ui_DialogSupplier):
    """Dialog tambah/ubah supplier."""

    def __init__(
        self,
        controller: InventoryController,
        actor: User,
        supplier: Supplier | None = None,
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setupUi(self)
        self.controller = controller
        self.actor = actor
        self.supplier = supplier

        set_button_icon(self.btn_save, "simpan.png")
        set_button_icon(self.btn_cancel, "kembali.png")

        if supplier is not None:
            self.setWindowTitle("Ubah Supplier")
            self.label_dialog_title.setText(f"Ubah Supplier: {supplier.code}")
            self.lineEdit_code.setText(supplier.code)
            self.lineEdit_name.setText(supplier.name)
            self.lineEdit_phone.setText(supplier.phone)
            self.lineEdit_email.setText(supplier.email)
            self.textEdit_address.setPlainText(supplier.address)
        else:
            self.setWindowTitle("Tambah Supplier")
            self.label_dialog_title.setText("Tambah Supplier Baru")

        self.btn_save.clicked.connect(self._save)
        self.btn_cancel.clicked.connect(self.reject)

    def _save(self) -> None:
        try:
            if self.supplier is None:
                self.controller.create_supplier(
                    code=self.lineEdit_code.text(),
                    name=self.lineEdit_name.text(),
                    phone=self.lineEdit_phone.text(),
                    email=self.lineEdit_email.text(),
                    address=self.textEdit_address.toPlainText(),
                    actor=self.actor,
                )
            else:
                assert self.supplier.id is not None
                self.controller.update_supplier(
                    supplier_id=self.supplier.id,
                    code=self.lineEdit_code.text(),
                    name=self.lineEdit_name.text(),
                    phone=self.lineEdit_phone.text(),
                    email=self.lineEdit_email.text(),
                    address=self.textEdit_address.toPlainText(),
                    actor=self.actor,
                )
            self.accept()
        except (ValidationError, DatabaseError) as exc:
            QtWidgets.QMessageBox.warning(self, "Validasi", str(exc))


class ProductDialog(QtWidgets.QDialog, Ui_DialogProduct):
    """Dialog tambah/ubah master barang."""

    def __init__(
        self,
        controller: InventoryController,
        actor: User,
        product: Product | None = None,
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setupUi(self)
        self.controller = controller
        self.actor = actor
        self.product = product

        set_button_icon(self.btn_save, "simpan.png")
        set_button_icon(self.btn_cancel, "kembali.png")

        for cat in self.controller.list_categories():
            self.combo_category.addItem(cat.name, cat.id)

        self.combo_supplier.addItem("- Tidak Ada -", None)
        for sup in self.controller.list_suppliers():
            self.combo_supplier.addItem(f"{sup.code} - {sup.name}", sup.id)

        if product is not None:
            self.setWindowTitle("Ubah Master Barang")
            self.label_dialog_title.setText(f"Ubah Barang: {product.sku}")
            self.lineEdit_sku.setText(product.sku)
            self.lineEdit_name.setText(product.name)
            cat_idx = self.combo_category.findData(product.category_id)
            if cat_idx >= 0:
                self.combo_category.setCurrentIndex(cat_idx)
            sup_idx = self.combo_supplier.findData(product.supplier_id)
            if sup_idx >= 0:
                self.combo_supplier.setCurrentIndex(sup_idx)
            self.lineEdit_unit.setText(product.unit)
            self.doubleSpin_purchase_price.setValue(float(product.purchase_price))
            self.doubleSpin_selling_price.setValue(float(product.selling_price))
            self.spin_stock.setValue(product.stock)
            self.spin_stock.setEnabled(False)
            self.spin_stock.setToolTip("Stok hanya dapat berubah melalui Inbound, Outbound, atau Stok Opname.")
            self.spin_min_stock.setValue(product.min_stock)
            self.lineEdit_location.setText(product.location)
        else:
            self.setWindowTitle("Tambah Master Barang")
            self.label_dialog_title.setText("Tambah Master Barang Baru")

        self.btn_save.clicked.connect(self._save)
        self.btn_cancel.clicked.connect(self.reject)

    def _save(self) -> None:
        if self.combo_category.count() == 0:
            QtWidgets.QMessageBox.warning(self, "Validasi", "Buat minimal 1 kategori barang terlebih dahulu.")
            return
        try:
            category_id = int(self.combo_category.currentData())
            supplier_data = self.combo_supplier.currentData()
            supplier_id = int(supplier_data) if supplier_data is not None else None

            if self.product is None:
                self.controller.create_product(
                    sku=self.lineEdit_sku.text(),
                    name=self.lineEdit_name.text(),
                    category_id=category_id,
                    supplier_id=supplier_id,
                    unit=self.lineEdit_unit.text(),
                    purchase_price=Decimal(str(int(self.doubleSpin_purchase_price.value()))),
                    selling_price=Decimal(str(int(self.doubleSpin_selling_price.value()))),
                    stock=int(self.spin_stock.value()),
                    min_stock=int(self.spin_min_stock.value()),
                    location=self.lineEdit_location.text(),
                    actor=self.actor,
                )
            else:
                assert self.product.id is not None
                self.controller.update_product(
                    product_id=self.product.id,
                    sku=self.lineEdit_sku.text(),
                    name=self.lineEdit_name.text(),
                    category_id=category_id,
                    supplier_id=supplier_id,
                    unit=self.lineEdit_unit.text(),
                    purchase_price=Decimal(str(int(self.doubleSpin_purchase_price.value()))),
                    selling_price=Decimal(str(int(self.doubleSpin_selling_price.value()))),
                    min_stock=int(self.spin_min_stock.value()),
                    location=self.lineEdit_location.text(),
                    actor=self.actor,
                )
            self.accept()
        except (ValidationError, DatabaseError) as exc:
            QtWidgets.QMessageBox.warning(self, "Validasi", str(exc))


class InboundDialog(QtWidgets.QDialog, Ui_DialogInbound):
    """Dialog transaksi pembelian / barang masuk multi-item."""

    def __init__(
        self,
        tx_controller: StockTransactionController,
        inv_controller: InventoryController,
        actor: User,
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setupUi(self)
        self.tx_controller = tx_controller
        self.inv_controller = inv_controller
        self.actor = actor
        self._items: list[dict[str, Any]] = []
        self._products_by_id: dict[int, Product] = {}

        set_button_icon(self.btn_add_item, "tambah.png")
        set_button_icon(self.btn_remove_item, "hapus.png")
        set_button_icon(self.btn_save, "simpan.png")
        set_button_icon(self.btn_cancel, "kembali.png")

        configure_table(
            self.table_items,
            ["SKU", "Nama Barang", "Qty", "Harga Satuan", "Subtotal"],
            stretch_last=False,
        )
        self.table_items.horizontalHeader().setSectionResizeMode(1, QtWidgets.QHeaderView.Stretch)

        today = date.today()
        self.dateEdit_tx.setDate(QtCore.QDate(today.year, today.month, today.day))
        self.lineEdit_reference_no.setText(
            self.tx_controller.generate_reference_no("IN", "inbound_transactions", "reference_no", today)
        )

        for sup in self.inv_controller.list_suppliers():
            self.combo_supplier.addItem(f"{sup.code} - {sup.name}", sup.id)

        for prod in self.inv_controller.list_products():
            assert prod.id is not None
            self._products_by_id[prod.id] = prod
            self.combo_product.addItem(f"{prod.sku} - {prod.name} (Stok: {prod.stock})", prod.id)

        self.combo_product.currentIndexChanged.connect(self._on_product_changed)
        self.btn_add_item.clicked.connect(self._add_item)
        self.btn_remove_item.clicked.connect(self._remove_item)
        self.btn_save.clicked.connect(self._save)
        self.btn_cancel.clicked.connect(self.reject)
        self._on_product_changed()

    def _on_product_changed(self) -> None:
        prod_id = self.combo_product.currentData()
        if prod_id is not None and int(prod_id) in self._products_by_id:
            prod = self._products_by_id[int(prod_id)]
            self.doubleSpin_unit_cost.setValue(float(prod.purchase_price))

    def _add_item(self) -> None:
        prod_id = self.combo_product.currentData()
        if prod_id is None:
            return
        prod = self._products_by_id[int(prod_id)]
        qty = int(self.spin_qty.value())
        unit_cost = Decimal(str(int(self.doubleSpin_unit_cost.value())))

        for existing in self._items:
            if existing["product_id"] == prod.id:
                existing["qty"] += qty
                existing["unit_cost"] = unit_cost
                self._refresh_table()
                return

        self._items.append(
            {
                "product_id": prod.id,
                "sku": prod.sku,
                "name": prod.name,
                "qty": qty,
                "unit_cost": unit_cost,
            }
        )
        self._refresh_table()

    def _remove_item(self) -> None:
        row = self.table_items.currentRow()
        if row >= 0:
            self._items.pop(row)
            self._refresh_table()

    def _refresh_table(self) -> None:
        self.table_items.setRowCount(0)
        total_qty = 0
        total_amount = Decimal("0")
        for item in self._items:
            row = self.table_items.rowCount()
            self.table_items.insertRow(row)
            subtotal = item["unit_cost"] * item["qty"]
            total_qty += item["qty"]
            total_amount += subtotal
            self.table_items.setItem(row, 0, make_item(item["sku"]))
            self.table_items.setItem(row, 1, make_item(item["name"]))
            self.table_items.setItem(row, 2, make_item(str(item["qty"]), align=QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter))
            self.table_items.setItem(row, 3, make_item(f"Rp {item['unit_cost']:,.0f}", align=QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter))
            self.table_items.setItem(row, 4, make_item(f"Rp {subtotal:,.0f}", align=QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter))
        self.label_total_summary.setText(f"Total Item: {total_qty} | Total Pembelian: Rp {total_amount:,.0f}")

    def _save(self) -> None:
        if self.combo_supplier.count() == 0:
            QtWidgets.QMessageBox.warning(self, "Validasi", "Tambahkan data supplier terlebih dahulu.")
            return
        try:
            qdate = self.dateEdit_tx.date()
            tx_date = date(qdate.year(), qdate.month(), qdate.day())
            self.tx_controller.create_inbound(
                reference_no=self.lineEdit_reference_no.text(),
                transaction_date=tx_date,
                supplier_id=int(self.combo_supplier.currentData()),
                notes=self.lineEdit_notes.text(),
                items=self._items,
                actor=self.actor,
            )
            self.accept()
        except (ValidationError, DatabaseError) as exc:
            QtWidgets.QMessageBox.warning(self, "Gagal Menyimpan", str(exc))


class OutboundDialog(QtWidgets.QDialog, Ui_DialogOutbound):
    """Dialog transaksi barang keluar multi-item dengan validasi stok."""

    def __init__(
        self,
        tx_controller: StockTransactionController,
        inv_controller: InventoryController,
        actor: User,
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setupUi(self)
        self.tx_controller = tx_controller
        self.inv_controller = inv_controller
        self.actor = actor
        self._items: list[dict[str, Any]] = []
        self._products_by_id: dict[int, Product] = {}

        set_button_icon(self.btn_add_item, "tambah.png")
        set_button_icon(self.btn_remove_item, "hapus.png")
        set_button_icon(self.btn_save, "simpan.png")
        set_button_icon(self.btn_cancel, "kembali.png")

        configure_table(
            self.table_items,
            ["SKU", "Nama Barang", "Qty", "Harga Satuan", "Subtotal"],
            stretch_last=False,
        )
        self.table_items.horizontalHeader().setSectionResizeMode(1, QtWidgets.QHeaderView.Stretch)

        today = date.today()
        self.dateEdit_tx.setDate(QtCore.QDate(today.year, today.month, today.day))
        self.lineEdit_reference_no.setText(
            self.tx_controller.generate_reference_no("OUT", "outbound_transactions", "reference_no", today)
        )

        for prod in self.inv_controller.list_products():
            assert prod.id is not None
            self._products_by_id[prod.id] = prod
            self.combo_product.addItem(f"{prod.sku} - {prod.name}", prod.id)

        self.combo_product.currentIndexChanged.connect(self._on_product_changed)
        self.btn_add_item.clicked.connect(self._add_item)
        self.btn_remove_item.clicked.connect(self._remove_item)
        self.btn_save.clicked.connect(self._save)
        self.btn_cancel.clicked.connect(self.reject)
        self._on_product_changed()

    def _on_product_changed(self) -> None:
        prod_id = self.combo_product.currentData()
        if prod_id is not None and int(prod_id) in self._products_by_id:
            prod = self._products_by_id[int(prod_id)]
            self.label_available_stock.setText(f"Stok: {prod.stock} {prod.unit}")
            self.doubleSpin_unit_price.setValue(float(prod.selling_price))

    def _add_item(self) -> None:
        prod_id = self.combo_product.currentData()
        if prod_id is None:
            return
        prod = self._products_by_id[int(prod_id)]
        qty = int(self.spin_qty.value())
        unit_price = Decimal(str(int(self.doubleSpin_unit_price.value())))

        existing_qty = sum(i["qty"] for i in self._items if i["product_id"] == prod.id)
        if existing_qty + qty > prod.stock:
            QtWidgets.QMessageBox.warning(
                self,
                "Stok Tidak Mencukupi",
                f"Stok tersedia untuk '{prod.name}' hanya {prod.stock} {prod.unit}.",
            )
            return

        for existing in self._items:
            if existing["product_id"] == prod.id:
                existing["qty"] += qty
                existing["unit_price"] = unit_price
                self._refresh_table()
                return

        self._items.append(
            {
                "product_id": prod.id,
                "sku": prod.sku,
                "name": prod.name,
                "qty": qty,
                "unit_price": unit_price,
            }
        )
        self._refresh_table()

    def _remove_item(self) -> None:
        row = self.table_items.currentRow()
        if row >= 0:
            self._items.pop(row)
            self._refresh_table()

    def _refresh_table(self) -> None:
        self.table_items.setRowCount(0)
        total_qty = 0
        total_amount = Decimal("0")
        for item in self._items:
            row = self.table_items.rowCount()
            self.table_items.insertRow(row)
            subtotal = item["unit_price"] * item["qty"]
            total_qty += item["qty"]
            total_amount += subtotal
            self.table_items.setItem(row, 0, make_item(item["sku"]))
            self.table_items.setItem(row, 1, make_item(item["name"]))
            self.table_items.setItem(row, 2, make_item(str(item["qty"]), align=QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter))
            self.table_items.setItem(row, 3, make_item(f"Rp {item['unit_price']:,.0f}", align=QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter))
            self.table_items.setItem(row, 4, make_item(f"Rp {subtotal:,.0f}", align=QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter))
        self.label_total_summary.setText(f"Total Item: {total_qty} | Total Nilai: Rp {total_amount:,.0f}")

    def _save(self) -> None:
        try:
            qdate = self.dateEdit_tx.date()
            tx_date = date(qdate.year(), qdate.month(), qdate.day())
            self.tx_controller.create_outbound(
                reference_no=self.lineEdit_reference_no.text(),
                transaction_date=tx_date,
                destination=self.lineEdit_destination.text(),
                notes=self.lineEdit_notes.text(),
                items=self._items,
                actor=self.actor,
            )
            self.accept()
        except (InsufficientStockError, ValidationError, DatabaseError) as exc:
            QtWidgets.QMessageBox.warning(self, "Gagal Menyimpan", str(exc))


class OpnameDialog(QtWidgets.QDialog, Ui_DialogOpname):
    """Dialog input stok opname dengan perhitungan selisih otomatis."""

    def __init__(
        self,
        tx_controller: StockTransactionController,
        inv_controller: InventoryController,
        actor: User,
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setupUi(self)
        self.tx_controller = tx_controller
        self.inv_controller = inv_controller
        self.actor = actor
        self._products_by_id: dict[int, Product] = {}

        set_button_icon(self.btn_save, "simpan.png")
        set_button_icon(self.btn_cancel, "kembali.png")

        today = date.today()
        self.dateEdit_opname.setDate(QtCore.QDate(today.year, today.month, today.day))
        self.lineEdit_opname_no.setText(
            self.tx_controller.generate_reference_no("OPN", "stock_opnames", "opname_no", today)
        )

        self.combo_reason.addItems(list(OPNAME_REASONS))
        for prod in self.inv_controller.list_products():
            assert prod.id is not None
            self._products_by_id[prod.id] = prod
            self.combo_product.addItem(f"{prod.sku} - {prod.name}", prod.id)

        self.combo_product.currentIndexChanged.connect(self._on_product_changed)
        self.spin_physical_stock.valueChanged.connect(self._update_discrepancy)
        self.btn_save.clicked.connect(self._save)
        self.btn_cancel.clicked.connect(self.reject)
        self._on_product_changed()

    def _on_product_changed(self) -> None:
        prod_id = self.combo_product.currentData()
        if prod_id is not None and int(prod_id) in self._products_by_id:
            prod = self._products_by_id[int(prod_id)]
            self.spin_system_stock.setValue(prod.stock)
            self.spin_physical_stock.setValue(prod.stock)
            self._update_discrepancy()

    def _update_discrepancy(self) -> None:
        diff = int(self.spin_physical_stock.value()) - int(self.spin_system_stock.value())
        self.lineEdit_discrepancy.setText(f"{diff:+d}" if diff != 0 else "0")
        if diff < 0:
            self.lineEdit_discrepancy.setStyleSheet("color: #dc2626; font-weight: bold;")
        elif diff > 0:
            self.lineEdit_discrepancy.setStyleSheet("color: #16a34a; font-weight: bold;")
        else:
            self.lineEdit_discrepancy.setStyleSheet("color: #334155; font-weight: normal;")

    def _save(self) -> None:
        prod_id = self.combo_product.currentData()
        if prod_id is None:
            QtWidgets.QMessageBox.warning(self, "Validasi", "Belum ada data barang.")
            return
        try:
            qdate = self.dateEdit_opname.date()
            opname_date = date(qdate.year(), qdate.month(), qdate.day())
            self.tx_controller.create_stock_opname(
                opname_no=self.lineEdit_opname_no.text(),
                opname_date=opname_date,
                product_id=int(prod_id),
                physical_stock=int(self.spin_physical_stock.value()),
                reason=self.combo_reason.currentText(),
                notes=self.textEdit_notes.toPlainText(),
                actor=self.actor,
            )
            self.accept()
        except (ValidationError, DatabaseError) as exc:
            QtWidgets.QMessageBox.warning(self, "Gagal Menyimpan", str(exc))
