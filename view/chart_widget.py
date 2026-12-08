"""Widget grafik batang kustom menggunakan QPainter untuk Dashboard Manajer Gudang."""

from __future__ import annotations

from typing import Any

from PyQt5 import QtCore, QtGui, QtWidgets


class StockChartWidget(QtWidgets.QWidget):
    """Menampilkan grafik batang mutasi stok 7 hari terakhir (Masuk, Keluar, Opname)."""

    def __init__(self, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)
        self._series: list[dict[str, Any]] = []
        self.setMinimumHeight(240)

    def set_data(self, series: list[dict[str, Any]]) -> None:
        self._series = series
        self.update()

    def paintEvent(self, event: QtGui.QPaintEvent) -> None:  # noqa: N802
        super().paintEvent(event)
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.Antialiasing)

        rect = self.rect()
        painter.fillRect(rect, QtGui.QColor("#ffffff"))

        if not self._series:
            painter.setPen(QtGui.QColor("#64748b"))
            painter.drawText(rect, QtCore.Qt.AlignCenter, "Belum ada data mutasi stok.")
            return

        left_pad = 44
        right_pad = 18
        top_pad = 34
        bottom_pad = 36
        plot_w = max(40, rect.width() - left_pad - right_pad)
        plot_h = max(40, rect.height() - top_pad - bottom_pad)

        max_val = max(
            [max(item["in"], item["out"], item["opname"]) for item in self._series] + [5]
        )

        # Legend
        legend_items = [
            ("Masuk (IN)", QtGui.QColor("#16a34a")),
            ("Keluar (OUT)", QtGui.QColor("#dc2626")),
            ("Opname", QtGui.QColor("#d97706")),
        ]
        lx = left_pad
        painter.setFont(QtGui.QFont("Segoe UI", 8))
        for label, color in legend_items:
            painter.fillRect(lx, 10, 12, 12, color)
            painter.setPen(QtGui.QColor("#334155"))
            painter.drawText(lx + 16, 20, label)
            lx += 105

        # Grid lines
        grid_steps = 4
        for step in range(grid_steps + 1):
            y = top_pad + int(plot_h * (1 - step / grid_steps))
            painter.setPen(QtGui.QPen(QtGui.QColor("#e2e8f0"), 1))
            painter.drawLine(left_pad, y, left_pad + plot_w, y)
            val_label = str(int(round(max_val * step / grid_steps)))
            painter.setPen(QtGui.QColor("#64748b"))
            painter.drawText(
                4,
                y - 8,
                left_pad - 10,
                16,
                QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter,
                val_label,
            )

        # Bars per day
        n = len(self._series)
        group_w = plot_w / max(1, n)
        bar_w = max(5, min(18, (group_w * 0.72) / 3))
        colors = (
            ("in", QtGui.QColor("#16a34a")),
            ("out", QtGui.QColor("#dc2626")),
            ("opname", QtGui.QColor("#d97706")),
        )

        for idx, item in enumerate(self._series):
            group_center = left_pad + group_w * (idx + 0.5)
            start_x = group_center - (bar_w * 3 + 4) / 2
            for b_idx, (key, color) in enumerate(colors):
                val = int(item.get(key, 0))
                bar_h = (val / max_val) * plot_h if max_val > 0 else 0
                x = int(start_x + b_idx * (bar_w + 2))
                y = int(top_pad + plot_h - bar_h)
                if bar_h > 0:
                    painter.fillRect(x, y, int(bar_w), max(2, int(bar_h)), color)

            painter.setPen(QtGui.QColor("#334155"))
            painter.drawText(
                int(left_pad + group_w * idx),
                top_pad + plot_h + 6,
                int(group_w),
                22,
                QtCore.Qt.AlignCenter,
                str(item["label"]),
            )
