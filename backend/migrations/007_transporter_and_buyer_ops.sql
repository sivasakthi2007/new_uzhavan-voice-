-- ============================================================
-- UZHAVAN360 — P0-E & P0-F Foundation:
-- Extend users.role CHECK constraint to allow 'buyer' and 'transporter',
-- add buyers.user_id, and create transporters, vehicles, and transport_jobs.
-- ============================================================

PRAGMA foreign_keys = OFF;

CREATE TABLE users_v2 (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    email TEXT UNIQUE,
    phone TEXT UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('farmer', 'fpo_staff', 'expert', 'admin', 'buyer', 'transporter')),
    full_name TEXT NOT NULL,
    preferred_language TEXT NOT NULL DEFAULT 'ta',
    is_active INTEGER NOT NULL DEFAULT 1,
    is_demo INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO users_v2 (
    id, username, email, phone, password_hash, role, full_name,
    preferred_language, is_active, is_demo, created_at, updated_at
)
SELECT
    id, username, email, phone, password_hash, role, full_name,
    preferred_language, is_active, is_demo, created_at, updated_at
FROM users;

DROP TABLE users;
ALTER TABLE users_v2 RENAME TO users;

PRAGMA foreign_keys = ON;

ALTER TABLE buyers ADD COLUMN user_id INTEGER REFERENCES users(id) ON DELETE SET NULL;

CREATE TABLE IF NOT EXISTS transporters (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    transporter_code TEXT NOT NULL UNIQUE,
    full_name TEXT NOT NULL,
    organization_name TEXT,
    phone TEXT NOT NULL UNIQUE,
    district TEXT NOT NULL,
    license_number TEXT,
    verification_status TEXT NOT NULL DEFAULT 'pending' CHECK (verification_status IN ('pending', 'verified', 'rejected')),
    is_active INTEGER NOT NULL DEFAULT 1,
    is_demo INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS vehicles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    transporter_id INTEGER NOT NULL REFERENCES transporters(id) ON DELETE CASCADE,
    vehicle_number TEXT NOT NULL UNIQUE,
    vehicle_type TEXT NOT NULL CHECK (vehicle_type IN ('tractor', 'mini_truck', 'lorry', 'tempo')),
    capacity_kg REAL NOT NULL CHECK (capacity_kg > 0),
    availability_status TEXT NOT NULL DEFAULT 'available' CHECK (availability_status IN ('available', 'assigned', 'maintenance')),
    notes TEXT,
    is_demo INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS transport_jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_code TEXT NOT NULL UNIQUE,
    order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    transporter_id INTEGER REFERENCES transporters(id) ON DELETE SET NULL,
    vehicle_id INTEGER REFERENCES vehicles(id) ON DELETE SET NULL,
    pickup_location TEXT NOT NULL,
    drop_location TEXT NOT NULL,
    scheduled_pickup_at TEXT,
    cargo_weight_kg REAL NOT NULL CHECK (cargo_weight_kg > 0),
    estimated_transport_cost REAL NOT NULL DEFAULT 0 CHECK (estimated_transport_cost >= 0),
    actual_transport_cost REAL NOT NULL DEFAULT 0 CHECK (actual_transport_cost >= 0),
    job_status TEXT NOT NULL DEFAULT 'requested'
        CHECK (job_status IN ('requested', 'vehicle_assigned', 'pickup_scheduled', 'loading_confirmed', 'in_transit', 'delivered', 'cancelled')),
    loading_confirmed_at TEXT,
    dispatched_at TEXT,
    delivered_at TEXT,
    driver_notes TEXT,
    is_demo INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
