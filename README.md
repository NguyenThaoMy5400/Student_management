# GradePortal — Hệ thống Quản lý Sinh viên & Bảng điểm (Django + MySQL + REST API)

Dự án được xây dựng theo cấu trúc chuẩn của **Django + Django REST Framework (DRF)** kết nối **MySQL Server 8.0 / MySQL Workbench**, hỗ trợ đầy đủ **3 nhóm người dùng (Admin, Giảng viên - Lecturer, Sinh viên - Student)** cùng các REST API tại `/api/v1/...`.

---

## 1. Cấu trúc thư mục chuẩn của dự án

```text
d:\ckpython2\
├── manage.py
├── requirements.txt
├── .env.example
├── .env
├── database/
│   └── init_mysql.sql               # Script tạo database trên MySQL Workbench
├── config/                          # Cấu hình lõi Django (settings, urls, wsgi/asgi)
│   ├── __init__.py                  # Tích hợp PyMySQL kết nối MySQL 8
│   ├── settings.py
│   └── urls.py
├── apps/
│   ├── accounts/                    # Đăng nhập, Tài khoản, Phân quyền ADMIN / LECTURER / STUDENT
│   ├── academics/                   # Ngành học, Hồ sơ SV, Hồ sơ GV, Môn học & Phân công GV, Học viên
│   ├── grading/                     # Quy tắc điểm (30/70), Nhập điểm (Admin & GV), Khóa/mở bảng điểm
│   └── reports/                     # Dashboard, Báo cáo, Thống kê lớp học & Xuất Excel / PDF
├── core/
│   └── management/commands/
│       └── seed_data.py             # Lệnh tạo dữ liệu mẫu ban đầu
├── templates/                       # Giao diện HTML cho Admin, Lecturer & Student Portal
└── static/                          # CSS và JS gọi REST API (fetch)
```

---

## 2. Hướng dẫn cài đặt & chạy dự án từng bước (cho người mới)

### Bước 1: Kiểm tra / Cài đặt Python (nếu máy chưa có)
Mở PowerShell tại `d:\ckpython2` kiểm tra:
```powershell
python --version
```
Nếu chưa cài Python hoặc báo lỗi Windows Store, tải **Python 3.12 hoặc 3.13** tại https://www.python.org/downloads/ (khi cài nhớ tick chọn **"Add python.exe to PATH"**).

### Bước 2: Tạo môi trường ảo (Virtual Environment) và cài thư viện
Mở PowerShell trong thư mục `d:\ckpython2`:
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```
> Nếu PowerShell báo lỗi không cho chạy script `Activate.ps1`, chạy lệnh này trước rồi kích hoạt lại:
> `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`

### Bước 3: Tạo Database trong MySQL Workbench
1. Mở **MySQL Workbench**, kết nối vào Local instance MySQL80 (tài khoản `root`).
2. Mở file [database/init_mysql.sql](database/init_mysql.sql) (hoặc copy câu lệnh dưới đây vào tab Query và bấm biểu tượng tia sét ⚡ **Execute**):
```sql
CREATE DATABASE IF NOT EXISTS gradeportal_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;
```
Nếu mật khẩu có ký tự đặc biệt (như #, @, khoảng trắng...), hãy bọc trong dấu ngoặc kép:
```
DB_PASSWORD="mat_khau_cua_ban"
```
3. Mở file `.env` trong `d:\ckpython2\.env` và điền mật khẩu MySQL `root` của bạn vào `DB_PASSWORD`:
```env
DB_ENGINE=mysql
DB_NAME=gradeportal_db
DB_USER=root
DB_PASSWORD=mat_khau_mysql_cua_ban
DB_HOST=127.0.0.1
DB_PORT=3306
```

### Bước 4: Tạo bảng dữ liệu (Migrate) & Nạp dữ liệu mẫu (Seed)
```powershell
python manage.py makemigrations accounts academics grading
python manage.py migrate
python manage.py seed_data
```
Sau bước này, bạn có thể quay lại **MySQL Workbench** → nhấn Refresh ở mục Schemas để thấy toàn bộ các bảng (`accounts_user`, `academics_major`, `academics_lecturer_profile`, `academics_student_profile`, `academics_subject`, `academics_enrollment`, `grading_rule`, `grading_grade`) đã được tạo!

### Bước 5: Chạy server Django
```powershell
python manage.py runserver
```
Mở trình duyệt truy cập: **http://127.0.0.1:8000/**

---

## 3. Tài khoản đăng nhập mẫu (sau khi chạy `seed_data`)

- **Quản trị viên (Admin):**
  - Tài khoản: `admin`
  - Mật khẩu: `Admin@123`
- **Giảng viên (Lecturer):**
  - Tài khoản: `GV001` (hoặc `GV002`, `GV003`)
  - Mật khẩu: `Lecturer@123`
- **Sinh viên (Student):**
  - Tài khoản: `SV240105` (hoặc `SV220101` .. `SV220107`)
  - Mật khẩu: `Student@123`

---

## 4. Danh sách REST API (`/api/v1/...`)

Giao diện web gọi trực tiếp các API sau qua `fetch()` (`static/js/api.js`), bạn cũng có thể truy cập trực tiếp bằng trình duyệt hoặc Postman:

- **Tài khoản & Xác thực (`/api/v1/accounts/`)**:
  - `POST /api/v1/accounts/login/` — Đăng nhập & kiểm tra trạng thái hoạt động
  - `POST /api/v1/accounts/logout/` — Đăng xuất
  - `GET /api/v1/accounts/me/` — Thông tin user hiện tại
  - `POST /api/v1/accounts/me/change-password/` — Đổi mật khẩu
  - `GET, POST /api/v1/accounts/` — Danh sách & Tạo tài khoản (Admin)
  - `PATCH, DELETE /api/v1/accounts/<id>/` — Sửa / Xóa tài khoản (Admin)
  - `POST /api/v1/accounts/<id>/toggle-status/` — Khóa / Mở khóa tài khoản
  - `POST /api/v1/accounts/<id>/reset-password/` — Đặt lại mật khẩu
- **Đào tạo (`/api/v1/academics/`)**:
  - `GET, POST /api/v1/academics/majors/` — Quản lý ngành học / bộ môn
  - `GET, POST /api/v1/academics/students/` — Quản lý hồ sơ sinh viên
  - `GET, PATCH, DELETE /api/v1/academics/students/<id>/` — Tự động vô hiệu hóa/lưu trữ nếu SV đã có học tập/điểm số
  - `GET, POST /api/v1/academics/lecturers/` — Quản lý hồ sơ giảng viên (Admin)
  - `GET, PATCH, DELETE /api/v1/academics/lecturers/<id>/` — Tự động vô hiệu hóa/lưu trữ nếu GV đã có phân công hoặc lịch sử điểm
  - `GET, POST /api/v1/academics/subjects/` — Quản lý môn học & gán giảng viên phụ trách
  - `POST /api/v1/academics/subjects/<id>/assign-lecturer/` — Phân công giảng viên cho môn học
  - `GET /api/v1/academics/subjects/<id>/roster/` — Danh sách học viên của môn
  - `POST /api/v1/academics/subjects/<id>/roster/add/` — Thêm sinh viên vào môn
  - `DELETE /api/v1/academics/subjects/<id>/roster/remove/<student_id>/` — Xóa sinh viên khỏi môn
  - `GET, PATCH /api/v1/academics/me/profile/` — Sinh viên xem & cập nhật email/SĐT
  - `GET /api/v1/academics/me/curriculum-results/` — Sinh viên xem toàn bộ môn học theo ngành kèm điểm
  - `GET, PATCH /api/v1/academics/lecturer/me/profile/` — Giảng viên xem & cập nhật email/SĐT
  - `GET /api/v1/academics/lecturer/me/subjects/` — Giảng viên xem danh sách môn học được phân công
  - `GET /api/v1/academics/lecturer/subjects/<id>/roster/` — Giảng viên xem & tìm kiếm SV trong lớp được phân công
- **Chấm điểm & Quy tắc (`/api/v1/grading/`)**:
  - `GET, PUT /api/v1/grading/rules/` — Xem / cấu hình quy tắc 30/70, làm tròn, ngưỡng qua môn, thang điểm chữ/hệ 4 (Admin)
  - `GET, POST /api/v1/grading/subjects/<subject_id>/scores/` — Admin hoặc Giảng viên phụ trách môn xem & lưu điểm quá trình/thi
  - `POST /api/v1/grading/subjects/<subject_id>/toggle-lock/` — Khóa / Mở khóa bảng điểm (Admin)
- **Dashboard & Báo cáo (`/api/v1/reports/`)**:
  - `GET /api/v1/reports/dashboard/` — Chỉ số tổng quan Dashboard (Admin)
  - `GET /api/v1/reports/summary/?subject_id=&student_id=` — Thống kê điểm trung bình & tỷ lệ đạt/trượt (Admin)
  - `GET /api/v1/reports/export/excel/` & `/api/v1/reports/export/pdf/` — Xuất báo cáo Excel / PDF (Admin)
  - `GET /api/v1/reports/lecturer/subjects/<subject_id>/stats/` — Thống kê lớp học & phổ điểm cho Giảng viên phụ trách
  - `GET /api/v1/reports/lecturer/subjects/<subject_id>/export/excel/?mode=scores|roster` — Giảng viên xuất bảng điểm hoặc danh sách SV ra Excel
  - `GET /api/v1/reports/lecturer/subjects/<subject_id>/export/pdf/?mode=scores|roster` — Giảng viên xuất bảng điểm hoặc danh sách SV ra PDF
