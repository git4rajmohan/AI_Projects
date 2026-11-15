"""Create a sample ecommerce SQLite DB + WrenAI DuckDB initSql from the same data.

Run:  python create_sample_db.py            # writes sample_ecommerce.sqlite + wrenai_init_sql.sql
      python create_sample_db.py --verify   # above + cross-checks both outputs with DuckDB
"""
import os
import random
import sqlite3
import sys
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
SQLITE_PATH = os.path.join(HERE, "sample_ecommerce.sqlite")
INIT_SQL_PATH = os.path.join(HERE, "wrenai_init_sql.sql")

rng = random.Random(42)

CUSTOMERS = [
    # name, city, country, segment, signup days offset from 2025-01-01
    ("Alice Tanaka", "Tokyo", "Japan", "Consumer", 2),
    ("Bob Chen", "Taipei", "Taiwan", "Corporate", 5),
    ("Carla Gomez", "Madrid", "Spain", "Consumer", 9),
    ("David Kim", "Seoul", "South Korea", "Small Business", 12),
    ("Emma Wilson", "London", "UK", "Consumer", 18),
    ("Fabio Rossi", "Milan", "Italy", "Corporate", 21),
    ("Grace Lee", "Singapore", "Singapore", "Small Business", 26),
    ("Hiro Sato", "Osaka", "Japan", "Consumer", 33),
    ("Ivan Petrov", "Moscow", "Russia", "Corporate", 40),
    ("Jane Nguyen", "Hanoi", "Vietnam", "Consumer", 47),
    ("Kenji Mori", "Nagoya", "Japan", "Consumer", 55),
    ("Laura Perez", "Mexico City", "Mexico", "Small Business", 63),
    ("Marco Bianchi", "Rome", "Italy", "Corporate", 72),
    ("Nina Schmidt", "Berlin", "Germany", "Consumer", 84),
    ("Omar Farouk", "Cairo", "Egypt", "Small Business", 95),
    ("Priya Sharma", "Mumbai", "India", "Corporate", 110),
    ("Quinn O'Brien", "Dublin", "Ireland", "Consumer", 125),
    ("Rosa Martinez", "Barcelona", "Spain", "Small Business", 140),
    ("Samuel Adams", "Boston", "USA", "Corporate", 160),
    ("Yuki Yamada", "Fukuoka", "Japan", "Consumer", 180),
]

PRODUCTS = [
    # name, category, price
    ("Laptop Pro 14", "Electronics", 1299.00),
    ("Wireless Mouse", "Electronics", 24.90),
    ("Mechanical Keyboard", "Electronics", 89.50),
    ("USB-C Hub", "Electronics", 45.00),
    ("Noise-Cancel Headphones", "Electronics", 199.00),
    ("Ergonomic Office Chair", "Furniture", 320.00),
    ("Standing Desk", "Furniture", 480.00),
    ("Desk Lamp LED", "Furniture", 35.50),
    ("Monitor 27-inch 4K", "Electronics", 449.00),
    ("Webcam HD", "Electronics", 59.90),
    ("Coffee Maker", "Appliances", 75.00),
    ("Air Purifier", "Appliances", 140.00),
    ("Notebook A5 Dotted", "Stationery", 8.50),
    ("Gel Pen Set x12", "Stationery", 12.90),
    ("Backpack 20L", "Accessories", 64.00),
    ("Travel Adapter", "Accessories", 22.00),
    ("HDMI Cable 2m", "Electronics", 15.90),
    ("Phone Stand", "Accessories", 18.00),
]

STATUSES = ["completed", "completed", "completed", "shipped", "pending", "returned"]

CUSTOMERS_SQL = (
    "CREATE TABLE customers (\n"
    "  customer_id INTEGER PRIMARY KEY,\n"
    "  name TEXT NOT NULL,\n"
    "  city TEXT,\n"
    "  country TEXT,\n"
    "  segment TEXT,\n"
    "  signup_date DATE\n"
    ");\n"
)
PRODUCTS_SQL = (
    "CREATE TABLE products (\n"
    "  product_id INTEGER PRIMARY KEY,\n"
    "  product_name TEXT NOT NULL,\n"
    "  category TEXT,\n"
    "  price REAL\n"
    ");\n"
)
ORDERS_SQL = (
    "CREATE TABLE orders (\n"
    "  order_id INTEGER PRIMARY KEY,\n"
    "  customer_id INTEGER NOT NULL REFERENCES customers(customer_id),\n"
    "  order_date DATE NOT NULL,\n"
    "  status TEXT\n"
    ");\n"
)
ORDER_ITEMS_SQL = (
    "CREATE TABLE order_items (\n"
    "  order_item_id INTEGER PRIMARY KEY,\n"
    "  order_id INTEGER NOT NULL REFERENCES orders(order_id),\n"
    "  product_id INTEGER NOT NULL REFERENCES products(product_id),\n"
    "  quantity INTEGER,\n"
    "  unit_price REAL\n"
    ");\n"
)

DDL = [
    ("customers", CUSTOMERS_SQL),
    ("products", PRODUCTS_SQL),
    ("orders", ORDERS_SQL),
    ("order_items", ORDER_ITEMS_SQL),
]

EPOCH = date(2025, 1, 1)


def gen_rows():
    """Deterministic sample rows: customers, products, orders order_items."""
    customers = [
        (i + 1, *c[:4], (EPOCH + timedelta(days=c[4])).isoformat())
        for i, c in enumerate(CUSTOMERS)
    ]
    products = [(i + 1, *p) for i, p in enumerate(PRODUCTS)]

    orders = []
    order_items = []
    order_id = 0
    item_id = 0
    for day in range(360):  # whole year 2025-ish spread
        if rng.random() < 0.18:
            continue
        n_orders_day = 1 if rng.random() < 0.85 else 2
        for _ in range(n_orders_day):
            order_id += 1
            cust = rng.choice(customers)[0]
            order_date = (EPOCH + timedelta(days=day)).isoformat()
            # later orders may still be in flight
            if day > 330:
                status = rng.choice(["completed", "shipped", "pending"])
            else:
                status = rng.choice(STATUSES)
            orders.append((order_id, cust, order_date, status))
            for _ in range(rng.randint(1, 4)):
                item_id += 1
                pid = rng.choice(products)[0]
                price = products[pid - 1][3]
                unit = round(price * rng.choice([1.0, 1.0, 1.0, 0.9, 1.1]), 2)
                order_items.append(
                    (item_id, order_id, pid, rng.randint(1, 5), unit)
                )
    return customers, products, orders, order_items


def q(v, float_ok=False):
    if v is None:
        return "NULL"
    if isinstance(v, str):
        return "'" + v.replace("'", "''") + "'"
    if float_ok:
        return f"{v:.2f}"
    return str(v)


def write_init_sql(customers, products, orders, order_items):
    def inserts(table, cols, rows, floats=()):
        lines = []
        for r in rows:
            vals = ", ".join(
                q(v, float_ok=i in floats) for i, v in enumerate(r)
            )
            lines.append(vals)
        # chunk to keep statements bounded
        chunks = [lines[i : i + 50] for i in range(0, len(lines), 50)]
        body = ",\n".join(f"({c})" for chunk in chunks for c in chunk)
        return f"INSERT INTO {table} ({cols}) VALUES\n{body};\n"

    parts = [s for _, s in DDL]
    parts.append(
        inserts("customers", "customer_id, name, city, country, segment, signup_date", customers)
    )
    parts.append(
        inserts("products", "product_id, product_name, category, price", products, floats=(3,))
    )
    parts.append(inserts("orders", "order_id, customer_id, order_date, status", orders))
    parts.append(
        inserts(
            "order_items",
            "order_item_id, order_id, product_id, quantity, unit_price",
            order_items,
            floats=(4,),
        )
    )
    with open(INIT_SQL_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(parts))


def write_sqlite(customers, products, orders, order_items):
    if os.path.exists(SQLITE_PATH):
        os.remove(SQLITE_PATH)
    con = sqlite3.connect(SQLITE_PATH)
    for _, ddl in DDL:
        con.execute(ddl)
    con.executemany(
        "INSERT INTO customers VALUES (?,?,?,?,?,?)", customers
    )
    con.executemany("INSERT INTO products VALUES (?,?,?,?)", products)
    con.executemany("INSERT INTO orders VALUES (?,?,?,?)", orders)
    con.executemany(
        "INSERT INTO order_items VALUES (?,?,?,?,?)", order_items
    )
    con.commit()
    con.close()


def verify():
    expected = {}
    con = sqlite3.connect(SQLITE_PATH)
    for table in ("customers", "products", "orders", "order_items"):
        n = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        expected[table] = n
        assert n > 0, f"{table} is empty"
    revenue_sqlite = con.execute(
        "SELECT SUM(oi.quantity * oi.unit_price) FROM order_items oi"
        " JOIN orders o ON o.order_id = oi.order_id WHERE o.status = 'completed'"
    ).fetchone()[0]
    con.close()

    import duckdb

    d = duckdb.connect()
    with open(INIT_SQL_PATH, "r", encoding="utf-8") as f:
        d.execute(f.read())
    for table, n in expected.items():
        got = d.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        assert got == n, f"{table}: sqlite={n} duckdb={got}"
    revenue_duck = d.execute(
        "SELECT SUM(oi.quantity * oi.unit_price) FROM order_items oi"
        " JOIN orders o ON o.order_id = oi.order_id WHERE o.status = 'completed'"
    ).fetchone()[0]
    assert abs(revenue_duck - revenue_sqlite) < 0.01, (
        f"revenue mismatch: sqlite={revenue_sqlite} duckdb={revenue_duck}"
    )
    print(
        f"verify OK: {expected}, completed-order revenue = "
        f"{revenue_sqlite:.2f} (identical in SQLite and DuckDB initSql)"
    )


def main() -> int:
    customers, products, orders, order_items = gen_rows()
    write_sqlite(customers, products, orders, order_items)
    write_init_sql(customers, products, orders, order_items)
    print(f" wrote {SQLITE_PATH}")
    print(f" wrote {INIT_SQL_PATH}")
    if "--verify" in sys.argv:
        verify()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
