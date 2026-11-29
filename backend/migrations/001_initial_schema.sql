-- ============================================================
-- UZHAVAN360 — Initial Relational Schema (21 Core Tables)
-- Compatible with SQLite (local dev) and adaptable to PostgreSQL
-- ============================================================

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    email TEXT UNIQUE,
    phone TEXT UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('farmer', 'fpo_staff', 'expert', 'admin')),
    full_name TEXT NOT NULL,
    preferred_language TEXT NOT NULL DEFAULT 'ta',
    is_active INTEGER NOT NULL DEFAULT 1,
    is_demo INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS farmers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    full_name TEXT NOT NULL,
    tamil_name TEXT,
    phone TEXT NOT NULL UNIQUE,
    village TEXT NOT NULL,
    taluk TEXT,
    district TEXT NOT NULL,
    state TEXT NOT NULL DEFAULT 'Tamil Nadu',
    preferred_language TEXT NOT NULL DEFAULT 'ta',
    fpo_member_code TEXT UNIQUE,
    is_active INTEGER NOT NULL DEFAULT 1,
    is_demo INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS farms (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    farmer_id INTEGER NOT NULL REFERENCES farmers(id) ON DELETE CASCADE,
    farm_name TEXT NOT NULL,
    village TEXT NOT NULL,
    district TEXT NOT NULL,
    total_area_acres REAL NOT NULL DEFAULT 1.0,
    soil_type TEXT,
    irrigation_source TEXT,
    latitude REAL,
    longitude REAL,
    is_demo INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS crops (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    farm_id INTEGER NOT NULL REFERENCES farms(id) ON DELETE CASCADE,
    farmer_id INTEGER NOT NULL REFERENCES farmers(id) ON DELETE CASCADE,
    crop_name TEXT NOT NULL,
    crop_name_ta TEXT,
    variety TEXT,
    area_acres REAL NOT NULL DEFAULT 1.0,
    sowing_date TEXT,
    crop_stage TEXT,
    expected_harvest_date TEXT,
    irrigation_method TEXT,
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'harvested', 'archived')),
    notes TEXT,
    is_demo INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS conversations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    farmer_id INTEGER NOT NULL REFERENCES farmers(id) ON DELETE CASCADE,
    crop_id INTEGER REFERENCES crops(id) ON DELETE SET NULL,
    support_case_id INTEGER,
    title TEXT NOT NULL,
    current_intent TEXT NOT NULL DEFAULT 'unknown',
    language_detected TEXT NOT NULL DEFAULT 'ta',
    extracted_entities_json TEXT NOT NULL DEFAULT '{}',
    questions_asked_json TEXT NOT NULL DEFAULT '[]',
    missing_information_json TEXT NOT NULL DEFAULT '[]',
    last_question_field TEXT,
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'resolved', 'escalated', 'archived')),
    is_demo INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS conversation_messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id INTEGER NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    sender TEXT NOT NULL CHECK (sender IN ('farmer', 'assistant', 'system')),
    original_text TEXT NOT NULL,
    normalized_text TEXT,
    detected_language TEXT,
    intent TEXT,
    confidence REAL DEFAULT 0.0,
    entities_json TEXT NOT NULL DEFAULT '{}',
    nlp_provider_used TEXT,
    safety_payload_json TEXT,
    citations_json TEXT NOT NULL DEFAULT '[]',
    audio_meta_json TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS support_cases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_code TEXT NOT NULL UNIQUE,
    farmer_id INTEGER NOT NULL REFERENCES farmers(id) ON DELETE CASCADE,
    farm_id INTEGER REFERENCES farms(id) ON DELETE SET NULL,
    crop_id INTEGER REFERENCES crops(id) ON DELETE SET NULL,
    conversation_id INTEGER REFERENCES conversations(id) ON DELETE SET NULL,
    crop_name TEXT NOT NULL,
    problem_title TEXT NOT NULL,
    original_message TEXT NOT NULL,
    transcript TEXT,
    normalized_summary TEXT,
    extracted_details_json TEXT NOT NULL DEFAULT '{}',
    symptoms_json TEXT NOT NULL DEFAULT '[]',
    follow_up_answers_json TEXT NOT NULL DEFAULT '{}',
    verified_guidance_summary TEXT,
    requires_expert INTEGER NOT NULL DEFAULT 0,
    priority TEXT NOT NULL DEFAULT 'medium' CHECK (priority IN ('low', 'medium', 'high', 'critical')),
    status TEXT NOT NULL DEFAULT 'New' CHECK (status IN ('New', 'Under Review', 'Assigned', 'Waiting for Farmer', 'Resolved')),
    is_demo INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS case_updates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    support_case_id INTEGER NOT NULL REFERENCES support_cases(id) ON DELETE CASCADE,
    author_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    author_role TEXT NOT NULL CHECK (author_role IN ('farmer', 'fpo_staff', 'expert', 'system')),
    author_name TEXT NOT NULL,
    update_type TEXT NOT NULL CHECK (update_type IN ('status_change', 'internal_note', 'farmer_followup', 'expert_advice', 'assignment', 'guidance')),
    message TEXT NOT NULL,
    is_internal INTEGER NOT NULL DEFAULT 0,
    previous_status TEXT,
    new_status TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS experts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    full_name TEXT NOT NULL,
    tamil_name TEXT,
    specialization TEXT NOT NULL,
    organization TEXT NOT NULL,
    phone TEXT NOT NULL,
    email TEXT,
    district_coverage TEXT NOT NULL,
    languages_json TEXT NOT NULL DEFAULT '["ta", "en"]',
    availability_status TEXT NOT NULL DEFAULT 'available' CHECK (availability_status IN ('available', 'busy', 'offline')),
    is_demo INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS expert_assignments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    support_case_id INTEGER NOT NULL REFERENCES support_cases(id) ON DELETE CASCADE,
    expert_id INTEGER NOT NULL REFERENCES experts(id) ON DELETE CASCADE,
    assigned_by_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    assignment_notes TEXT,
    expert_recommendation TEXT,
    status TEXT NOT NULL DEFAULT 'assigned' CHECK (status IN ('assigned', 'in_progress', 'completed', 'reassigned')),
    assigned_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    responded_at TIMESTAMP
);

CREATE TABLE IF NOT EXISTS knowledge_documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    doc_code TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    title_ta TEXT,
    issuing_organization TEXT NOT NULL,
    source_url TEXT NOT NULL,
    crop TEXT NOT NULL,
    topic TEXT NOT NULL,
    language TEXT NOT NULL DEFAULT 'en',
    publication_date TEXT NOT NULL,
    verification_status TEXT NOT NULL DEFAULT 'verified' CHECK (verification_status IN ('verified', 'expert_reviewed', 'draft')),
    content TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS knowledge_chunks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id INTEGER NOT NULL REFERENCES knowledge_documents(id) ON DELETE CASCADE,
    chunk_index INTEGER NOT NULL,
    chunk_text TEXT NOT NULL,
    keywords_json TEXT NOT NULL DEFAULT '[]',
    embedding_json TEXT NOT NULL DEFAULT '[]',
    token_count INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS aggregation_groups (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    group_code TEXT NOT NULL UNIQUE,
    crop_name TEXT NOT NULL,
    variety TEXT,
    village TEXT NOT NULL,
    district TEXT NOT NULL,
    target_quantity_kg REAL NOT NULL DEFAULT 0.0,
    collected_quantity_kg REAL NOT NULL DEFAULT 0.0,
    target_harvest_date TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'planning' CHECK (status IN ('planning', 'collecting', 'ready', 'dispatched', 'completed')),
    notes TEXT,
    is_demo INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS aggregation_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    aggregation_group_id INTEGER NOT NULL REFERENCES aggregation_groups(id) ON DELETE CASCADE,
    farmer_id INTEGER NOT NULL REFERENCES farmers(id) ON DELETE CASCADE,
    crop_id INTEGER REFERENCES crops(id) ON DELETE SET NULL,
    expected_quantity_kg REAL NOT NULL DEFAULT 0.0,
    committed_quantity_kg REAL NOT NULL DEFAULT 0.0,
    harvest_date TEXT,
    grade TEXT DEFAULT 'A',
    status TEXT NOT NULL DEFAULT 'pledged' CHECK (status IN ('pledged', 'harvested', 'delivered_to_fpo')),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS buyers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    organization_name TEXT NOT NULL,
    contact_person TEXT NOT NULL,
    phone TEXT NOT NULL,
    email TEXT,
    buyer_type TEXT NOT NULL DEFAULT 'wholesaler',
    location TEXT NOT NULL,
    district TEXT NOT NULL,
    verified_status TEXT NOT NULL DEFAULT 'verified',
    is_demo INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS buyer_requirements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    buyer_id INTEGER NOT NULL REFERENCES buyers(id) ON DELETE CASCADE,
    crop_name TEXT NOT NULL,
    variety TEXT,
    quantity_kg REAL NOT NULL,
    delivery_location TEXT NOT NULL,
    buyer_offer_price_per_kg REAL NOT NULL,
    reference_market_price_per_kg REAL,
    confirmed_price_per_kg REAL,
    expected_delivery_date TEXT NOT NULL,
    quality_specs TEXT,
    connection_status TEXT NOT NULL DEFAULT 'open' CHECK (connection_status IN ('open', 'matched', 'negotiating', 'confirmed', 'fulfilled', 'closed')),
    is_demo INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_code TEXT NOT NULL UNIQUE,
    buyer_requirement_id INTEGER REFERENCES buyer_requirements(id) ON DELETE SET NULL,
    buyer_id INTEGER NOT NULL REFERENCES buyers(id) ON DELETE CASCADE,
    aggregation_group_id INTEGER REFERENCES aggregation_groups(id) ON DELETE SET NULL,
    farmer_id INTEGER REFERENCES farmers(id) ON DELETE SET NULL,
    crop_name TEXT NOT NULL,
    quantity_kg REAL NOT NULL,
    agreed_price_per_kg REAL NOT NULL,
    total_amount REAL NOT NULL,
    delivery_location TEXT NOT NULL,
    transport_status TEXT NOT NULL DEFAULT 'pending' CHECK (transport_status IN ('pending', 'scheduled', 'in_transit', 'delivered')),
    order_status TEXT NOT NULL DEFAULT 'created' CHECK (order_status IN ('created', 'confirmed', 'dispatched', 'delivered', 'completed', 'cancelled')),
    is_demo INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS logistics_updates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    location TEXT NOT NULL,
    transport_status TEXT NOT NULL,
    vehicle_info TEXT,
    notes TEXT,
    updated_by TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS payments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    payment_code TEXT NOT NULL UNIQUE,
    order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    farmer_id INTEGER REFERENCES farmers(id) ON DELETE SET NULL,
    buyer_id INTEGER REFERENCES buyers(id) ON DELETE SET NULL,
    total_amount REAL NOT NULL,
    paid_amount REAL NOT NULL DEFAULT 0.0,
    pending_amount REAL NOT NULL DEFAULT 0.0,
    payment_status TEXT NOT NULL DEFAULT 'pending' CHECK (payment_status IN ('pending', 'partial', 'paid', 'on_hold')),
    transaction_reference TEXT,
    payment_mode TEXT DEFAULT 'bank_transfer_tracked',
    payment_date TEXT,
    notes TEXT,
    provider_configured INTEGER NOT NULL DEFAULT 0,
    is_demo INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS sync_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_type TEXT NOT NULL,
    entity_id INTEGER NOT NULL,
    operation TEXT NOT NULL CHECK (operation IN ('create', 'update')),
    payload_json TEXT NOT NULL DEFAULT '{}',
    sync_status TEXT NOT NULL DEFAULT 'local_only' CHECK (sync_status IN ('local_only', 'pending', 'synced', 'failed')),
    retry_count INTEGER NOT NULL DEFAULT 0,
    last_error TEXT,
    remote_target TEXT,
    last_synced_at TIMESTAMP,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS feedback (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    farmer_id INTEGER REFERENCES farmers(id) ON DELETE SET NULL,
    user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    conversation_id INTEGER REFERENCES conversations(id) ON DELETE SET NULL,
    support_case_id INTEGER REFERENCES support_cases(id) ON DELETE SET NULL,
    rating INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
    comment TEXT,
    helpful INTEGER NOT NULL DEFAULT 1,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for common query patterns
CREATE INDEX IF NOT EXISTS idx_farmers_village ON farmers(village);
CREATE INDEX IF NOT EXISTS idx_farmers_district ON farmers(district);
CREATE INDEX IF NOT EXISTS idx_farms_farmer_id ON farms(farmer_id);
CREATE INDEX IF NOT EXISTS idx_crops_farmer_id ON crops(farmer_id);
CREATE INDEX IF NOT EXISTS idx_crops_crop_name ON crops(crop_name);
CREATE INDEX IF NOT EXISTS idx_conversations_farmer_id ON conversations(farmer_id);
CREATE INDEX IF NOT EXISTS idx_conv_messages_conv_id ON conversation_messages(conversation_id);
CREATE INDEX IF NOT EXISTS idx_support_cases_farmer_id ON support_cases(farmer_id);
CREATE INDEX IF NOT EXISTS idx_support_cases_status ON support_cases(status);
CREATE INDEX IF NOT EXISTS idx_support_cases_code ON support_cases(case_code);
CREATE INDEX IF NOT EXISTS idx_case_updates_case_id ON case_updates(support_case_id);
CREATE INDEX IF NOT EXISTS idx_expert_assignments_case_id ON expert_assignments(support_case_id);
CREATE INDEX IF NOT EXISTS idx_expert_assignments_expert_id ON expert_assignments(expert_id);
CREATE INDEX IF NOT EXISTS idx_knowledge_docs_crop ON knowledge_documents(crop);
CREATE INDEX IF NOT EXISTS idx_knowledge_chunks_doc_id ON knowledge_chunks(document_id);
CREATE INDEX IF NOT EXISTS idx_agg_items_group_id ON aggregation_items(aggregation_group_id);
CREATE INDEX IF NOT EXISTS idx_buyer_req_crop ON buyer_requirements(crop_name);
CREATE INDEX IF NOT EXISTS idx_orders_status ON orders(order_status);
CREATE INDEX IF NOT EXISTS idx_payments_order_id ON payments(order_id);
CREATE INDEX IF NOT EXISTS idx_sync_records_status ON sync_records(sync_status);
