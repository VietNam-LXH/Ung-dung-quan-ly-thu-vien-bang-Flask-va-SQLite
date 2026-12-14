from flask import Flask, render_template, request, redirect, url_for
from db import (
    init_db,
    get_books_with_availability,
    create_rental,
    add_book,
    get_all_rentals,
    mark_returned,
)

app = Flask(__name__)
init_db()


@app.route("/")
def home():
    items = get_books_with_availability()
    if(items is not None):
        return render_template("index.html", books=items)
    else:
        return render_template("no_book.html", )


@app.route("/rent", methods=["GET", "POST"])
def rent():
    items = get_books_with_availability()
    if(items is None):
        return render_template("no_book.html",)
    else:
        error = None
        if request.method == "POST":
            try:
                book_id = request.form.get("book_id")
                borrower_name = request.form.get("borrower_name", "")
                start_date = request.form.get("start_date", "")
                end_date = request.form.get("end_date", "")
                create_rental(book_id, borrower_name, start_date, end_date)
                return redirect(url_for("home"))
            except ValueError as e:
                error = str(e)

        books = get_books_with_availability()
        return render_template("rent.html", books=books, error=error)
    

@app.route("/admin", methods=["GET", "POST"])
def admin():
    if request.method == "POST":
        action = request.form.get("action")
        if action == "add_book":
            name = request.form.get("name", "").strip()
            category = request.form.get("category", "").strip()
            total_quantity = int(request.form.get("total_quantity", 1))
            if name:
                add_book(name, category, total_quantity)
        elif action == "return_book":
            rental_id = request.form.get("rental_id")
            if rental_id:
                mark_returned(int(rental_id))
        return redirect(url_for("admin"))

    books = get_books_with_availability()
    rentals = get_all_rentals()
    return render_template("admin.html", books=books, rentals=rentals)


if __name__ == "__main__":
    app.run(debug=True)