import sqlite3
from datetime import date, datetime, timedelta
import calendar

DB_NAME = "db.db"


def get_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_connection()
    curr = conn.cursor()
    curr.execute("""
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            total_quantity INTEGER NOT NULL DEFAULT 1
        )
    """)
    curr.execute("""
        CREATE TABLE IF NOT EXISTS rentals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            book_id INTEGER NOT NULL,
            borrower_name TEXT NOT NULL,
            start_date TEXT NOT NULL,
            end_date TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'renting',
            available_quantity INTEGER NOT NULL DEFAULT 1,
            FOREIGN KEY (book_id) REFERENCES books(id)
        )
    """)
    conn.commit()
    conn.close()


def _load_active_rentals(curr, book_id):
    curr.execute("""
        SELECT start_date, end_date
        FROM rentals
        WHERE book_id = ? AND status != 'returned'
    """, (book_id,))
    return [
        (date.fromisoformat(row["start_date"]), date.fromisoformat(row["end_date"]))
        for row in curr.fetchall()
    ]


def _availability_for_day(total_qty, rentals, day):
    busy = sum(1 for start, end in rentals if start <= day <= end)
    return max(0, total_qty - busy)


def _build_calendar_month(total_qty, rentals, year, month, today=None):
    """Tạo dữ liệu khả dụng cho đúng một tháng."""
    if not 1 <= month <= 12 or not 1 <= year <= 9999:
        raise ValueError("Tháng hoặc năm không hợp lệ.")

    today = today or date.today()
    weeks = calendar.monthcalendar(year, month)
    cells = []
    for week in weeks:
        row = []
        for day_num in week:
            if day_num == 0:
                row.append(None)
                continue
            d = date(year, month, day_num)
            available = _availability_for_day(total_qty, rentals, d)
            row.append({
                "day": day_num,
                "date": d.isoformat(),
                "available": available,
                "is_past": d < today,
                "is_today": d == today,
                "is_free": available > 0,
            })
        cells.append(row)

    return {
        "year": year,
        "month": month,
        "title": f"Tháng {month:02d}/{year}",
        "weeks": cells,
    }


def get_book_calendar_month(book_id, year, month):
    """Lấy dữ liệu lịch của một đầu sách trong một tháng (dùng cho chuyển tháng)."""
    conn = get_connection()
    try:
        curr = conn.cursor()
        curr.execute(
            "SELECT total_quantity FROM books WHERE id = ?", (int(book_id),)
        )
        book = curr.fetchone()
        if not book:
            raise ValueError("Không tìm thấy đầu sách.")
        rentals = _load_active_rentals(curr, int(book_id))
        return _build_calendar_month(
            book["total_quantity"], rentals, int(year), int(month)
        )
    finally:
        conn.close()


def get_books_with_availability():
    conn = get_connection()
    curr = conn.cursor()
    curr.execute("SELECT id, name, category, total_quantity FROM books ORDER BY id")
    books = curr.fetchall()
    today = date.today()
    result = []

    for book in books:
        total_qty = book["total_quantity"]
        rentals = _load_active_rentals(curr, book["id"])
        available_today = _availability_for_day(total_qty, rentals, today)

        # Tìm ngày đầu tiên còn ít nhất một bản, kể cả hôm nay.
        next_day = today
        while _availability_for_day(total_qty, rentals, next_day) == 0:
            next_day += timedelta(days=1)

        result.append({
            "id": book["id"],
            "name": book["name"],
            "category": book["category"],
            "total_quantity": total_qty,
            "available_quantity": available_today,
            "is_available": available_today > 0,
            "next_available_date": next_day.isoformat(),
            "calendar": [_build_calendar_month(total_qty, rentals, today.year, today.month, today)],
        })

    conn.close()
    return result or None


def create_rental(book_id, borrower_name, start_date, end_date=None):
    book_id = int(book_id)
    borrower_name = borrower_name.strip()
    if not borrower_name:
        raise ValueError("Tên người mượn không được để trống.")

    try:
        start_dt = date.fromisoformat(start_date.strip())
        end_dt = date.fromisoformat((end_date or "").strip() or start_date.strip())
    except (ValueError, AttributeError):
        raise ValueError("Ngày mượn hoặc ngày trả không hợp lệ.")

    if end_dt < start_dt:
        raise ValueError("Ngày trả không được nhỏ hơn ngày mượn.")
    if start_dt < date.today():
        raise ValueError("Không thể đăng ký thuê từ một ngày đã qua.")

    conn = get_connection()
    try:
        curr = conn.cursor()
        curr.execute("SELECT total_quantity FROM books WHERE id = ?", (book_id,))
        book = curr.fetchone()
        if not book:
            raise ValueError("Không tìm thấy đầu sách.")

        rentals = _load_active_rentals(curr, book_id)
        day = start_dt
        while day <= end_dt:
            if _availability_for_day(book["total_quantity"], rentals, day) <= 0:
                raise ValueError(
                    f"Sách đã hết lượt trống vào ngày {day.isoformat()} trong khoảng bạn chọn."
                )
            day += timedelta(days=1)

        status = "renting" if start_dt <= date.today() else "reserved"
        curr.execute("""
            INSERT INTO rentals (book_id, borrower_name, start_date, end_date, status)
            VALUES (?, ?, ?, ?, ?)
        """, (book_id, borrower_name, start_dt.isoformat(), end_dt.isoformat(), status))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_all_rentals():
    conn = get_connection()
    curr = conn.cursor()
    curr.execute("""
        SELECT rentals.id, books.name AS book_name, rentals.borrower_name,
               rentals.start_date, rentals.end_date, rentals.status
        FROM rentals
        JOIN books ON rentals.book_id = books.id
        ORDER BY rentals.id DESC
    """)
    rows = curr.fetchall()
    conn.close()
    return rows


def add_book(name, category, total_quantity=1):
    name, category = name.strip(), category.strip()
    quantity = int(total_quantity)
    if not name or not category:
        raise ValueError("Tên sách và thể loại không được để trống.")
    if quantity < 1:
        raise ValueError("Số lượng phải ít nhất là 1.")

    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO books (name, category, total_quantity) VALUES (?, ?, ?)",
            (name, category, quantity),
        )
        conn.commit()
    finally:
        conn.close()


def delete_book(book_id):
    """Chỉ xóa đầu sách chưa từng phát sinh phiếu thuê để giữ lịch sử."""
    conn = get_connection()
    try:
        curr = conn.cursor()
        curr.execute("SELECT id FROM books WHERE id = ?", (int(book_id),))
        if not curr.fetchone():
            raise ValueError("Không tìm thấy đầu sách.")
        curr.execute("SELECT COUNT(*) FROM rentals WHERE book_id = ?", (int(book_id),))
        if curr.fetchone()[0]:
            raise ValueError(
                "Không thể xóa đầu sách đã có phiếu thuê/đặt lịch. "
                "Hãy giữ đầu sách để bảo toàn lịch sử giao dịch."
            )
        curr.execute("DELETE FROM books WHERE id = ?", (int(book_id),))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def mark_returned(rental_id):
    conn = get_connection()
    try:
        conn.execute(
            "UPDATE rentals SET status = 'returned' WHERE id = ?",
            (int(rental_id),),
        )
        conn.commit()
    finally:
        conn.close()
