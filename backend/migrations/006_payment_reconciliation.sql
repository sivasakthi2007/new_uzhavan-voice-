-- ============================================================
-- UZHAVAN360 — P0-D: Payment Settlement Reconciliation,
-- Installment Ledger, Farmer Settlement Allocations & Reminders
-- ============================================================

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS payment_transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tx_code TEXT NOT NULL UNIQUE,
    payment_id INTEGER NOT NULL REFERENCES payments(id) ON DELETE CASCADE,
    order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    direction TEXT NOT NULL CHECK (direction IN ('buyer_to_fpo', 'fpo_to_farmer')),
    farmer_id INTEGER REFERENCES farmers(id) ON DELETE SET NULL,
    buyer_id INTEGER REFERENCES buyers(id) ON DELETE SET NULL,
    payment_stage TEXT NOT NULL DEFAULT 'partial' CHECK (payment_stage IN ('advance', 'partial', 'final')),
    amount REAL NOT NULL CHECK (amount > 0),
    payment_mode TEXT NOT NULL DEFAULT 'bank_transfer_tracked',
    transaction_reference TEXT,
    payment_date TEXT NOT NULL,
    recorded_by_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    recorded_by_name TEXT NOT NULL,
    notes TEXT,
    is_demo INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS farmer_settlements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    payment_id INTEGER NOT NULL REFERENCES payments(id) ON DELETE CASCADE,
    order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    farmer_id INTEGER NOT NULL REFERENCES farmers(id) ON DELETE CASCADE,
    allocated_quantity_kg REAL NOT NULL DEFAULT 0 CHECK (allocated_quantity_kg >= 0),
    gross_share_amount REAL NOT NULL CHECK (gross_share_amount >= 0),
    deducted_expenses_amount REAL NOT NULL DEFAULT 0 CHECK (deducted_expenses_amount >= 0),
    net_payable_amount REAL NOT NULL CHECK (net_payable_amount >= 0),
    paid_to_farmer_amount REAL NOT NULL DEFAULT 0 CHECK (paid_to_farmer_amount >= 0),
    pending_farmer_amount REAL NOT NULL DEFAULT 0 CHECK (pending_farmer_amount >= 0),
    settlement_status TEXT NOT NULL DEFAULT 'pending' CHECK (settlement_status IN ('pending', 'partial', 'paid')),
    notes TEXT,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (payment_id, farmer_id)
);

CREATE TABLE IF NOT EXISTS payment_reminders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    payment_id INTEGER NOT NULL REFERENCES payments(id) ON DELETE CASCADE,
    order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    target_role TEXT NOT NULL CHECK (target_role IN ('buyer', 'farmer')),
    target_id INTEGER,
    amount_due REAL NOT NULL CHECK (amount_due > 0),
    due_date TEXT,
    message TEXT NOT NULL,
    reminder_status TEXT NOT NULL DEFAULT 'sent' CHECK (reminder_status IN ('sent', 'acknowledged')),
    created_by_name TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
