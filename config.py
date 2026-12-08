"""Konfigurasi aplikasi dan resolusi path berbasis pathlib.Path."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR: Path = Path(__file__).resolve().parent
UI_DIR: Path = BASE_DIR / "ui"
ICONS_DIR: Path = UI_DIR / "icons"
EXPORTS_DIR: Path = BASE_DIR / "exports"
DATABASE_DIR: Path = BASE_DIR / "database"
ENV_FILE: Path = BASE_DIR / ".env"

# Pastikan direktori ekspor tersedia
EXPORTS_DIR.mkdir(parents=True, exist_ok=True)

if ENV_FILE.exists():
    load_dotenv(dotenv_path=ENV_FILE, override=False)


@dataclass(frozen=True)
class DatabaseConfig:
    """Konfigurasi koneksi MySQL/MariaDB Laragon."""

    host: str = os.getenv("DB_HOST", "127.0.0.1")
    port: int = int(os.getenv("DB_PORT", "3306"))
    user: str = os.getenv("DB_USER", "root")
    password: str = os.getenv("DB_PASSWORD", "")
    database: str = os.getenv("DB_NAME", "manajemen_stok_gudang")
    charset: str = "utf8mb4"


def get_db_config() -> DatabaseConfig:
    """Mengembalikan konfigurasi database terbaru dari environment."""
    return DatabaseConfig(
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "manajemen_stok_gudang"),
    )


def ui_path(filename: str) -> Path:
    """Mengembalikan path absolut file .ui di dalam folder ui/."""
    return UI_DIR / filename


def icon_path(filename: str) -> Path:
    """Mengembalikan path absolut file ikon di dalam folder ui/icons/."""
    return ICONS_DIR / filename
