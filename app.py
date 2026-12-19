from flask import Flask, render_template, request, redirect, url_for, jsonify
from datetime import date
from db import (
    init_db, get_books_with_availability, create_rental, add_book,
    delete_book, get_all_rentals, mark_returned, get_book_calendar_month,
)

app = Flask(__name__)
init_db()


@app.route("/")
def home():
    books = get_books_with_availability()
    return render_template("index.html", books=books or [])


@app.route("/rent", methods=["GET", "POST"])
def rent():
    error = None
    books = get_books_with_availability() or []
    if request.method == "POST":
        try:
            create_rental(
                request.form.get("book_id"),
                request.form.get("borrower_name", ""),
                request.form.get("start_date", ""),
                request.form.get("end_date", ""),
            )
            return redirect(url_for("home"))
        except (ValueError, TypeError) as exc:
            error = str(exc)
            books = get_books_with_availability() or []
    return render_template("rent.html", books=books, error=error, today=date.today().isoformat())


@app.route("/api/books/<int:book_id>/calendar/<int:year>/<int:month>")
def book_calendar_month(book_id, year, month):
    try:
        return jsonify(get_book_calendar_month(book_id, year, month))
    except (ValueError, TypeError) as exc:
        return jsonify({"error": str(exc)}), 400


@app.route("/admin", methods=["GET", "POST"])
def admin():
    message = None
    error = None
    if request.method == "POST":
        action = request.form.get("action")
        try:
            if action == "add_book":
                add_book(
                    request.form.get("name", ""),
                    request.form.get("category", ""),
                    request.form.get("total_quantity", 1),
                )
                message = "Đã thêm đầu sách."
            elif action == "return_book":
                mark_returned(request.form.get("rental_id"))
                message = "Đã cập nhật trạng thái trả sách."
            elif action == "delete_book":
                delete_book(request.form.get("book_id"))
                message = "Đã xóa đầu sách."
        except (ValueError, TypeError) as exc:
            error = str(exc)

    return render_template(
        "admin.html",
        books=get_books_with_availability() or [],
        rentals=get_all_rentals(),
        message=message,
        error=error,
    )


if __name__ == "__main__":
    app.run(debug=True)
