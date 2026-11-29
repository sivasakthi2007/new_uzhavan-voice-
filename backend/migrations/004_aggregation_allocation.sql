-- ============================================================
-- UZHAVAN360 — P0-B: FPO Aggregation Quality Verification,
-- Expected-vs-Actual Reconciliation & Farmer-wise Order Allocation
-- ============================================================

PRAGMA foreign_keys = ON;

ALTER TABLE aggregation_items ADD COLUMN verified_quantity_kg REAL;
ALTER TABLE aggregation_items ADD COLUMN moisture_pct REAL;
ALTER TABLE aggregation_items ADD COLUMN verification_status TEXT NOT NULL DEFAULT 'pending';
ALTER TABLE aggregation_items ADD COLUMN allocated_quantity_kg REAL NOT NULL DEFAULT 0;
ALTER TABLE aggregation_items ADD COLUMN inspector_notes TEXT;

CREATE TABLE IF NOT EXISTS farmer_allocations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    aggregation_group_id INTEGER NOT NULL REFERENCES aggregation_groups(id) ON DELETE CASCADE,
    aggregation_item_id INTEGER NOT NULL REFERENCES aggregation_items(id) ON DELETE CASCADE,
    farmer_id INTEGER NOT NULL REFERENCES farmers(id) ON DELETE CASCADE,
    allocated_quantity_kg REAL NOT NULL CHECK (allocated_quantity_kg > 0),
    agreed_price_per_kg REAL NOT NULL CHECK (agreed_price_per_kg > 0),
    gross_amount REAL NOT NULL CHECK (gross_amount >= 0),
    allocation_status TEXT NOT NULL DEFAULT 'allocated' CHECK (allocation_status IN ('allocated', 'dispatched', 'settled')),
    notes TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
