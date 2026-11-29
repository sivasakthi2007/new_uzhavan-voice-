-- ============================================================
-- UZHAVAN360 — P0-C: Actual Net Return Calculator
-- Itemised costs separating Market Reference, Buyer Offer & Final Agreed Price
-- ============================================================

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS order_cost_breakdowns (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL UNIQUE REFERENCES orders(id) ON DELETE CASCADE,
    farmer_id INTEGER REFERENCES farmers(id) ON DELETE SET NULL,
    reference_market_price_per_kg REAL,
    buyer_offer_price_per_kg REAL,
    final_agreed_price_per_kg REAL NOT NULL CHECK (final_agreed_price_per_kg > 0),
    billable_quantity_kg REAL NOT NULL CHECK (billable_quantity_kg > 0),
    gross_selling_value REAL NOT NULL CHECK (gross_selling_value >= 0),

    estimated_transport_cost REAL NOT NULL DEFAULT 0 CHECK (estimated_transport_cost >= 0),
    estimated_loading_cost REAL NOT NULL DEFAULT 0 CHECK (estimated_loading_cost >= 0),
    estimated_commission_cost REAL NOT NULL DEFAULT 0 CHECK (estimated_commission_cost >= 0),
    estimated_storage_cost REAL NOT NULL DEFAULT 0 CHECK (estimated_storage_cost >= 0),
    estimated_wastage_cost REAL NOT NULL DEFAULT 0 CHECK (estimated_wastage_cost >= 0),
    estimated_other_expenses REAL NOT NULL DEFAULT 0 CHECK (estimated_other_expenses >= 0),
    estimated_total_expenses REAL NOT NULL DEFAULT 0 CHECK (estimated_total_expenses >= 0),
    estimated_net_return REAL NOT NULL DEFAULT 0,

    actual_transport_cost REAL NOT NULL DEFAULT 0 CHECK (actual_transport_cost >= 0),
    actual_loading_cost REAL NOT NULL DEFAULT 0 CHECK (actual_loading_cost >= 0),
    actual_commission_cost REAL NOT NULL DEFAULT 0 CHECK (actual_commission_cost >= 0),
    actual_storage_cost REAL NOT NULL DEFAULT 0 CHECK (actual_storage_cost >= 0),
    wastage_kg REAL NOT NULL DEFAULT 0 CHECK (wastage_kg >= 0),
    actual_wastage_cost REAL NOT NULL DEFAULT 0 CHECK (actual_wastage_cost >= 0),
    actual_other_expenses REAL NOT NULL DEFAULT 0 CHECK (actual_other_expenses >= 0),
    actual_total_expenses REAL NOT NULL DEFAULT 0 CHECK (actual_total_expenses >= 0),
    actual_net_return REAL NOT NULL DEFAULT 0,

    notes TEXT,
    is_finalized INTEGER NOT NULL DEFAULT 0,
    is_demo INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
