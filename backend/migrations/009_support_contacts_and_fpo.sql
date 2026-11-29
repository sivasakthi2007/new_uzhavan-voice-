-- ============================================================
-- UZHAVAN360 — P1+ Swipe to Call: FPO Officers & Local Support Network
-- ============================================================

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS fpo_officers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    fpo_code TEXT NOT NULL UNIQUE,
    fpo_name TEXT NOT NULL,
    officer_name TEXT NOT NULL,
    role_title TEXT NOT NULL,
    phone TEXT NOT NULL,
    district TEXT NOT NULL,
    taluk TEXT,
    verification_status TEXT NOT NULL DEFAULT 'pending' CHECK (verification_status IN ('pending', 'verified', 'suspended')),
    availability_status TEXT,
    is_active INTEGER NOT NULL DEFAULT 1,
    is_demo INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

ALTER TABLE farmers ADD COLUMN assigned_fpo_officer_id INTEGER REFERENCES fpo_officers(id) ON DELETE SET NULL;

CREATE TABLE IF NOT EXISTS local_support_contacts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    service_type TEXT NOT NULL CHECK (service_type IN ('tractor_operator', 'farm_worker', 'equipment_provider', 'agri_support')),
    service_label_ta TEXT NOT NULL,
    service_label_en TEXT NOT NULL,
    name TEXT NOT NULL,
    organization TEXT,
    phone TEXT NOT NULL,
    village TEXT NOT NULL,
    taluk TEXT,
    district TEXT NOT NULL,
    verification_status TEXT NOT NULL DEFAULT 'pending' CHECK (verification_status IN ('pending', 'verified', 'suspended')),
    availability_status TEXT,
    notes TEXT,
    is_active INTEGER NOT NULL DEFAULT 1,
    is_demo INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
