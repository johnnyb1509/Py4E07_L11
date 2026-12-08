"""Create a repeatable classroom dataset and aggregate it with SQL."""
from datetime import date, timedelta
from math import cos, pi, sin
from pathlib import Path
from random import Random
import sqlite3

PRODUCTS = (
    ("RICE", "Gạo", 85000, 82),
    ("COFFEE", "Cà phê", 125000, 66),
    ("TEA", "Trà", 64000, 49),
    ("NOODLES", "Mì", 39000, 94),
)
WAREHOUSES = (
    ("N", "Hà Nội", 2, 1.00),
    ("C", "Đà Nẵng", 3, 0.70),
    ("S", "TP. Hồ Chí Minh", 2, 1.22),
)
FIRST_WEEK = date(2024, 1, 1)
WEEKS = 104
SCHEMA = Path(__file__).resolve().parents[1] / "data" / "schema.sql"

def helloFunction():
    return "Hello World"

def week_date(index):
    return (FIRST_WEEK + timedelta(weeks=index)).isoformat()


def build_database():
    rng = Random(42)
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    db.executescript(SCHEMA.read_text(encoding="utf-8"))
    db.executemany("INSERT INTO products VALUES (?, ?, ?)", [row[:3] for row in PRODUCTS])
    db.executemany("INSERT INTO warehouses VALUES (?, ?, ?)", [row[:3] for row in WAREHOUSES])
    for sku, _, _, base in PRODUCTS:
        for warehouse, _, lead, scale in WAREHOUSES:
            for index in range(WEEKS):
                angle = 2 * pi * index / 52
                expected = base * scale * (1 + 0.23 * sin(angle) + 0.09 * cos(angle))
                ordered = max(1, round(expected + 0.23 * index + rng.gauss(0, 5)))
                fill = rng.uniform(0.72, 0.92) if rng.random() < 0.16 else rng.uniform(0.96, 1)
                db.execute("INSERT INTO weekly_sales VALUES (?, ?, ?, ?, ?)",
                           (week_date(index), sku, warehouse, ordered, round(ordered * fill)))
            on_hand = round((base * scale + 0.23 * (WEEKS - 1)) * lead * rng.uniform(0.55, 1.45))
            db.execute("INSERT INTO inventory_snapshot VALUES (?, ?, ?)", (sku, warehouse, on_hand))
    db.commit()
    return db


def weekly_groups(db):
    """Return 104 demand observations per SKU × warehouse and historical KPIs."""
    rows = db.execute("""
        SELECT s.week, s.sku, s.warehouse_id, p.name AS product,
               w.name AS warehouse, w.lead_weeks, i.on_hand,
               s.ordered, s.fulfilled, s.fulfilled * p.unit_price AS revenue
        FROM weekly_sales AS s
        JOIN products AS p USING (sku)
        JOIN warehouses AS w ON w.id = s.warehouse_id
        JOIN inventory_snapshot AS i USING (sku, warehouse_id)
        ORDER BY s.sku, s.warehouse_id, s.week
    """).fetchall()
    groups = {}
    for row in rows:
        groups.setdefault((row["sku"], row["warehouse_id"]), []).append(dict(row))
    return groups
