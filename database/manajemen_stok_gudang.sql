-- =============================================================================
-- Database: manajemen_stok_gudang
-- Target  : MySQL 8.0 / MariaDB (Laragon)
-- Engine  : InnoDB | Charset: utf8mb4
-- =============================================================================

CREATE DATABASE IF NOT EXISTS `manajemen_stok_gudang`
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE `manajemen_stok_gudang`;

SET FOREIGN_KEY_CHECKS = 0;

DROP TABLE IF EXISTS `activity_logs`;
DROP TABLE IF EXISTS `stock_movements`;
DROP TABLE IF EXISTS `stock_opnames`;
DROP TABLE IF EXISTS `outbound_details`;
DROP TABLE IF EXISTS `outbound_transactions`;
DROP TABLE IF EXISTS `inbound_details`;
DROP TABLE IF EXISTS `inbound_transactions`;
DROP TABLE IF EXISTS `products`;
DROP TABLE IF EXISTS `suppliers`;
DROP TABLE IF EXISTS `categories`;
DROP TABLE IF EXISTS `users`;

SET FOREIGN_KEY_CHECKS = 1;

-- -----------------------------------------------------------------------------
-- 1. Tabel users (Admin, Staf Gudang, Manajer Gudang)
-- -----------------------------------------------------------------------------
CREATE TABLE `users` (
  `id` INT UNSIGNED NOT NULL AUTO_INCREMENT,
  `full_name` VARCHAR(100) NOT NULL,
  `username` VARCHAR(50) NOT NULL,
  `password_hash` VARCHAR(255) NOT NULL,
  `role` ENUM('Admin', 'Staf Gudang', 'Manajer Gudang') NOT NULL DEFAULT 'Staf Gudang',
  `is_active` TINYINT(1) NOT NULL DEFAULT 1,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_users_username` (`username`),
  KEY `idx_users_role` (`role`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- -----------------------------------------------------------------------------
-- 2. Tabel categories (Master Kategori Barang)
-- -----------------------------------------------------------------------------
CREATE TABLE `categories` (
  `id` INT UNSIGNED NOT NULL AUTO_INCREMENT,
  `name` VARCHAR(100) NOT NULL,
  `description` VARCHAR(255) NULL DEFAULT NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_categories_name` (`name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- -----------------------------------------------------------------------------
-- 3. Tabel suppliers (Master Supplier)
-- -----------------------------------------------------------------------------
CREATE TABLE `suppliers` (
  `id` INT UNSIGNED NOT NULL AUTO_INCREMENT,
  `code` VARCHAR(30) NOT NULL,
  `name` VARCHAR(120) NOT NULL,
  `phone` VARCHAR(30) NULL DEFAULT NULL,
  `email` VARCHAR(100) NULL DEFAULT NULL,
  `address` TEXT NULL DEFAULT NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_suppliers_code` (`code`),
  KEY `idx_suppliers_name` (`name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- -----------------------------------------------------------------------------
-- 4. Tabel products (Master Barang)
-- -----------------------------------------------------------------------------
CREATE TABLE `products` (
  `id` INT UNSIGNED NOT NULL AUTO_INCREMENT,
  `sku` VARCHAR(40) NOT NULL,
  `name` VARCHAR(150) NOT NULL,
  `category_id` INT UNSIGNED NOT NULL,
  `supplier_id` INT UNSIGNED NULL DEFAULT NULL,
  `unit` VARCHAR(30) NOT NULL DEFAULT 'Pcs',
  `purchase_price` DECIMAL(15, 2) NOT NULL DEFAULT 0.00,
  `selling_price` DECIMAL(15, 2) NOT NULL DEFAULT 0.00,
  `stock` INT NOT NULL DEFAULT 0,
  `min_stock` INT NOT NULL DEFAULT 5,
  `location` VARCHAR(60) NULL DEFAULT NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_products_sku` (`sku`),
  KEY `idx_products_name` (`name`),
  KEY `idx_products_category` (`category_id`),
  KEY `idx_products_supplier` (`supplier_id`),
  CONSTRAINT `fk_products_category`
    FOREIGN KEY (`category_id`) REFERENCES `categories` (`id`)
    ON UPDATE CASCADE ON DELETE RESTRICT,
  CONSTRAINT `fk_products_supplier`
    FOREIGN KEY (`supplier_id`) REFERENCES `suppliers` (`id`)
    ON UPDATE CASCADE ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- -----------------------------------------------------------------------------
-- 5. Tabel inbound_transactions & inbound_details (Pembelian / Kulaan)
-- -----------------------------------------------------------------------------
CREATE TABLE `inbound_transactions` (
  `id` INT UNSIGNED NOT NULL AUTO_INCREMENT,
  `reference_no` VARCHAR(50) NOT NULL,
  `transaction_date` DATE NOT NULL,
  `supplier_id` INT UNSIGNED NOT NULL,
  `user_id` INT UNSIGNED NOT NULL,
  `total_items` INT NOT NULL DEFAULT 0,
  `total_amount` DECIMAL(15, 2) NOT NULL DEFAULT 0.00,
  `notes` TEXT NULL DEFAULT NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_inbound_reference` (`reference_no`),
  KEY `idx_inbound_date` (`transaction_date`),
  KEY `idx_inbound_supplier` (`supplier_id`),
  KEY `idx_inbound_user` (`user_id`),
  CONSTRAINT `fk_inbound_supplier`
    FOREIGN KEY (`supplier_id`) REFERENCES `suppliers` (`id`)
    ON UPDATE CASCADE ON DELETE RESTRICT,
  CONSTRAINT `fk_inbound_user`
    FOREIGN KEY (`user_id`) REFERENCES `users` (`id`)
    ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `inbound_details` (
  `id` INT UNSIGNED NOT NULL AUTO_INCREMENT,
  `inbound_id` INT UNSIGNED NOT NULL,
  `product_id` INT UNSIGNED NOT NULL,
  `qty` INT NOT NULL,
  `unit_cost` DECIMAL(15, 2) NOT NULL DEFAULT 0.00,
  `subtotal` DECIMAL(15, 2) NOT NULL DEFAULT 0.00,
  PRIMARY KEY (`id`),
  KEY `idx_inbound_detail_tx` (`inbound_id`),
  KEY `idx_inbound_detail_product` (`product_id`),
  CONSTRAINT `fk_inbound_detail_tx`
    FOREIGN KEY (`inbound_id`) REFERENCES `inbound_transactions` (`id`)
    ON UPDATE CASCADE ON DELETE CASCADE,
  CONSTRAINT `fk_inbound_detail_product`
    FOREIGN KEY (`product_id`) REFERENCES `products` (`id`)
    ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- -----------------------------------------------------------------------------
-- 6. Tabel outbound_transactions & outbound_details (Barang Keluar)
-- -----------------------------------------------------------------------------
CREATE TABLE `outbound_transactions` (
  `id` INT UNSIGNED NOT NULL AUTO_INCREMENT,
  `reference_no` VARCHAR(50) NOT NULL,
  `transaction_date` DATE NOT NULL,
  `destination` VARCHAR(150) NOT NULL,
  `user_id` INT UNSIGNED NOT NULL,
  `total_items` INT NOT NULL DEFAULT 0,
  `total_amount` DECIMAL(15, 2) NOT NULL DEFAULT 0.00,
  `notes` TEXT NULL DEFAULT NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_outbound_reference` (`reference_no`),
  KEY `idx_outbound_date` (`transaction_date`),
  KEY `idx_outbound_user` (`user_id`),
  CONSTRAINT `fk_outbound_user`
    FOREIGN KEY (`user_id`) REFERENCES `users` (`id`)
    ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `outbound_details` (
  `id` INT UNSIGNED NOT NULL AUTO_INCREMENT,
  `outbound_id` INT UNSIGNED NOT NULL,
  `product_id` INT UNSIGNED NOT NULL,
  `qty` INT NOT NULL,
  `unit_price` DECIMAL(15, 2) NOT NULL DEFAULT 0.00,
  `subtotal` DECIMAL(15, 2) NOT NULL DEFAULT 0.00,
  PRIMARY KEY (`id`),
  KEY `idx_outbound_detail_tx` (`outbound_id`),
  KEY `idx_outbound_detail_product` (`product_id`),
  CONSTRAINT `fk_outbound_detail_tx`
    FOREIGN KEY (`outbound_id`) REFERENCES `outbound_transactions` (`id`)
    ON UPDATE CASCADE ON DELETE CASCADE,
  CONSTRAINT `fk_outbound_detail_product`
    FOREIGN KEY (`product_id`) REFERENCES `products` (`id`)
    ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- -----------------------------------------------------------------------------
-- 7. Tabel stock_opnames (Penyesuaian & Audit Fisik Stok)
-- -----------------------------------------------------------------------------
CREATE TABLE `stock_opnames` (
  `id` INT UNSIGNED NOT NULL AUTO_INCREMENT,
  `opname_no` VARCHAR(50) NOT NULL,
  `opname_date` DATE NOT NULL,
  `product_id` INT UNSIGNED NOT NULL,
  `user_id` INT UNSIGNED NOT NULL,
  `system_stock` INT NOT NULL,
  `physical_stock` INT NOT NULL,
  `discrepancy` INT NOT NULL,
  `reason` ENUM('Tidak Ada', 'Barang Hilang', 'Barang Rusak', 'Barang Expired') NOT NULL DEFAULT 'Tidak Ada',
  `notes` TEXT NULL DEFAULT NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_opname_no` (`opname_no`),
  KEY `idx_opname_date` (`opname_date`),
  KEY `idx_opname_product` (`product_id`),
  KEY `idx_opname_user` (`user_id`),
  CONSTRAINT `fk_opname_product`
    FOREIGN KEY (`product_id`) REFERENCES `products` (`id`)
    ON UPDATE CASCADE ON DELETE RESTRICT,
  CONSTRAINT `fk_opname_user`
    FOREIGN KEY (`user_id`) REFERENCES `users` (`id`)
    ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- -----------------------------------------------------------------------------
-- 8. Tabel stock_movements (Kartu Stok / Mutasi Masuk, Keluar, & Opname)
-- -----------------------------------------------------------------------------
CREATE TABLE `stock_movements` (
  `id` INT UNSIGNED NOT NULL AUTO_INCREMENT,
  `product_id` INT UNSIGNED NOT NULL,
  `user_id` INT UNSIGNED NOT NULL,
  `movement_type` ENUM('IN', 'OUT', 'OPNAME_ADJUST') NOT NULL,
  `qty_change` INT NOT NULL,
  `stock_before` INT NOT NULL,
  `stock_after` INT NOT NULL,
  `reference_type` VARCHAR(40) NOT NULL,
  `reference_id` INT UNSIGNED NOT NULL,
  `reference_no` VARCHAR(50) NOT NULL,
  `notes` VARCHAR(255) NULL DEFAULT NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_movement_product` (`product_id`),
  KEY `idx_movement_type` (`movement_type`),
  KEY `idx_movement_created` (`created_at`),
  CONSTRAINT `fk_movement_product`
    FOREIGN KEY (`product_id`) REFERENCES `products` (`id`)
    ON UPDATE CASCADE ON DELETE RESTRICT,
  CONSTRAINT `fk_movement_user`
    FOREIGN KEY (`user_id`) REFERENCES `users` (`id`)
    ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- -----------------------------------------------------------------------------
-- 9. Tabel activity_logs (Audit Trail Aktivitas Pengguna)
-- -----------------------------------------------------------------------------
CREATE TABLE `activity_logs` (
  `id` INT UNSIGNED NOT NULL AUTO_INCREMENT,
  `user_id` INT UNSIGNED NULL DEFAULT NULL,
  `username` VARCHAR(50) NOT NULL,
  `role` VARCHAR(40) NOT NULL,
  `action` VARCHAR(80) NOT NULL,
  `module` VARCHAR(60) NOT NULL,
  `target_id` VARCHAR(60) NULL DEFAULT NULL,
  `description` TEXT NOT NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_log_user` (`user_id`),
  KEY `idx_log_module` (`module`),
  KEY `idx_log_created` (`created_at`),
  CONSTRAINT `fk_log_user`
    FOREIGN KEY (`user_id`) REFERENCES `users` (`id`)
    ON UPDATE CASCADE ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =============================================================================
-- SEED DATA AWAL
-- Akun default (Password masing-masing):
--   admin   -> admin123   (Role: Admin)
--   staf    -> staf123    (Role: Staf Gudang)
--   manajer -> manajer123 (Role: Manajer Gudang)
-- =============================================================================

INSERT INTO `users` (`id`, `full_name`, `username`, `password_hash`, `role`, `is_active`) VALUES
(1, 'Administrator Sistem', 'admin', 'pbkdf2_sha256$100000$3ce1069c9ff55dd39f532a4b66857b78$38a1ccd77e3eadff6e857242bbbe1392982acc71baca7531ba39c475a3ff0bc6', 'Admin', 1),
(2, 'Budi Santoso (Staf Gudang)', 'staf', 'pbkdf2_sha256$100000$1808aa949ba151a76c98c7560bd3b7b3$547968eaaec1f9bde38fa386319513944314dbf082664524df905a4dcfd66dea', 'Staf Gudang', 1),
(3, 'Siti Rahmawati (Manajer Gudang)', 'manajer', 'pbkdf2_sha256$100000$73be9f72d29591783de3d765e1386850$ca79ba6cffcd47459db1c5ce8ed239c76317cbbe74dc5b64af6dde6a0f852de6', 'Manajer Gudang', 1);

INSERT INTO `categories` (`id`, `name`, `description`) VALUES
(1, 'Elektronik & Komponen', 'Perangkat elektronik, kabel, dan komponen pendukung'),
(2, 'Alat Tulis Kantor', 'Perlengkapan administrasi, kertas, dan alat tulis'),
(3, 'Kemasan & Logistik', 'Kardus packing, lakban, bubble wrap, dan palet'),
(4, 'Bahan Baku Produksi', 'Material mentah dan bahan penunjang operasional');

INSERT INTO `suppliers` (`id`, `code`, `name`, `phone`, `email`, `address`) VALUES
(1, 'SUP-001', 'PT Sumber Makmur Jaya', '021-5550101', 'sales@sumbermakmur.co.id', 'Jl. Industri Raya No. 12, Jakarta'),
(2, 'SUP-002', 'CV Nusantara Stationery', '031-7788990', 'order@nusantarastationery.id', 'Jl. Ahmad Yani No. 88, Surabaya'),
(3, 'SUP-003', 'PT Kemasindo Prima', '022-4231100', 'cs@kemasindoprima.com', 'Kawasan Industri Cimahi Kav. 5, Bandung'),
(4, 'SUP-004', 'UD Sentosa Teknik', '0341-445566', 'info@sentosateknik.id', 'Jl. Soekarno Hatta No. 45, Malang');

INSERT INTO `products` (`id`, `sku`, `name`, `category_id`, `supplier_id`, `unit`, `purchase_price`, `selling_price`, `stock`, `min_stock`, `location`) VALUES
(1, 'BRG-001', 'Barcode Scanner Wireless 2D', 1, 1, 'Unit', 450000.00, 620000.00, 18, 5, 'Rak A-01'),
(2, 'BRG-002', 'Kertas Thermal Label 100x150mm', 3, 3, 'Roll', 28000.00, 42000.00, 45, 15, 'Rak C-02'),
(3, 'BRG-003', 'Kardus Packing 30x20x15 cm', 3, 3, 'Pcs', 4500.00, 7500.00, 120, 40, 'Rak C-05'),
(4, 'BRG-004', 'Lakban Bening 48mm x 90y', 3, 3, 'Roll', 9500.00, 14000.00, 8, 20, 'Rak C-01'),
(5, 'BRG-005', 'Kertas HVS A4 80gsm (Rim)', 2, 2, 'Rim', 46000.00, 58000.00, 32, 10, 'Rak B-03'),
(6, 'BRG-006', 'Tinta Printer Thermal Ribbon', 1, 1, 'Roll', 65000.00, 90000.00, 4, 8, 'Rak A-04'),
(7, 'BRG-007', 'Sarung Tangan Safety Gudang', 4, 4, 'Pasang', 18000.00, 27000.00, 25, 10, 'Rak D-01'),
(8, 'BRG-008', 'Spidol Permanen Hitam (Box 12)', 2, 2, 'Box', 72000.00, 96000.00, 14, 5, 'Rak B-01');

-- Contoh transaksi inbound awal
INSERT INTO `inbound_transactions` (`id`, `reference_no`, `transaction_date`, `supplier_id`, `user_id`, `total_items`, `total_amount`, `notes`) VALUES
(1, 'IN-20261201-001', DATE_SUB(CURDATE(), INTERVAL 4 DAY), 1, 2, 10, 4500000.00, 'Restock awal scanner gudang'),
(2, 'IN-20261202-001', DATE_SUB(CURDATE(), INTERVAL 3 DAY), 3, 2, 80, 360000.00, 'Pengadaan kardus packing bulanan');

INSERT INTO `inbound_details` (`inbound_id`, `product_id`, `qty`, `unit_cost`, `subtotal`) VALUES
(1, 1, 10, 450000.00, 4500000.00),
(2, 3, 80, 4500.00, 360000.00);

-- Contoh transaksi outbound awal
INSERT INTO `outbound_transactions` (`id`, `reference_no`, `transaction_date`, `destination`, `user_id`, `total_items`, `total_amount`, `notes`) VALUES
(1, 'OUT-20261203-001', DATE_SUB(CURDATE(), INTERVAL 2 DAY), 'Cabang Surabaya Timur', 2, 12, 536000.00, 'Pengiriman stok cabang rutin');

INSERT INTO `outbound_details` (`outbound_id`, `product_id`, `qty`, `unit_price`, `subtotal`) VALUES
(1, 2, 10, 42000.00, 420000.00),
(1, 5, 2, 58000.00, 116000.00);

-- Contoh stok opname awal
INSERT INTO `stock_opnames` (`id`, `opname_no`, `opname_date`, `product_id`, `user_id`, `system_stock`, `physical_stock`, `discrepancy`, `reason`, `notes`) VALUES
(1, 'OPN-20261204-001', DATE_SUB(CURDATE(), INTERVAL 1 DAY), 4, 2, 10, 8, -2, 'Barang Rusak', '2 roll lakban rusak terkena lembab');

-- Contoh riwayat mutasi stok awal
INSERT INTO `stock_movements` (`product_id`, `user_id`, `movement_type`, `qty_change`, `stock_before`, `stock_after`, `reference_type`, `reference_id`, `reference_no`, `notes`) VALUES
(1, 2, 'IN', 10, 8, 18, 'INBOUND', 1, 'IN-20261201-001', 'Barang masuk dari PT Sumber Makmur Jaya'),
(3, 2, 'IN', 80, 40, 120, 'INBOUND', 2, 'IN-20261202-001', 'Barang masuk dari PT Kemasindo Prima'),
(2, 2, 'OUT', -10, 55, 45, 'OUTBOUND', 1, 'OUT-20261203-001', 'Keluar ke Cabang Surabaya Timur'),
(5, 2, 'OUT', -2, 34, 32, 'OUTBOUND', 1, 'OUT-20261203-001', 'Keluar ke Cabang Surabaya Timur'),
(4, 2, 'OPNAME_ADJUST', -2, 10, 8, 'OPNAME', 1, 'OPN-20261204-001', 'Penyesuaian opname: Barang Rusak');

-- Contoh log aktivitas awal
INSERT INTO `activity_logs` (`user_id`, `username`, `role`, `action`, `module`, `target_id`, `description`) VALUES
(1, 'admin', 'Admin', 'SEED_INIT', 'System', '1', 'Inisialisasi database dan akun default sistem Manajemen Stok Gudang'),
(2, 'staf', 'Staf Gudang', 'CREATE_INBOUND', 'Inbound', 'IN-20261201-001', 'Mencatat pembelian masuk 10 unit Barcode Scanner Wireless 2D'),
(2, 'staf', 'Staf Gudang', 'CREATE_OUTBOUND', 'Outbound', 'OUT-20261203-001', 'Mencatat barang keluar ke Cabang Surabaya Timur'),
(2, 'staf', 'Staf Gudang', 'CREATE_OPNAME', 'StockOpname', 'OPN-20261204-001', 'Stok opname Lakban Bening: sistem 10, fisik 8, selisih -2 (Barang Rusak)');
