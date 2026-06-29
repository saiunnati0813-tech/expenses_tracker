from flask import Flask, render_template, request, redirect, url_for, send_file
import sqlite3
import pandas as pd
from datetime import datetime

app = Flask(__name__)

DATABASE = "expenses.db"


# -----------------------------
# Database Connection
# -----------------------------
def get_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


# -----------------------------
# Home Page
# -----------------------------
@app.route("/", methods=["GET", "POST"])
def home():

    conn = get_connection()
    cursor = conn.cursor()

    # Add Expense
    if request.method == "POST":

        amount = request.form["amount"]
        category = request.form["category"]
        description = request.form["description"]

        expense_date = datetime.now().strftime("%d-%m-%Y")

        cursor.execute("""
        INSERT INTO expenses
        (amount, category, description, expense_date)
        VALUES (?, ?, ?, ?)
        """, (amount, category, description, expense_date))

        conn.commit()

        conn.close()

        return redirect(url_for("home"))

    # Search
    search = request.args.get("search", "")

    # Category Filter
    category = request.args.get("category", "")

    query = "SELECT * FROM expenses WHERE 1=1"
    values = []

    if search:

        query += """
        AND
        (
        description LIKE ?
        OR
        category LIKE ?
        )
        """

        values.append(f"%{search}%")
        values.append(f"%{search}%")

    if category:

        query += " AND category=?"
        values.append(category)

    query += " ORDER BY id DESC"

    cursor.execute(query, values)

    expenses = cursor.fetchall()

    # Categories
    cursor.execute("""
    SELECT DISTINCT category
    FROM expenses
    ORDER BY category
    """)

    categories = cursor.fetchall()

    # Total Expense
    cursor.execute("""
    SELECT SUM(amount)
    FROM expenses
    """)

    total = cursor.fetchone()[0]

    if total is None:
        total = 0

    conn.close()

    return render_template(
        "index.html",
        expenses=expenses,
        total=total,
        categories=categories,
        search=search,
        selected_category=category
    )


# -----------------------------
# Edit Expense
# -----------------------------
@app.route("/edit/<int:id>", methods=["GET", "POST"])
def edit(id):

    conn = get_connection()
    cursor = conn.cursor()

    if request.method == "POST":

        amount = request.form["amount"]
        category = request.form["category"]
        description = request.form["description"]

        cursor.execute("""
        UPDATE expenses

        SET

        amount=?,
        category=?,
        description=?

        WHERE id=?
        """,

        (amount,
         category,
         description,
         id)
        )

        conn.commit()

        conn.close()

        return redirect(url_for("home"))

    cursor.execute(
        "SELECT * FROM expenses WHERE id=?",
        (id,)
    )

    expense = cursor.fetchone()

    conn.close()

    return render_template(
        "edit.html",
        expense=expense
    )


# -----------------------------
# Delete Expense
# -----------------------------
@app.route("/delete/<int:id>")
def delete(id):

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM expenses WHERE id=?",
        (id,)
    )

    conn.commit()

    conn.close()

    return redirect(url_for("home"))


# -----------------------------
# Export CSV
# -----------------------------
@app.route("/export")
def export():

    conn = sqlite3.connect(DATABASE)

    df = pd.read_sql_query(
        "SELECT * FROM expenses",
        conn
    )

    conn.close()

    filename = "expenses.csv"

    df.to_csv(
        filename,
        index=False
    )

    return send_file(
        filename,
        as_attachment=True
    )


# -----------------------------
# Run App
# -----------------------------
if __name__ == "__main__":
    app.run(debug=True)