-- Chạy script này trong MySQL Workbench trước khi chạy `python manage.py migrate`
CREATE DATABASE IF NOT EXISTS gradeportal_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE gradeportal_db;

-- (Tùy chọn) Tạo user riêng cho dự án nếu không dùng root:
-- CREATE USER IF NOT EXISTS 'gradeportal_user'@'localhost' IDENTIFIED BY 'GradePortal@2026';
-- GRANT ALL PRIVILEGES ON gradeportal_db.* TO 'gradeportal_user'@'localhost';
-- FLUSH PRIVILEGES;
