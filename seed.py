"""
Stage 1: Data worth reporting on (Option A - the little shop).

Creates report.db with one `orders` table and fills it with ~200
random-but-plausible orders. Deletes all rows first, so running this
script twice leaves exactly one clean copy of the data (no duplicates).
"""
import random
import sqlite3
from datetime import datetime, timedelta, timezone

DB_PATH = "report.db"

PRODUCTS = ["Espresso Mug", "Cold Brew Kit", "Pour-Over Set", "Bean Grinder", "Travel Tumbler", "Milk Frother"]
CUSTOMERS = [
    "Ava Patel", "Liam Chen", "Noah García", "Emma Rossi", "Mia Kowalski",
    "Oliver Silva", "Sophia Novak", "Ethan Kim", "Isabella Dubois", "Lucas Müller",
]


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_schema(conn):
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer TEXT NOT NULL,
            product TEXT NOT NULL,
            amount REAL NOT NULL,
            created_at TEXT NOT NULL
        );
        """
    )


def seed(conn, count: int = 200):
    cur = conn.cursor()
    # Delete first: safe to run twice, row count never doubles.
    cur.execute("DELETE FROM orders")

    now = datetime.now(timezone.utc)
    rows = []
    for _ in range(count):
        customer = random.choice(CUSTOMERS)
        product = random.choice(PRODUCTS)
        amount = round(random.uniform(5, 200), 2)
        days_ago = random.randint(0, 29)
        seconds_offset = random.randint(0, 86399)
        created_at = (now - timedelta(days=days_ago, seconds=-seconds_offset)).strftime("%Y-%m-%d %H:%M:%S")
        rows.append((customer, product, amount, created_at))

    cur.executemany(
        "INSERT INTO orders (customer, product, amount, created_at) VALUES (?, ?, ?, ?)",
        rows,
    )
    conn.commit()


if __name__ == "__main__":
    conn = get_connection()
    init_schema(conn)
    seed(conn, 200)
    total = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    print(f"Seeded report.db: {total} orders")
    conn.close()
