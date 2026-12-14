# Library app – giao diện mới

## Cấu trúc
- `app.py`, `db.py`: giữ nguyên logic ứng dụng.
- `templates/`: các trang HTML đã thêm liên kết CSS.
- `static/style.css`: stylesheet dùng chung.

## Chạy
Cài Flask nếu chưa có:
```bash
pip install flask
python app.py
```
Mở `http://127.0.0.1:5000`.

Google Fonts được dùng để tạo kiểu chữ; nếu không có Internet, trang vẫn tự chuyển sang font dự phòng.
