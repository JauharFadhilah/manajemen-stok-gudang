"""Entry point aplikasi desktop Manajemen Stok Gudang (Python 3.11 + PyQt5 + Laragon MySQL)."""

from __future__ import annotations

import sys

from PyQt5 import QtCore, QtWidgets

from model.database import DatabaseManager
from view.login_view import LoginWindow
from view.styles import APP_STYLESHEET


def main() -> int:
    """Inisialisasi QApplication, DatabaseManager, dan jendela Login."""
    QtWidgets.QApplication.setAttribute(QtCore.Qt.AA_EnableHighDpiScaling, True)
    QtWidgets.QApplication.setAttribute(QtCore.Qt.AA_UseHighDpiPixmaps, True)

    app = QtWidgets.QApplication(sys.argv)
    app.setApplicationName("Manajemen Stok Gudang")
    app.setStyle("Fusion")
    app.setStyleSheet(APP_STYLESHEET)

    db = DatabaseManager()
    login_window = LoginWindow(db)
    login_window.show()
    return app.exec_()


if __name__ == "__main__":
    sys.exit(main())
