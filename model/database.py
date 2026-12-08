"""DatabaseManager untuk koneksi dan transaksi atomik MySQL/MariaDB (Laragon)."""

from __future__ import annotations

from contextlib import contextmanager
from typing import Any, Generator, Sequence

import mysql.connector
from mysql.connector import Error as MySQLError
from mysql.connector.connection import MySQLConnection

from config import DatabaseConfig, get_db_config


class DatabaseError(Exception):
    """Exception khusus untuk kesalahan koneksi atau query database."""


class DatabaseManager:
    """Mengelola koneksi ke database MySQL `manajemen_stok_gudang` di Laragon."""

    def __init__(self, config: DatabaseConfig | None = None) -> None:
        self.config: DatabaseConfig = config or get_db_config()

    def get_connection(self, *, autocommit: bool = False) -> MySQLConnection:
        """Membuka koneksi baru ke server MySQL/MariaDB Laragon."""
        try:
            conn = mysql.connector.connect(
                host=self.config.host,
                port=self.config.port,
                user=self.config.user,
                password=self.config.password,
                database=self.config.database,
                charset=self.config.charset,
                use_pure=True,
                autocommit=autocommit,
                connection_timeout=5,
            )
            return conn
        except MySQLError as exc:
            raise DatabaseError(
                f"Gagal terhubung ke MySQL ({self.config.host}:{self.config.port}/"
                f"{self.config.database}): {exc}"
            ) from exc

    def test_connection(self) -> tuple[bool, str]:
        """Memeriksa apakah layanan MySQL Laragon dan database siap digunakan."""
        try:
            conn = self.get_connection(autocommit=True)
            try:
                cur = conn.cursor()
                cur.execute("SELECT DATABASE(), VERSION()")
                row = cur.fetchone()
                cur.close()
                db_name = row[0] if row else self.config.database
                version = row[1] if row else "-"
                return True, f"Terhubung ke '{db_name}' (MySQL {version})"
            finally:
                conn.close()
        except DatabaseError as exc:
            return False, str(exc)

    @contextmanager
    def transaction(self) -> Generator[Any, None, None]:
        """Context manager transaksi atomik (commit otomatis atau rollback saat gagal)."""
        conn = self.get_connection(autocommit=False)
        cursor = conn.cursor(dictionary=True)
        try:
            yield cursor
            conn.commit()
        except Exception as exc:
            conn.rollback()
            if isinstance(exc, MySQLError):
                raise DatabaseError(f"Kesalahan transaksi database: {exc}") from exc
            raise
        finally:
            cursor.close()
            conn.close()

    def fetch_all(self, sql: str, params: Sequence[Any] | None = None) -> list[dict[str, Any]]:
        """Menjalankan query SELECT dan mengembalikan semua baris sebagai list dict."""
        conn = self.get_connection(autocommit=True)
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(sql, params or ())
            return list(cursor.fetchall())
        except MySQLError as exc:
            raise DatabaseError(f"Gagal membaca data: {exc}") from exc
        finally:
            cursor.close()
            conn.close()

    def fetch_one(self, sql: str, params: Sequence[Any] | None = None) -> dict[str, Any] | None:
        """Menjalankan query SELECT dan mengembalikan satu baris atau None."""
        conn = self.get_connection(autocommit=True)
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(sql, params or ())
            return cursor.fetchone()
        except MySQLError as exc:
            raise DatabaseError(f"Gagal membaca data: {exc}") from exc
        finally:
            cursor.close()
            conn.close()

    def execute(self, sql: str, params: Sequence[Any] | None = None) -> int:
        """Menjalankan query INSERT/UPDATE/DELETE dan mengembalikan lastrowid atau rowcount."""
        with self.transaction() as cursor:
            cursor.execute(sql, params or ())
            return cursor.lastrowid if cursor.lastrowid else cursor.rowcount
