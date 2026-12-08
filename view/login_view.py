"""Halaman Login menggunakan modul hasil compile pyuic5 (ui/login_window.py)."""

from __future__ import annotations

from PyQt5 import QtWidgets

from controller.auth_controller import AuthenticationError, AuthController
from model.database import DatabaseError, DatabaseManager
from ui.login_window import Ui_LoginWindow
from view.styles import set_button_icon, set_label_pixmap


class LoginWindow(QtWidgets.QMainWindow, Ui_LoginWindow):
    """Window login dinamis untuk Admin, Staf Gudang, dan Manajer Gudang."""

    def __init__(self, db: DatabaseManager) -> None:
        super().__init__()
        self.setupUi(self)
        self.db = db
        self.auth_controller = AuthController(db)
        self._main_window: QtWidgets.QMainWindow | None = None

        set_label_pixmap(self.label_icon, "login_header.png")
        set_button_icon(self.pushButton_login, "login.png")
        set_button_icon(self.pushButton_exit, "kembali.png")

        self.pushButton_login.clicked.connect(self._handle_login)
        self.pushButton_exit.clicked.connect(self.close)
        self.lineEdit_password.returnPressed.connect(self._handle_login)
        self.lineEdit_username.returnPressed.connect(self.lineEdit_password.setFocus)

        self._check_db_status()

    def _check_db_status(self) -> None:
        ok, message = self.db.test_connection()
        if ok:
            self.label_db_status.setText(f"Status Database: {message}")
            self.label_db_status.setStyleSheet("color: #15803d; font-size: 8.5pt;")
        else:
            self.label_db_status.setText(
                f"Status Database: Belum terhubung ke MySQL Laragon.\n{message}"
            )
            self.label_db_status.setStyleSheet("color: #b91c1c; font-size: 8.5pt;")

    def _handle_login(self) -> None:
        username = self.lineEdit_username.text()
        password = self.lineEdit_password.text()
        try:
            user = self.auth_controller.login(username, password)
        except AuthenticationError as exc:
            QtWidgets.QMessageBox.warning(self, "Login Gagal", str(exc))
            return
        except DatabaseError as exc:
            self._check_db_status()
            QtWidgets.QMessageBox.critical(
                self,
                "Kesalahan Database",
                f"Tidak dapat terhubung ke MySQL Laragon.\nPastikan layanan MySQL aktif dan database 'manajemen_stok_gudang' sudah diimpor.\n\nDetail: {exc}",
            )
            return

        from view.main_view import MainWindow

        self._main_window = MainWindow(db=self.db, auth_controller=self.auth_controller, user=user)
        self._main_window.show()
        self.close()
