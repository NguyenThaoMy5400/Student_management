# Tài Liệu Hướng Dẫn Xây Dựng Ứng Dụng Quản Lý & Nhập Điểm Thi Sinh Viên (Step-by-Step)

**Công nghệ sử dụng:** Python 3.10+, Django 5 (`Django>=5.0,<6.0`, mô hình MVT), MySQL 8.0 (`mysqlclient`), Bootstrap 5, `openpyxl`, FastAPI + `uvicorn` + `pymysql` + `requests`, PyInstaller + `waitress` + `whitenoise` + Inno Setup.

---

## 1. Giới thiệu và phạm vi hệ thống

Ứng dụng web chạy cục bộ (hoặc mạng nội bộ) cho phép quản lý danh mục đào tạo và nhập/thống kê điểm thi sinh viên với 2 vai trò:

| Chức năng | Admin | Sinh viên |
| :--- | :---: | :---: |
| Đăng nhập / Đăng xuất (PBKDF2) | ✔ | ✔ |
| Quản lý tài khoản (`/admin/`) | ✔ | ✘ |
| CRUD Lớp học, Môn học, Sinh viên | ✔ | ✘ |
| Tìm kiếm sinh viên (mã, tên, lớp) | ✔ | ✘ |
| Nhập / sửa điểm thi theo lớp & môn | ✔ | ✘ |
| Thống kê điểm thi & gọi API FastAPI | ✔ | ✘ |
| Xuất báo cáo bảng điểm Excel (`.xlsx`) | ✔ | ✘ |
| Xem bảng điểm cá nhân | ✘ | ✔ (chỉ điểm của mình) |

### Quy tắc nghiệp vụ
- Mã lớp, mã môn học, mã sinh viên là **duy nhất**.
- Điểm quá trình và điểm thi nằm trong khoảng **0 – 10**.
- $\text{Điểm tổng kết} = \text{Điểm quá trình} \times 40\% + \text{Điểm thi} \times 60\%$.
- Điểm tổng kết $\ge 4.0$ là **Đạt**, ngược lại là **Trượt**.
- Xếp loại học lực: **Giỏi** ($\ge 8.5$), **Khá** ($\ge 7.0$), **Trung bình** ($\ge 5.5$), **Yếu** ($\ge 4.0$), **Kém** ($< 4.0$).
- Mỗi sinh viên chỉ có tối đa 1 dòng điểm cho mỗi môn (`UniqueConstraint(student, subject)`).
- Không cho phép xóa lớp nếu lớp vẫn còn sinh viên (`on_delete=models.PROTECT`).

---

## 2. Cấu trúc thư mục dự án

```text
QLDiemSV/
├── manage.py
├── config.ini                  # Cấu hình MySQL & API dùng chung cho Django + FastAPI
├── requirements.txt
├── run_server.py               # Điểm vào khi đóng gói EXE (Waitress + mở trình duyệt)
├── build_exe.ps1               # Script đóng gói PyInstaller
├── qldiem/
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── accounts/                   # User tùy biến (role), Mixin phân quyền, trang chủ, seed_sample
├── catalog/                    # CRUD Lớp, Môn học, Sinh viên + Tìm kiếm
├── scores/                     # Nhập điểm, Điểm cá nhân, Thống kê, Xuất Excel, Tests
├── api/
│   └── main.py                 # Dịch vụ FastAPI cung cấp API thống kê (/api/stats/{subject_id})
├── templates/                  # Giao diện Bootstrap 5
├── static/css/style.css
└── installer/
    ├── config.ini
    └── setup.iss               # Script Inno Setup tạo Setup_QLDiemSV.exe
```

---

## 3. Phân tích & Thiết kế Cơ sở dữ liệu (ERD & Data Dictionary)

### 3.1. Sơ đồ Thực thể Liên kết (ERD)
Hình ảnh sơ đồ ERD 6 bảng đầy đủ được lưu tại [erd_qldiem.png](file:///d:/University/Lap%20trinh%20ung%20dung%20voi%20python/My%20project/QLDiemSV/erd_qldiem.png):

```mermaid
erDiagram
    ACCOUNTS_USER {
        bigint id PK
        varchar(150) username UK
        varchar(128) password
        varchar(150) first_name
        varchar(254) email
        varchar(10) role
        tinyint is_superuser
        tinyint is_active
    }
    DEPARTMENTS {
        bigint id PK
        varchar(20) dept_code UK
        varchar(100) dept_name
    }
    SUBJECTS {
        bigint id PK
        varchar(20) subject_code UK
        varchar(100) subject_name
        smallint credits
        bigint department_id FK
    }
    CLASSES {
        bigint id PK
        varchar(30) class_code UK
        varchar(100) class_name
        bigint subject_id FK
    }
    STUDENTS {
        bigint id PK
        varchar(20) student_code UK
        varchar(100) full_name
        date birth_date
        varchar(5) gender
        varchar(254) email
        bigint department_id FK
        bigint user_id FK,UK
    }
    SCORES {
        bigint id PK
        bigint student_id FK
        bigint classroom_id FK
        decimal(4_2) process_score
        decimal(4_2) exam_score
    }

    ACCOUNTS_USER ||--o| STUDENTS : "user_id (1 : 0..1, SET NULL)"
    DEPARTMENTS ||--o{ STUDENTS : "department_id (1 : 0..N, PROTECT)"
    DEPARTMENTS ||--o{ SUBJECTS : "department_id (1 : 0..N, PROTECT)"
    SUBJECTS ||--o{ CLASSES : "subject_id (1 : 0..N, PROTECT)"
    STUDENTS ||--o{ SCORES : "student_id (1 : 0..N, CASCADE)"
    CLASSES ||--o{ SCORES : "classroom_id (1 : 0..N, CASCADE)"
```

### 3.2. Phân tích chặt chẽ mối quan hệ & Toàn vẹn tham chiếu
1. **`accounts_user` (1) — (0..1) `students` (`ON DELETE SET NULL`)**:
   - Tài khoản Admin không gắn với hồ sơ sinh viên; sinh viên có thể được nhập hồ sơ trước khi cấp tài khoản đăng nhập nên `students.user_id` cho phép `NULL` và có ràng buộc `UNIQUE`.
   - Khi xóa tài khoản đăng nhập, quy tắc `SET NULL` giúp bảo toàn hồ sơ sinh viên và lịch sử điểm thi.
2. **`departments` (1) — (0..N) `students` (`ON DELETE PROTECT`)**:
   - Mỗi sinh viên bắt buộc thuộc về một khoa (`department_id NOT NULL`). Không cho phép xóa khoa khi còn sinh viên.
3. **`departments` (1) — (0..N) `subjects` (`ON DELETE PROTECT`)**:
   - Mỗi khoa có danh sách và số lượng môn học (học phần) riêng; Admin có quyền thêm, sửa, xóa môn học của từng khoa.
4. **`subjects` (1) — (0..N) `classes` (`ON DELETE PROTECT` & Quy tắc mã lớp)**:
   - Một học phần mở nhiều lớp học phần; mã lớp bắt buộc gắn với mã học phần theo dạng `^<subject_code>\.\d+$` (ví dụ: học phần `IT333` mở các lớp `IT333.1`, `IT333.2`, `IT333.3`,...).
5. **`students` (1) — (0..N) `scores` và `classes` (1) — (0..N) `scores` (`ON DELETE CASCADE`)**:
   - Ràng buộc `UNIQUE(student_id, classroom_id)` (`uq_student_classroom`) đảm bảo mỗi sinh viên chỉ có tối đa 1 dòng điểm cho mỗi lớp học phần.
6. **Ràng buộc liên bảng Khoa – Sinh viên – Môn học**:
   - Sinh viên thuộc khoa nào chỉ được phép học và nhận điểm ở các lớp học phần thuộc danh sách môn của khoa đó (`student.department_id == classroom.subject.department_id`), được kiểm soát cả ở `Score.clean()` và `ScoreEntry`.
7. **Chuẩn hóa 3NF**:
   - Không lưu trùng `subject_id` hay `department_id` trong `scores` (đã xác định qua `classroom_id`), và không lưu `final_score` hay `grade` (thuộc tính suy diễn `QT * 0.4 + Thi * 0.6`).

---

## 4. Hướng dẫn xây dựng từng bước (Step-by-Step)

### Bước 0. Chuẩn bị môi trường và khởi tạo project
1. Cài đặt **Python 3.10+** (tích chọn *Add Python to PATH*), **MySQL Server 8** và **MySQL Workbench**.
2. Tạo thư mục dự án, môi trường ảo và cài đặt các thư viện cần thiết:
   ```powershell
   mkdir QLDiemSV
   cd QLDiemSV
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ```
3. Khởi tạo project Django và 3 ứng dụng con (`accounts`, `catalog`, `scores`):
   ```powershell
   django-admin startproject qldiem .
   python manage.py startapp accounts
   python manage.py startapp catalog
   python manage.py startapp scores
   ```

---

### Bước 1. Tạo CSDL MySQL và cấu hình `settings.py`
1. Mở **MySQL Workbench**, chạy lệnh tạo database rỗng:
   ```sql
   CREATE DATABASE qldiem CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   ```
2. Tạo file `config.ini` ở thư mục gốc `QLDiemSV/` để lưu thông tin kết nối MySQL (giúp sau này khi đóng gói `.exe`, người dùng chỉ cần sửa `config.ini` mà không cần sửa code):
   ```ini
   [database]
   host = 127.0.0.1
   port = 3306
   name = qldiem
   user = root
   password = matkhau_cua_ban
   ```
3. Trong `qldiem/settings.py`:
   - Khai báo `INSTALLED_APPS` gồm `'accounts'`, `'catalog'`, `'scores'`.
   - Đặt `AUTH_USER_MODEL = 'accounts.User'` **trước lần migrate đầu tiên**.
   - Đọc `config.ini` bằng `configparser` để cấu hình `DATABASES['default']` với engine `django.db.backends.mysql`.
   - Thiết lập `LANGUAGE_CODE = 'vi'`, `TIME_ZONE = 'Asia/Ho_Chi_Minh'`, `LOGIN_URL = 'login'`, `LOGIN_REDIRECT_URL = 'home'`, `LOGOUT_REDIRECT_URL = 'login'`.

---

### Bước 2. Xây dựng Models, Migrate và Trang quản trị
1. **`accounts/models.py`**: Kế thừa `AbstractUser`, thêm trường `role` (`admin` / `student`) cùng 2 property `is_admin_role` và `is_student_role`.
2. **`catalog/models.py`**:
   - `ClassRoom` (`db_table = 'classes'`): `class_code` (unique), `class_name`.
   - `Subject` (`db_table = 'subjects'`): `subject_code` (unique), `subject_name`, `credits`.
   - `Student` (`db_table = 'students'`): `student_code` (unique), `full_name`, `birth_date`, `gender`, `email`, `classroom` (`ForeignKey` với `on_delete=models.PROTECT`), `user` (`OneToOneField` tới `AUTH_USER_MODEL`).
3. **`scores/models.py`**:
   - `Score` (`db_table = 'scores'`): `student`, `subject`, `process_score`, `exam_score` (validator 0–10), ràng buộc `UniqueConstraint(fields=['student', 'subject'], name='uq_student_subject')`.
4. Đăng ký các model vào `accounts/admin.py`, `catalog/admin.py`, `scores/admin.py`.
5. Tạo bảng trong MySQL và tạo dữ liệu mẫu:
   ```powershell
   python manage.py makemigrations accounts catalog scores
   python manage.py migrate
   python manage.py createsuperuser
   # Hoặc chạy lệnh tạo dữ liệu mẫu có sẵn:
   python manage.py seed_sample
   ```

---

### Bước 3. Đăng nhập (Login) và Phân quyền cơ bản
1. Trong `qldiem/urls.py`, gắn `django.contrib.auth.urls` vào đường dẫn `accounts/` để dùng sẵn Login/Logout của Django.
2. Tạo `accounts/mixins.py` chứa `RoleRequiredMixin(LoginRequiredMixin, UserPassesTestMixin)` kiểm tra `is_admin_role` hoặc `is_student_role`. Nếu người dùng Sinh viên gõ thẳng URL của Admin, hệ thống tự động trả về **403 Forbidden**.
3. Tạo `accounts/views.py` với hàm `home` (`@login_required`): nếu là Sinh viên thì tự động chuyển hướng sang `my_scores`, nếu là Admin thì hiển thị trang tổng quan `home.html`.
4. Tạo template `templates/registration/login.html`.

---

### Bước 4. Khung giao diện Bootstrap 5 và Menu theo vai trò
1. Tạo `templates/base.html` sử dụng Bootstrap 5 CDN và `static/css/style.css`.
2. Thanh điều hướng (`navbar`) kiểm tra `user.is_admin_role` và `user.is_student_role` để chỉ hiển thị các mục phù hợp với từng vai trò.
3. Tạo `templates/home.html`, `templates/form.html` và `templates/confirm_delete.html` dùng chung cho các màn hình thêm/sửa/xóa.

---

### Bước 5. CRUD Sinh viên và Tìm kiếm
1. Tạo `StudentForm` trong `catalog/forms.py` (sử dụng widget `<input type="date">` cho `birth_date` và tự động gắn class Bootstrap).
2. Tạo `StudentList`, `StudentCreate`, `StudentUpdate`, `StudentDelete` trong `catalog/views.py`, tất cả đều kế thừa `RoleRequiredMixin`.
3. Trong `StudentList.get_queryset()`: hỗ trợ lọc theo từ khóa `q` (`student_code__icontains` hoặc `full_name__icontains`) và lọc theo lớp `class`, phân trang 15 dòng/trang.
4. Tạo `templates/catalog/student_list.html` và khai báo route trong `catalog/urls.py`.

---

### Bước 6. CRUD Lớp học và Môn học
1. Tạo `ClassRoomForm`, `SubjectForm` trong `catalog/forms.py`.
2. Tạo các view CRUD cho `ClassRoom` và `Subject` trong `catalog/views.py`.
3. Trong `ClassDelete.form_valid()`, bắt ngoại lệ `ProtectedError`: nếu lớp còn sinh viên, hiển thị thông báo `"Lớp còn sinh viên, không thể xóa."` và chuyển hướng về danh sách lớp.

---

### Bước 7. Nhập điểm thi
1. Viết hàm tính điểm và xếp loại dùng chung trong `scores/services.py`: `final_score(process, exam)` và `grade(score)`.
2. Tạo `ScoreEntry(RoleRequiredMixin, View)` trong `scores/views.py`:
   - `GET`: Hiển thị form chọn Lớp + Môn học, tải danh sách sinh viên của lớp kèm điểm hiện có.
   - `POST`: Kiểm tra dữ liệu nhập vào (đủ 2 cột, giá trị từ `0` đến `10`), dùng `Score.objects.update_or_create(...)` để thêm mới hoặc cập nhật điểm mà không tạo trùng dòng.
3. Trong `templates/scores/entry.html`, dùng `{% load l10n %}` và bộ lọc `|unlocalize` ở thuộc tính `value` của `<input type="number">` để tránh lỗi dấu phẩy thập phân khi `LANGUAGE_CODE = 'vi'`.

---

### Bước 8. Trang điểm cá nhân cho Sinh viên
1. Tạo view `my_scores(request)` trong `scores/views.py`:
   - Kiểm tra `@login_required` và `request.user.is_student_role`.
   - Truy vấn `Score.objects.filter(student__user=request.user).select_related('subject')` để đảm bảo sinh viên chỉ xem được điểm của chính mình.
2. Tạo `templates/scores/my_scores.html` hiển thị bảng điểm, kết quả Đạt/Trượt và xếp loại.

---

### Bước 9. Thống kê điểm thi
1. Trong `scores/services.py`, viết `stats_by_subject(subject_id, class_id=None)` dùng Django ORM `ExpressionWrapper` + `aggregate` tính: tổng số SV có điểm, điểm TB, cao nhất, thấp nhất, số SV Đạt/Trượt, tỷ lệ % và phân bố học lực (`Giỏi`, `Khá`, `Trung bình`, `Yếu`, `Kém`).
2. Tạo `ScoreStats(RoleRequiredMixin, View)` và `templates/scores/stats.html` hiển thị thẻ số liệu, bảng phân bố học lực và biểu đồ cột bằng Chart.js (`{{ dist|json_script:'dist-data' }}`).

---

### Bước 10. Xuất báo cáo Excel (`.xlsx`)
1. Tạo `ExportExcel(RoleRequiredMixin, View)` trong `scores/views.py` sử dụng `openpyxl.Workbook`.
2. Xuất các cột: `STT`, `Mã SV`, `Họ tên`, `Lớp`, `Điểm QT`, `Điểm thi`, `Tổng kết`, `Xếp loại` và trả về `HttpResponse` với `Content-Disposition: attachment; filename=bao_cao_diem.xlsx`.

---

### Bước 11. Xây dựng & Gọi API bằng FastAPI
1. Tạo `api/main.py` sử dụng `FastAPI` và `pymysql`, đọc cấu hình MySQL từ `config.ini` và cung cấp endpoint:
   - `GET /api/stats/{subject_id}?class_id=...`
   - Tài liệu Swagger UI tự động tại `http://127.0.0.1:8001/docs`.
2. Khởi chạy API song song với Django ở cổng `8001`:
   ```powershell
   uvicorn api.main:app --port 8001
   ```
3. Trong `ScoreStats.get()` (`scores/views.py`), gọi API qua `requests.get(..., timeout=2)`. Nếu API chưa chạy (`RequestException`), hệ thống vẫn hoạt động bình thường dựa trên dữ liệu ORM (graceful fallback).

---

### Bước 12. Tạo bộ cài đặt (PyInstaller + Inno Setup)
1. Tạo `run_server.py` sử dụng `waitress.serve` trên `127.0.0.1:8000`, tự động chạy `migrate` và mở trình duyệt web sau 1.5 giây.
2. Chạy `build_exe.ps1` (hoặc chạy lần lượt `collectstatic` và `pyinstaller`) để đóng gói thành `dist/QLDiemSV/QLDiemSV.exe`.
3. Mở file `installer/setup.iss` bằng **Inno Setup**, nhấn **Compile** để tạo file cài đặt `installer/Setup_QLDiemSV.exe`.
4. **Lưu ý trên máy đích:** Máy người dùng cần cài sẵn MySQL Server, tạo database `qldiem`, và điền mật khẩu MySQL vào file `config.ini` nằm cùng thư mục cài đặt trước khi chạy `QLDiemSV.exe`.

---

## 5. Kiểm thử hệ thống

Dự án đã tích hợp bộ kiểm thử tự động trong `scores/tests.py` bao phủ các kịch bản TC01 – TC12:

```powershell
# Chạy kiểm thử (dùng SQLite tạm nếu chưa bật MySQL, hoặc bỏ biến môi trường để test trên MySQL)
$env:DJANGO_DB_ENGINE='sqlite'
python manage.py test
```

| Mã | Kịch bản kiểm thử | Kết quả mong đợi |
| :--- | :--- | :--- |
| TC01 | Đăng nhập đúng tài khoản Admin | Vào trang chủ, thấy đủ menu và mục Tài khoản |
| TC02 | Đăng nhập sai mật khẩu | Báo lỗi, không vào được |
| TC03 | Đăng nhập Sinh viên | Chuyển đến `/scores/my/`, chỉ thấy điểm của mình |
| TC04 | Sinh viên truy cập `/catalog/students/add/` | Bị từ chối (403 Forbidden) |
| TC05 | Sinh viên truy cập `/scores/entry/` | Bị từ chối (403 Forbidden) |
| TC06 | Thêm sinh viên trùng mã | Báo lỗi trùng mã, không tạo bản ghi mới |
| TC07 | Tìm sinh viên theo một phần tên | Hiển thị đúng danh sách khớp |
| TC08 | Xóa lớp còn sinh viên | Báo `"Lớp còn sinh viên, không thể xóa."`, giữ nguyên dữ liệu |
| TC09 | Nhập điểm `11` | Từ chối, yêu cầu nhập trong khoảng 0–10 |
| TC10 | Nhập điểm lần 2 cho cùng SV/môn | Cập nhật dòng hiện có, không tạo dòng mới |
| TC11 | Thống kê theo môn học | Số liệu khớp tính tay và phân loại học lực |
| TC12 | Xuất Excel | Tải về file `.xlsx` mở được, đủ dữ liệu |
| TC13 | Cài đặt bằng `Setup_QLDiemSV.exe` trên máy sạch | Cài thành công, chạy ứng dụng và tự mở trình duyệt |
