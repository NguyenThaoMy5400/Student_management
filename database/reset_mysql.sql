-- Chạy script này trong MySQL Workbench nếu database gradeportal_db bị lệch cột/bảng từ phiên bản cũ
-- (Cảnh báo: thao tác này xóa dữ liệu cũ trong gradeportal_db để tạo lại schema sạch hoàn toàn)
DROP DATABASE IF EXISTS gradeportal_db;

CREATE DATABASE gradeportal_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE gradeportal_db;
