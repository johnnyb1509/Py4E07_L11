PRAGMA foreign_keys = ON;

CREATE TABLE products (
    sku TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    unit_price INTEGER NOT NULL CHECK (unit_price > 0)
);

CREATE TABLE warehouses (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    lead_weeks INTEGER NOT NULL CHECK (lead_weeks > 0)
);

CREATE TABLE weekly_sales (
    week TEXT NOT NULL,
    sku TEXT NOT NULL REFERENCES products(sku),
    warehouse_id TEXT NOT NULL REFERENCES warehouses(id),
    ordered INTEGER NOT NULL CHECK (ordered >= 0),
    fulfilled INTEGER NOT NULL CHECK (fulfilled BETWEEN 0 AND ordered),
    PRIMARY KEY (week, sku, warehouse_id)
);

CREATE TABLE inventory_snapshot (
    sku TEXT NOT NULL REFERENCES products(sku),
    warehouse_id TEXT NOT NULL REFERENCES warehouses(id),
    on_hand INTEGER NOT NULL CHECK (on_hand >= 0),
    PRIMARY KEY (sku, warehouse_id)
);
