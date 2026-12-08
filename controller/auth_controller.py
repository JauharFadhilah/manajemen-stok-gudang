"""Controller autentikasi, hashing password, dan manajemen sesi login."""

from __future__ import annotations

import hashlib
import hmac
import os

from controller.activity_log_controller import ActivityLogController
from model.database import DatabaseManager
from model.entities import User


class AuthenticationError(Exception):
    """Exception saat kredensial login tidak valid atau akun nonaktif."""


class AuthController:
    """Menangani login, logout, dan hashing password PBKDF2-SHA256."""

    PBKDF2_ITERATIONS: int = 100_000

    def __init__(self, db: DatabaseManager) -> None:
        self.db = db
        self.activity_log = ActivityLogController(db)
        self.current_user: User | None = None

    @classmethod
    def hash_password(cls, plain_password: str) -> str:
        """Menghasilkan hash password PBKDF2-SHA256 dengan salt acak 16 byte."""
        if not plain_password:
            raise ValueError("Password tidak boleh kosong.")
        salt = os.urandom(16).hex()
        digest = hashlib.pbkdf2_hmac(
            "sha256",
            plain_password.encode("utf-8"),
            salt.encode("utf-8"),
            cls.PBKDF2_ITERATIONS,
        ).hex()
        return f"pbkdf2_sha256${cls.PBKDF2_ITERATIONS}${salt}${digest}"

    @staticmethod
    def verify_password(plain_password: str, stored_hash: str) -> bool:
        """Memverifikasi password terhadap hash PBKDF2-SHA256 tersimpan."""
        if not plain_password or not stored_hash:
            return False
        parts = stored_hash.split("$")
        if len(parts) != 4 or parts[0] != "pbkdf2_sha256":
            return False
        try:
            iterations = int(parts[1])
            salt = parts[2]
            expected_digest = parts[3]
        except ValueError:
            return False
        computed = hashlib.pbkdf2_hmac(
            "sha256",
            plain_password.encode("utf-8"),
            salt.encode("utf-8"),
            iterations,
        ).hex()
        return hmac.compare_digest(computed, expected_digest)

    def login(self, username: str, password: str) -> User:
        """Memvalidasi username & password lalu membuka sesi pengguna."""
        clean_username = username.strip()
        if not clean_username or not password:
            raise AuthenticationError("Username dan password wajib diisi.")

        row = self.db.fetch_one(
            """
            SELECT id, full_name, username, password_hash, role, is_active, created_at, updated_at
            FROM users
            WHERE username = %s
            LIMIT 1
            """,
            (clean_username,),
        )
        if not row or not self.verify_password(password, row["password_hash"]):
            raise AuthenticationError("Username atau password salah.")

        if not bool(row["is_active"]):
            raise AuthenticationError("Akun Anda sedang dinonaktifkan. Hubungi Admin.")

        user = User(
            id=row["id"],
            full_name=row["full_name"],
            username=row["username"],
            role=row["role"],
            is_active=bool(row["is_active"]),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )
        self.current_user = user
        self.activity_log.record(
            user=user,
            action="LOGIN",
            module="Auth",
            target_id=user.id,
            description=f"User '{user.username}' ({user.role}) berhasil login ke sistem",
        )
        return user

    def logout(self) -> None:
        """Mencatat logout dan mengosongkan sesi aktif."""
        if self.current_user is not None:
            user = self.current_user
            self.activity_log.record(
                user=user,
                action="LOGOUT",
                module="Auth",
                target_id=user.id,
                description=f"User '{user.username}' logout dari sistem",
            )
            self.current_user = None
