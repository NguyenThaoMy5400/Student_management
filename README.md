# QLDiemSV

Ứng dụng web Django quản lý sinh viên và điểm thi. Hướng dẫn dưới đây dành cho Windows PowerShell và **yêu cầu máy đã cài, khởi động MySQL Server**.

## Yêu cầu

- Python 3.10 trở lên
- Git
- MySQL Server đang chạy (mặc định cổng `3306`)

## Cài đặt và chạy ứng dụng

### 1. Tải mã nguồn và cài thư viện

```powershell
git clone https://github.com/NguyenThaoMy5400/Student_management.git
cd Student_management\QLDiemSV

py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Nếu PowerShell chặn kích hoạt môi trường ảo, chạy lệnh sau trong cửa sổ hiện tại rồi kích hoạt lại:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

### 2. Tạo database MySQL

Mở MySQL Workbench, kết nối tới MySQL Server rồi chạy:

```sql
CREATE DATABASE qldiem CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### 3. Cấu hình kết nối

Tạo file cấu hình cục bộ từ mẫu rồi nhập thông tin MySQL của bạn:

```powershell
Copy-Item .\config.example.ini .\config.ini
notepad .\config.ini
```

Trong phần `[database]`, thay `CHANGE_ME` bằng mật khẩu MySQL của bạn. Nếu bạn dùng tài khoản MySQL khác `root`, hãy nhập tài khoản đó và cấp quyền truy cập database `qldiem`. Không commit hoặc gửi file `config.ini`.

### 4. Tạo bảng và dữ liệu mẫu

Trong PowerShell, tại thư mục `QLDiemSV` và đang bật môi trường `.venv`, chạy:

```powershell
python manage.py migrate
python manage.py seed_sample
```



### 5. Khởi động

```powershell
python manage.py runserver
```

Mở <http://127.0.0.1:8000> trong trình duyệt. Dừng máy chủ bằng `Ctrl+C`.

## API thống kê (không bắt buộc)

Nếu cần chạy API thống kê riêng, mở PowerShell thứ hai, vào thư mục `QLDiemSV`, kích hoạt môi trường `.venv` và chạy:

```powershell
.\.venv\Scripts\Activate.ps1
uvicorn api.main:app --port 8001
```

Tài liệu API: <http://127.0.0.1:8001/docs>. API sử dụng cấu hình MySQL trong `config.ini`.

## Lưu ý bảo mật

`config.ini` là file cục bộ và đã được thêm vào `.gitignore`; chỉ commit `config.example.ini`, không commit mật khẩu thật. Một cấu hình DB đã từng được commit lên repo, vì vậy hãy đổi mật khẩu đó ngay. Xóa file khỏi commit mới không xóa được thông tin khỏi lịch sử Git.
