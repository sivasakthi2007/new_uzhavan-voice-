-- ============================================================
-- UZHAVAN360 — Farm Resources & Harvest Records
-- Supports Seeds, Fertilizers, Sprayers, Tractors, Irrigation Equipment
-- and structured post-harvest yield & storage records.
-- ============================================================

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS farm_resources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    farmer_id INTEGER REFERENCES farmers(id) ON DELETE CASCADE,
    farm_id INTEGER REFERENCES farms(id) ON DELETE SET NULL,
    category TEXT NOT NULL CHECK (category IN ('inputs', 'machinery', 'irrigation')),
    subcategory TEXT NOT NULL,
    item_name TEXT NOT NULL,
    item_name_ta TEXT,
    ownership_type TEXT NOT NULL DEFAULT 'farmer_owned' CHECK (ownership_type IN ('farmer_owned', 'fpo_shared', 'rented')),
    quantity_label TEXT NOT NULL DEFAULT '1 unit',
    condition_status TEXT NOT NULL DEFAULT 'good' CHECK (condition_status IN ('good', 'needs_service', 'in_use')),
    availability_status TEXT NOT NULL DEFAULT 'available' CHECK (availability_status IN ('available', 'in_use', 'requested')),
    notes TEXT,
    is_demo INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS harvest_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    farmer_id INTEGER NOT NULL REFERENCES farmers(id) ON DELETE CASCADE,
    farm_id INTEGER REFERENCES farms(id) ON DELETE SET NULL,
    crop_id INTEGER REFERENCES crops(id) ON DELETE SET NULL,
    crop_name TEXT NOT NULL,
    variety TEXT,
    harvest_date TEXT NOT NULL,
    quantity_kg REAL NOT NULL,
    quality_grade TEXT NOT NULL DEFAULT 'A',
    storage_location TEXT,
    notes TEXT,
    is_demo INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
