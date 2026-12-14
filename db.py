import sqlite3
from datetime import date, datetime, timedelta

DB_NAME = "db.db"


def get_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_connection()
    curr = conn.cursor()

    # 1. Bảng books: lưu thông tin đầu sách
    curr.execute("""
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            total_quantity INTEGER NOT NULL DEFAULT 1
        )
    """)

    # 2. Bảng rentals: lưu lịch thuê / đặt trước (nối với books qua book_id)
    curr.execute("""
        CREATE TABLE IF NOT EXISTS rentals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            book_id INTEGER NOT NULL,
            borrower_name TEXT NOT NULL,
            start_date TEXT NOT NULL,   -- Định dạng YYYY-MM-DD
            end_date TEXT NOT NULL,     -- Định dạng YYYY-MM-DD
            status TEXT NOT NULL DEFAULT 'renting',  -- 'reserved' | 'renting' | 'returned'
            avaliable_quantity INTERGER NOT NULL DEFAULT 1,
            FOREIGN KEY (book_id) REFERENCES books(id)
        )
    """)

    # Thêm dữ liệu mẫu nếu bảng books còn trống
        # curr.execute("SELECT COUNT(*) FROM books")
    # if curr.fetchone()[0] == 0:
    #     sample_books = [
    #         ("Lập trình Python cơ bản", "Công nghệ thông tin", 1),
    #         ("Giải tích 1", "Toán học", 1),
    #         ("Nhà giả kim", "Văn học", 1),
    #     ]
    #     curr.executemany(
    #         "INSERT INTO books (name, category, total_quantity) VALUES (?, ?, ?)",
    #         sample_books,
    #     )
    conn.commit()
    conn.close()


def get_books_with_availability():
    """Lấy danh sách sách kèm số lượng rảnh hôm nay và ngày khả dụng tiếp theo."""
    conn = get_connection()
    curr = conn.cursor()

    curr.execute("SELECT COUNT(*) FROM books")
    if curr.fetchone()[0] != 0:
        curr.execute("SELECT id, name, category, total_quantity FROM books")
        books = curr.fetchall()

        today = date.today()
        today_str = today.isoformat()
        result = []

        for b in books:
            total_qty = b["total_quantity"]
            curr.execute(
                """
                SELECT start_date, end_date
                FROM rentals
                WHERE book_id = ? AND status != 'returned'
                ORDER BY start_date ASC
                """,
                (b["id"],),
            )
            active_rentals = [
                (
                    datetime.strptime(r["start_date"], "%Y-%m-%d").date(),
                    datetime.strptime(r["end_date"], "%Y-%m-%d").date(),
                )
                for r in curr.fetchall()
            ]

            # Đếm số bản đang bị chiếm trong ngày `d`
            def busy_on(d):
                return sum(1 for s, e in active_rentals if s <= d <= e)

            busy_today = busy_on(today)
            available_today = max(0, total_qty - busy_today)
            is_available_today = available_today > 0

            if is_available_today:
                next_date = today
            else:
                # Tìm ngày gần nhất sau hôm nay mà số lượng đang bận < tổng số lượng
                candidate = today + timedelta(days=1)
                max_end = max((e for _, e in active_rentals), default=today)
                while candidate <= max_end and busy_on(candidate) >= total_qty:
                    candidate += timedelta(days=1)
                next_date = candidate

            result.append({
                "id": b["id"],
                "name": b["name"],
                "category": b["category"],
                "total_quantity": total_qty,
                "available_quantity": available_today,
                "is_available": is_available_today,
                "next_available_date": next_date.isoformat(),
            })
        conn.close()
        return result


def create_rental(book_id, borrower_name, start_date, end_date=None):
    """Tạo phiếu thuê hoặc đặt lịch trước (hỗ trợ cả thuê 1 ngày và nhiều ngày)."""
    book_id = int(book_id)
    borrower_name = borrower_name.strip()
    start_str = start_date.strip()
    end_str = (end_date or "").strip() or start_str

    if not borrower_name:
        raise ValueError("Tên người mượn không được để trống.")

    start_dt = datetime.strptime(start_str, "%Y-%m-%d").date()
    end_dt = datetime.strptime(end_str, "%Y-%m-%d").date()

    if end_dt < start_dt:
        raise ValueError("Ngày trả không được nhỏ hơn ngày mượn.")

    today_dt = date.today()
    status = "renting" if start_dt <= today_dt else "reserved"

    conn = get_connection()
    curr = conn.cursor()
    try:
        curr.execute(
            """
            SELECT COUNT(*)
            FROM rentals
            WHERE book_id = ?
              AND status != 'returned'
              AND start_date <= ?
              AND end_date >= ?
            """,
            (book_id, end_dt.isoformat(), start_dt.isoformat()),
        )
        overlapping = curr.fetchone()[0]

        curr.execute("SELECT total_quantity FROM books WHERE id = ?", (book_id,))
        book_row = curr.fetchone()
        if not book_row:
            raise ValueError("Không tìm thấy đầu sách.")
        if overlapping >= book_row["total_quantity"]:
            raise ValueError("Sách đã hết lượt trống trong khoảng ngày này.")
        curr.execute(
            """
            INSERT INTO rentals (book_id, borrower_name, start_date, end_date, status)
            VALUES (?, ?, ?, ?, ?)
            """,
            (book_id, borrower_name, start_dt.isoformat(), end_dt.isoformat(), status),
        )
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()


def get_all_rentals():
    """Dùng JOIN để lấy danh sách phiếu thuê kèm tên sách cho trang Admin."""
    conn = get_connection()
    curr = conn.cursor()
    curr.execute("""
        SELECT
            rentals.id,
            books.name AS book_name,
            rentals.borrower_name,
            rentals.start_date,
            rentals.end_date,
            rentals.status
        FROM rentals
        JOIN books ON rentals.book_id = books.id
        ORDER BY rentals.id DESC
    """)
    rows = curr.fetchall()
    conn.close()
    return rows

def add_book(name, category, total_quantity=1):
    """Admin thêm đầu sách mới vào bảng books."""
    conn = get_connection()
    curr = conn.cursor()
    try:
        curr.execute(
            """
            INSERT INTO books (name, category, total_quantity)
            VALUES (?, ?, ?)
            """,
            (name.strip(), category.strip(), int(total_quantity)),
        )
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def mark_returned(rental_id):
    """Admin xác nhận trả sách."""
    conn = get_connection()
    curr = conn.cursor()
    curr.execute(
        "UPDATE rentals SET status = 'returned' WHERE id = ?",
        (rental_id,),
    )
    conn.commit()
    conn.close()
