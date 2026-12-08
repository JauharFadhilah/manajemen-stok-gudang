"""Controller CRUD user dan manajemen peran (khusus Admin)."""

from __future__ import annotations

from controller.activity_log_controller import ActivityLogController
from controller.auth_controller import AuthController
from controller.inventory_controller import ValidationError
from model.database import DatabaseManager
from model.entities import ROLES, User


class UserController:
    """Mengelola data user (`Admin`, `Staf Gudang`, `Manajer Gudang`)."""

    def __init__(self, db: DatabaseManager) -> None:
        self.db = db
        self.activity_log = ActivityLogController(db)

    def list_users(self, keyword: str = "") -> list[User]:
        """Mengambil daftar user dengan pencarian opsional nama/username/role."""
        if keyword.strip():
            like = f"%{keyword.strip()}%"
            rows = self.db.fetch_all(
                """
                SELECT id, full_name, username, role, is_active, created_at, updated_at
                FROM users
                WHERE full_name LIKE %s OR username LIKE %s OR role LIKE %s
                ORDER BY id ASC
                """,
                (like, like, like),
            )
        else:
            rows = self.db.fetch_all(
                """
                SELECT id, full_name, username, role, is_active, created_at, updated_at
                FROM users
                ORDER BY id ASC
                """
            )
        return [
            User(
                id=row["id"],
                full_name=row["full_name"],
                username=row["username"],
                role=row["role"],
                is_active=bool(row["is_active"]),
                created_at=row["created_at"],
                updated_at=row["updated_at"],
            )
            for row in rows
        ]

    def get_user(self, user_id: int) -> User | None:
        """Mengambil satu user berdasarkan ID."""
        row = self.db.fetch_one(
            """
            SELECT id, full_name, username, role, is_active, created_at, updated_at
            FROM users WHERE id = %s
            """,
            (user_id,),
        )
        if not row:
            return None
        return User(
            id=row["id"],
            full_name=row["full_name"],
            username=row["username"],
            role=row["role"],
            is_active=bool(row["is_active"]),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def create_user(
        self,
        *,
        full_name: str,
        username: str,
        password: str,
        role: str,
        is_active: bool,
        actor: User,
    ) -> int:
        """Membuat user baru dengan password ter-hash dan audit log."""
        clean_name = full_name.strip()
        clean_username = username.strip()
        if not clean_name:
            raise ValidationError("Nama lengkap wajib diisi.")
        if not clean_username or " " in clean_username:
            raise ValidationError("Username wajib diisi dan tidak boleh mengandung spasi.")
        if len(password) < 4:
            raise ValidationError("Password minimal 4 karakter.")
        if role not in ROLES:
            raise ValidationError(f"Role tidak valid. Pilih salah satu: {', '.join(ROLES)}")

        existing = self.db.fetch_one("SELECT id FROM users WHERE username = %s", (clean_username,))
        if existing:
            raise ValidationError(f"Username '{clean_username}' sudah digunakan.")

        password_hash = AuthController.hash_password(password)
        with self.db.transaction() as cursor:
            cursor.execute(
                """
                INSERT INTO users (full_name, username, password_hash, role, is_active)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (clean_name, clean_username, password_hash, role, int(is_active)),
            )
            new_id = int(cursor.lastrowid)
            self.activity_log.record_with_cursor(
                cursor,
                user=actor,
                action="CREATE_USER",
                module="Users",
                target_id=new_id,
                description=f"Menambah user '{clean_username}' dengan role '{role}'",
            )
            return new_id

    def update_user(
        self,
        *,
        user_id: int,
        full_name: str,
        username: str,
        role: str,
        is_active: bool,
        new_password: str = "",
        actor: User,
    ) -> None:
        """Memperbarui data user; password hanya diubah jika new_password diisi."""
        clean_name = full_name.strip()
        clean_username = username.strip()
        if not clean_name:
            raise ValidationError("Nama lengkap wajib diisi.")
        if not clean_username or " " in clean_username:
            raise ValidationError("Username wajib diisi dan tidak boleh mengandung spasi.")
        if role not in ROLES:
            raise ValidationError("Role tidak valid.")
        if new_password and len(new_password) < 4:
            raise ValidationError("Password baru minimal 4 karakter.")

        duplicate = self.db.fetch_one(
            "SELECT id FROM users WHERE username = %s AND id <> %s",
            (clean_username, user_id),
        )
        if duplicate:
            raise ValidationError(f"Username '{clean_username}' sudah dipakai user lain.")

        if actor.id == user_id and not is_active:
            raise ValidationError("Anda tidak dapat menonaktifkan akun yang sedang login.")

        with self.db.transaction() as cursor:
            if new_password:
                password_hash = AuthController.hash_password(new_password)
                cursor.execute(
                    """
                    UPDATE users
                    SET full_name = %s, username = %s, password_hash = %s, role = %s, is_active = %s
                    WHERE id = %s
                    """,
                    (clean_name, clean_username, password_hash, role, int(is_active), user_id),
                )
            else:
                cursor.execute(
                    """
                    UPDATE users
                    SET full_name = %s, username = %s, role = %s, is_active = %s
                    WHERE id = %s
                    """,
                    (clean_name, clean_username, role, int(is_active), user_id),
                )

            self.activity_log.record_with_cursor(
                cursor,
                user=actor,
                action="UPDATE_USER",
                module="Users",
                target_id=user_id,
                description=f"Memperbarui user '{clean_username}' (role: {role}, aktif: {is_active})",
            )

    def delete_user(self, *, user_id: int, actor: User) -> None:
        """Menghapus user dengan proteksi akun aktif & minimal satu Admin."""
        if actor.id == user_id:
            raise ValidationError("Tidak dapat menghapus akun yang sedang digunakan untuk login.")

        target = self.get_user(user_id)
        if not target:
            raise ValidationError("Data user tidak ditemukan.")

        if target.role == "Admin":
            admin_count = self.db.fetch_one("SELECT COUNT(*) AS total FROM users WHERE role = 'Admin'")
            if admin_count and int(admin_count["total"]) <= 1:
                raise ValidationError("Sistem harus memiliki minimal satu akun Admin.")

        # Cek apakah user sudah memiliki riwayat transaksi gudang
        has_tx = self.db.fetch_one(
            """
            SELECT (
                (SELECT COUNT(*) FROM inbound_transactions WHERE user_id = %s) +
                (SELECT COUNT(*) FROM outbound_transactions WHERE user_id = %s) +
                (SELECT COUNT(*) FROM stock_opnames WHERE user_id = %s)
            ) AS total_tx
            """,
            (user_id, user_id, user_id),
        )
        if has_tx and int(has_tx["total_tx"]) > 0:
            raise ValidationError(
                "User ini sudah memiliki riwayat transaksi stok. Nonaktifkan akun saja daripada menghapusnya."
            )

        with self.db.transaction() as cursor:
            cursor.execute("DELETE FROM users WHERE id = %s", (user_id,))
            self.activity_log.record_with_cursor(
                cursor,
                user=actor,
                action="DELETE_USER",
                module="Users",
                target_id=user_id,
                description=f"Menghapus user '{target.username}' ({target.role})",
            )
