"""
Stage 2: Boring SQL is 80% of reporting.

get_report_data() turns ~200 rows into the four numbers a report needs:
total orders, total revenue, top 5 products by revenue, and orders per
day for the last 7 days.
"""
import sqlite3

from seed import DB_PATH


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def get_report_data(conn: sqlite3.Connection) -> dict:
    cur = conn.cursor()

    total_orders = cur.execute("SELECT COUNT(*) AS n FROM orders").fetchone()["n"]

    total_revenue = cur.execute("SELECT SUM(amount) AS revenue FROM orders").fetchone()["revenue"] or 0

    top_products = cur.execute(
        """
        SELECT product, SUM(amount) AS revenue
        FROM orders
        GROUP BY product
        ORDER BY revenue DESC
        LIMIT 5
        """
    ).fetchall()

    orders_per_day = cur.execute(
        """
        SELECT date(created_at) AS day, COUNT(*) AS count
        FROM orders
        WHERE date(created_at) >= date('now', '-7 days')
        GROUP BY day
        ORDER BY day
        """
    ).fetchall()

    return {
        "total_orders": total_orders,
        "total_revenue": round(total_revenue, 2),
        "top_products": [dict(row) for row in top_products],
        "orders_per_day": [dict(row) for row in orders_per_day],
    }


def get_all_orders(conn: sqlite3.Connection) -> list[dict]:
    """All rows, for the long table in the PDF (Stage 3)."""
    rows = conn.execute(
        "SELECT id, customer, product, amount, created_at FROM orders ORDER BY created_at DESC"
    ).fetchall()
    return [dict(row) for row in rows]


if __name__ == "__main__":
    import json

    conn = get_connection()
    data = get_report_data(conn)
    print(json.dumps(data, indent=2))
    conn.close()
