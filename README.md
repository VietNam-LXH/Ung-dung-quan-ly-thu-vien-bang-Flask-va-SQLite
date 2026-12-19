# Library App

Ứng dụng web quản lý thư viện.

## Cấu trúc dự án
- `app.py`, `db.py`: Xử lý logic chính của ứng dụng và cơ sở dữ liệu.
- `templates/`: Các trang giao diện HTML đã liên kết CSS.
- `static/style.css`: File định dạng giao diện (stylesheet) dùng chung.

## Hướng dẫn cài đặt và chạy

### 1. Tạo và kích hoạt môi trường ảo (`venv`)

Tạo môi trường ảo (chỉ cần làm ở lần đầu tiên):
```bash
python -m venv venv
```

Kích hoạt môi trường ảo theo hệ điều hành của bạn:
* **Windows (Command Prompt):**
  ```cmd
  venv\Scripts\activate
  ```
* **Windows (PowerShell):**
  ```powershell
  .\venv\Scripts\Activate.ps1
  ```
* **Windows (Git Bash):**
  ```bash
  source venv/Scripts/activate
  ```
* **macOS / Linux (Bash / Zsh):**
  ```bash
  source venv/bin/activate
  ```

### 2. Chạy ứng dụng
```bash
python app.py
```

Sau khi chạy, mở trình duyệt và truy cập địa chỉ: `http://127.0.0.1:5000`

### 3. Thoát môi trường ảo (khi dừng làm việc)
```bash
deactivate
```

## Lưu ý
* Ứng dụng sử dụng **Google Fonts** để hiển thị kiểu chữ; nếu không có kết nối Internet, giao diện sẽ tự động chuyển sang font chữ dự phòng của hệ thống.
