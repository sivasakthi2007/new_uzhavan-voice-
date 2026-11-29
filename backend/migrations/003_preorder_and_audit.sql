-- ============================================================
-- UZHAVAN360 — P0-A: Complete Pre-Order Lifecycle & Audit History
-- ============================================================

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS harvest_listings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    listing_code TEXT NOT NULL UNIQUE,
    farmer_id INTEGER NOT NULL REFERENCES farmers(id) ON DELETE CASCADE,
    farm_id INTEGER REFERENCES farms(id) ON DELETE SET NULL,
    crop_id INTEGER REFERENCES crops(id) ON DELETE SET NULL,
    crop_name TEXT NOT NULL,
    crop_name_ta TEXT,
    variety TEXT,
    quality_grade TEXT NOT NULL DEFAULT 'A',
    expected_harvest_date TEXT NOT NULL,
    harvest_location TEXT NOT NULL,
    district TEXT NOT NULL,
    total_available_kg REAL NOT NULL CHECK (total_available_kg > 0),
    booked_quantity_kg REAL NOT NULL DEFAULT 0 CHECK (booked_quantity_kg >= 0),
    remaining_quantity_kg REAL NOT NULL CHECK (remaining_quantity_kg >= 0),
    reference_market_price_per_kg REAL,
    expected_price_per_kg REAL NOT NULL CHECK (expected_price_per_kg > 0),
    listing_status TEXT NOT NULL DEFAULT 'open'
        CHECK (listing_status IN ('open', 'partially_booked', 'fully_booked', 'closed', 'cancelled')),
    notes TEXT,
    is_demo INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS pre_order_bookings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    booking_code TEXT NOT NULL UNIQUE,
    harvest_listing_id INTEGER NOT NULL REFERENCES harvest_listings(id) ON DELETE CASCADE,
    buyer_id INTEGER NOT NULL REFERENCES buyers(id) ON DELETE CASCADE,
    farmer_id INTEGER NOT NULL REFERENCES farmers(id) ON DELETE CASCADE,
    buyer_requirement_id INTEGER REFERENCES buyer_requirements(id) ON DELETE SET NULL,
    requested_quantity_kg REAL NOT NULL CHECK (requested_quantity_kg > 0),
    reserved_quantity_kg REAL NOT NULL DEFAULT 0 CHECK (reserved_quantity_kg >= 0),
    agreed_quantity_kg REAL,
    reference_market_price_per_kg REAL,
    initial_offer_price_per_kg REAL NOT NULL CHECK (initial_offer_price_per_kg > 0),
    current_offer_price_per_kg REAL NOT NULL CHECK (current_offer_price_per_kg > 0),
    agreed_price_per_kg REAL,
    booking_status TEXT NOT NULL DEFAULT 'requested'
        CHECK (booking_status IN ('requested', 'negotiating', 'confirmed', 'cancelled', 'converted_to_order')),
    last_offered_by TEXT NOT NULL DEFAULT 'buyer',
    delivery_location TEXT NOT NULL,
    expected_delivery_date TEXT,
    converted_order_id INTEGER REFERENCES orders(id) ON DELETE SET NULL,
    idempotency_key TEXT UNIQUE,
    cancellation_reason TEXT,
    notes TEXT,
    is_demo INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS negotiation_offers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    booking_id INTEGER NOT NULL REFERENCES pre_order_bookings(id) ON DELETE CASCADE,
    offered_by_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    offered_by_role TEXT NOT NULL,
    offered_by_name TEXT NOT NULL,
    offer_type TEXT NOT NULL CHECK (offer_type IN ('initial_offer', 'counter_offer', 'confirmation', 'cancellation', 'conversion')),
    proposed_quantity_kg REAL NOT NULL CHECK (proposed_quantity_kg > 0),
    proposed_price_per_kg REAL NOT NULL CHECK (proposed_price_per_kg > 0),
    message TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS audit_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_type TEXT NOT NULL,
    entity_id INTEGER NOT NULL,
    action TEXT NOT NULL,
    actor_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    actor_role TEXT NOT NULL,
    actor_name TEXT NOT NULL,
    details_json TEXT NOT NULL DEFAULT '{}',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
