# Aplikasi Desktop Manajemen Stok Gudang (Python 3.11 + PyQt5 + MySQL Laragon)

Aplikasi desktop **Manajemen Stok Gudang** berbasis **Python 3.11**, **PyQt5** (dengan file `.ui` **Qt Designer**), dan database **MySQL / MariaDB** di **Laragon** (`manajemen_stok_gudang`).

---

## 1. Struktur Arsitektur (MVC / Layered)

```text
UAS PBO/
├── main.py                              # Entry point aplikasi
├── config.py                            # Konfigurasi .env & resolusi path berbasis pathlib.Path
├── .env                                 # Konfigurasi koneksi MySQL Laragon
├── .env.example                         # Contoh template .env
├── requirements.txt                     # Daftar dependensi Python
├── database/
│   └── manajemen_stok_gudang.sql        # Skema DDL MySQL/MariaDB (InnoDB) + seed data awal
├── exports/                             # Folder default ekspor laporan CSV & PDF
├── model/
│   ├── database.py                      # DatabaseManager (koneksi & transaksi atomik commit/rollback)
│   └── entities.py                      # Entitas domain (User, Category, Supplier, Product, dll.)
├── controller/
│   ├── auth_controller.py               # Login, logout, hashing password PBKDF2-SHA256
│   ├── user_controller.py               # CRUD user & manajemen role (Admin)
│   ├── inventory_controller.py          # CRUD barang, kategori, supplier (Staf Gudang)
│   ├── stock_transaction_controller.py  # Inbound, Outbound (validasi stok), & Stok Opname atomik
│   ├── activity_log_controller.py       # Pencatatan & filter activity_logs + stock_movements
│   └── report_controller.py             # Dashboard analytics & ekspor laporan CSV/PDF
├── view/
│   ├── login_view.py                    # Window login
│   ├── main_view.py                     # Window utama dengan navigasi RBAC per role
│   ├── dialogs.py                       # Dialog CRUD & transaksi
│   ├── chart_widget.py                  # Grafik batang mutasi stok 7 hari terakhir (QPainter)
│   └── styles.py                        # Loader .ui, ikon berbasis pathlib, & stylesheet
└── ui/
    ├── icons/                           # Aset ikon PNG
    ├── login_window.ui & .py            # Qt Designer + hasil compile pyuic5 -x
    ├── main_window.ui & .py             # Qt Designer + hasil compile pyuic5 -x
    ├── dialog_user.ui & .py             # Qt Designer + hasil compile pyuic5 -x
    ├── dialog_category.ui & .py         # Qt Designer + hasil compile pyuic5 -x
    ├── dialog_supplier.ui & .py         # Qt Designer + hasil compile pyuic5 -x
    ├── dialog_product.ui & .py          # Qt Designer + hasil compile pyuic5 -x
    ├── dialog_inbound.ui & .py          # Qt Designer + hasil compile pyuic5 -x
    ├── dialog_outbound.ui & .py         # Qt Designer + hasil compile pyuic5 -x
    └── dialog_opname.ui & .py           # Qt Designer + hasil compile pyuic5 -x
```

---

## 2. Hak Akses & Akun Default (RBAC)

| Role | Username | Password | Hak Akses |
| :--- | :--- | :--- | :--- |
| **Admin** | `admin` | `admin123` | Login, Kelola Data User (CRUD user, role, status aktif, hash password) |
| **Staf Gudang** | `staf` | `staf123` | Login, Master Barang/Kategori/Supplier, Pembelian/Inbound, Barang Keluar/Outbound, Stok Opname |
| **Manajer Gudang** | `manajer` | `manajer123` | Login, Dashboard Analytics & Peringatan Stok Minimum, Audit Log & Mutasi Stok, Laporan & Ekspor CSV/PDF |

---

## 3. Langkah Menjalankan di Laragon (Windows)

### A. Menyalakan MySQL & Mengimpor Database
1. Buka **Laragon**, lalu klik **Start All** (pastikan layanan **MySQL** berjalan pada port `3306`).
2. Impor file `database/manajemen_stok_gudang.sql` menggunakan salah satu cara berikut:
   - **HeidiSQL (bawaan Laragon)**: Buka **Database** di Laragon -> Connect -> `File` -> `Load SQL file...` -> pilih `database/manajemen_stok_gudang.sql` -> tekan `F9` (Run).
   - **phpMyAdmin**: Buka `http://localhost/phpmyadmin` -> tab **Import** -> pilih `database/manajemen_stok_gudang.sql` -> klik **Import**.
   - **Terminal Laragon**:
     ```bash
     mysql -u root -h 127.0.0.1 -P 3306 < database/manajemen_stok_gudang.sql
     ```

### B. Menyesuaikan Konfigurasi `.env` (Opsional)
File `.env` sudah disiapkan untuk setelan default Laragon:
```env
DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=root
DB_PASSWORD=
DB_NAME=manajemen_stok_gudang
```
Jika MySQL Laragon Anda menggunakan password atau port berbeda, sesuaikan nilainya di `.env`.

### C. Memeriksa Koneksi & Menjalankan Aplikasi dengan Python 3.11
Pastikan dependensi terpasang di Python 3.11:
```powershell
& "C:\Users\jauha\AppData\Local\Programs\Python\Python311\python.exe" -m pip install -r requirements.txt
```

Cek koneksi ke database `manajemen_stok_gudang`:
```powershell
& "C:\Users\jauha\AppData\Local\Programs\Python\Python311\python.exe" -c "from model.database import DatabaseManager; print(DatabaseManager().test_connection())"
```

Jalankan aplikasi desktop:
```powershell
& "C:\Users\jauha\AppData\Local\Programs\Python\Python311\python.exe" main.py
```

---

## 4. Mengedit Tampilan `.ui` di Qt Designer & Compile dengan `pyuic5 -x`
Seluruh desain UI tersimpan di folder `ui/` dalam pasangan file `.ui` (Qt Designer) dan `.py` (hasil generate `pyuic5 -x`). Layer `view/` mengimpor langsung kelas `Ui_*` dari `ui/*.py` (misalnya `from ui.main_window import Ui_MainWindow`).

1. Buka Qt Designer dari Python 3.11 (`pyqt5-tools`):
   ```powershell
   & "C:\Users\jauha\AppData\Local\Programs\Python\Python311\Scripts\pyqt5-tools.exe" designer
   ```
2. Setelah selesai mengedit dan menyimpan file `.ui`, compile ulang ke `.py` menggunakan `pyuic5 -x`:
   ```powershell
   & "C:\Users\jauha\AppData\Local\Programs\Python\Python311\Scripts\pyuic5.exe" -x ui\main_window.ui -o ui\main_window.py
   ```
   Atau compile seluruh file `.ui` sekaligus:
   ```powershell
   $pyuic = "C:\Users\jauha\AppData\Local\Programs\Python\Python311\Scripts\pyuic5.exe"
   Get-ChildItem "ui\*.ui" | ForEach-Object { & $pyuic -x $_.FullName -o ([System.IO.Path]::ChangeExtension($_.FullName, ".py")) }
   ```
> **Catatan:** Jangan mengubah `objectName` widget utama yang dihubungkan ke Python (misalnya `btn_nav_dashboard`, `table_products`, `lineEdit_username`, dsb.) saat mengedit tata letak atau gaya di Qt Designer.
