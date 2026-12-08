"""Helper UI, resolusi path .ui & ikon berbasis pathlib, serta stylesheet aplikasi."""

from __future__ import annotations

from PyQt5 import QtCore, QtGui, QtWidgets, uic

from config import icon_path, ui_path

APP_STYLESHEET = """
QMainWindow, QDialog {
    background-color: #f4f6f9;
    color: #1e293b;
    font-family: 'Segoe UI', sans-serif;
    font-size: 9.5pt;
}
QFrame#frame_card {
    background-color: #ffffff;
    border: 1px solid #dce3ec;
    border-radius: 10px;
}
QFrame#frame_sidebar {
    background-color: #0f2942;
    border: none;
    color: #f8fafc;
}
QFrame#frame_sidebar QLabel#label_app_brand {
    color: #ffffff;
    padding: 4px 2px;
}
QFrame#frame_user_badge {
    background-color: #173a5e;
    border: 1px solid #264f7a;
    border-radius: 8px;
}
QFrame#frame_user_badge QLabel {
    color: #e2e8f0;
}
QFrame#frame_sidebar QPushButton {
    text-align: left;
    padding: 8px 12px;
    border: none;
    border-radius: 6px;
    color: #cbd5e1;
    background-color: transparent;
    font-weight: 500;
}
QFrame#frame_sidebar QPushButton:hover {
    background-color: #1b436b;
    color: #ffffff;
}
QFrame#frame_sidebar QPushButton[active="true"] {
    background-color: #2563eb;
    color: #ffffff;
    font-weight: 600;
}
QFrame#frame_sidebar QPushButton#btn_logout {
    background-color: #7f1d1d;
    color: #fee2e2;
    text-align: center;
    font-weight: 600;
}
QFrame#frame_sidebar QPushButton#btn_logout:hover {
    background-color: #991b1b;
}
QFrame#frame_kpi_sku, QFrame#frame_kpi_units, QFrame#frame_kpi_asset, QFrame#frame_kpi_low_stock {
    background-color: #ffffff;
    border: 1px solid #dce3ec;
    border-radius: 8px;
    padding: 8px;
}
QFrame#frame_kpi_low_stock QLabel#label_kpi_low_stock {
    color: #b91c1c;
}
QGroupBox {
    background-color: #ffffff;
    border: 1px solid #dce3ec;
    border-radius: 8px;
    margin-top: 10px;
    padding-top: 10px;
    font-weight: 600;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
    color: #0f2942;
}
QTableWidget {
    background-color: #ffffff;
    alternate-background-color: #f8fafc;
    border: 1px solid #dce3ec;
    border-radius: 6px;
    gridline-color: #e2e8f0;
    selection-background-color: #dbeafe;
    selection-color: #0f172a;
}
QHeaderView::section {
    background-color: #1e3a5f;
    color: #ffffff;
    padding: 6px 8px;
    border: none;
    border-right: 1px solid #2b4c77;
    font-weight: 600;
}
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QDateEdit, QPlainTextEdit {
    background-color: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    padding: 5px 8px;
}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus, QDateEdit:focus, QPlainTextEdit:focus {
    border: 1px solid #2563eb;
}
QPushButton {
    background-color: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    padding: 6px 12px;
    font-weight: 500;
}
QPushButton:hover {
    background-color: #f1f5f9;
    border-color: #94a3b8;
}
QPushButton#pushButton_login, QPushButton#btn_save, QPushButton#btn_add_user,
QPushButton#btn_add_product, QPushButton#btn_add_category, QPushButton#btn_add_supplier,
QPushButton#btn_add_inbound, QPushButton#btn_add_outbound, QPushButton#btn_add_opname,
QPushButton#btn_export_pdf {
    background-color: #2563eb;
    color: #ffffff;
    border: 1px solid #1d4ed8;
}
QPushButton#pushButton_login:hover, QPushButton#btn_save:hover, QPushButton#btn_add_user:hover,
QPushButton#btn_add_product:hover, QPushButton#btn_add_category:hover, QPushButton#btn_add_supplier:hover,
QPushButton#btn_add_inbound:hover, QPushButton#btn_add_outbound:hover, QPushButton#btn_add_opname:hover,
QPushButton#btn_export_pdf:hover {
    background-color: #1d4ed8;
}
QPushButton#btn_delete_user, QPushButton#btn_delete_product,
QPushButton#btn_delete_category, QPushButton#btn_delete_supplier {
    background-color: #fee2e2;
    color: #991b1b;
    border: 1px solid #fecaca;
}
QPushButton#btn_delete_user:hover, QPushButton#btn_delete_product:hover,
QPushButton#btn_delete_category:hover, QPushButton#btn_delete_supplier:hover {
    background-color: #fecaca;
}
"""


def load_ui(widget: QtWidgets.QWidget, filename: str) -> None:
    """Memuat file .ui dari folder ui/ menggunakan pathlib agar aman dari mana pun dijalankan."""
    path = ui_path(filename)
    if not path.exists():
        raise FileNotFoundError(f"File UI tidak ditemukan: {path}")
    uic.loadUi(str(path), widget)


def set_button_icon(button: QtWidgets.QAbstractButton, icon_filename: str) -> None:
    """Menetapkan ikon tombol secara eksplisit menggunakan path absolut berbasis pathlib."""
    path = icon_path(icon_filename)
    if path.exists():
        button.setIcon(QtGui.QIcon(str(path)))


def set_label_pixmap(label: QtWidgets.QLabel, icon_filename: str) -> None:
    """Menetapkan gambar QLabel menggunakan path absolut berbasis pathlib."""
    path = icon_path(icon_filename)
    if path.exists():
        label.setPixmap(QtGui.QPixmap(str(path)))


def configure_table(
    table: QtWidgets.QTableWidget,
    headers: list[str],
    *,
    stretch_last: bool = True,
) -> None:
    """Konfigurasi standar QTableWidget agar rapi, read-only, dan mudah diseleksi."""
    table.setColumnCount(len(headers))
    table.setHorizontalHeaderLabels(headers)
    table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
    table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
    table.setSelectionMode(QtWidgets.QAbstractItemView.SingleSelection)
    table.setAlternatingRowColors(True)
    table.verticalHeader().setVisible(False)
    header = table.horizontalHeader()
    header.setStretchLastSection(stretch_last)
    header.setSectionResizeMode(QtWidgets.QHeaderView.ResizeToContents)
    if stretch_last and len(headers) > 0:
        header.setSectionResizeMode(len(headers) - 1, QtWidgets.QHeaderView.Stretch)
    table.setSortingEnabled(False)


def make_item(
    text: str,
    *,
    align: QtCore.Qt.AlignmentFlag = QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter,
    user_data: object = None,
    foreground: str | None = None,
) -> QtWidgets.QTableWidgetItem:
    """Membuat QTableWidgetItem dengan alignment, user_data, dan warna opsional."""
    item = QtWidgets.QTableWidgetItem(text)
    item.setTextAlignment(align)
    if user_data is not None:
        item.setData(QtCore.Qt.UserRole, user_data)
    if foreground:
        item.setForeground(QtGui.QBrush(QtGui.QColor(foreground)))
    return item
