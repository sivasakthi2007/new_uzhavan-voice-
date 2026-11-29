-- ============================================================
-- UZHAVAN360 — Unified Voice IVR & Inclusive Multi-Channel Support
-- Reversible migration: tables & user IVR/consent columns
-- ============================================================

PRAGMA foreign_keys = ON;

ALTER TABLE users ADD COLUMN ivr_pin_hash TEXT;
ALTER TABLE users ADD COLUMN ivr_pin_attempts INTEGER NOT NULL DEFAULT 0;
ALTER TABLE users ADD COLUMN ivr_pin_locked_until TIMESTAMP;
ALTER TABLE users ADD COLUMN sms_consent INTEGER NOT NULL DEFAULT 1;
ALTER TABLE users ADD COLUMN voice_consent INTEGER NOT NULL DEFAULT 1;

CREATE TABLE IF NOT EXISTS ivr_call_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_code TEXT NOT NULL UNIQUE,
    external_call_sid TEXT UNIQUE,
    provider_name TEXT NOT NULL DEFAULT 'simulator_local',
    caller_phone_raw TEXT NOT NULL,
    caller_phone_normalized TEXT NOT NULL,
    called_number TEXT,
    channel_mode TEXT NOT NULL DEFAULT 'simulator' CHECK (channel_mode IN ('simulator', 'pstn_webhook', 'missed_call_callback')),
    user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    farmer_id INTEGER REFERENCES farmers(id) ON DELETE SET NULL,
    buyer_id INTEGER REFERENCES buyers(id) ON DELETE SET NULL,
    fpo_officer_id INTEGER REFERENCES fpo_officers(id) ON DELETE SET NULL,
    caller_role TEXT NOT NULL DEFAULT 'unknown',
    language TEXT NOT NULL DEFAULT 'ta',
    is_authenticated INTEGER NOT NULL DEFAULT 0,
    pin_verified INTEGER NOT NULL DEFAULT 0,
    current_menu TEXT NOT NULL DEFAULT 'welcome',
    current_step TEXT NOT NULL DEFAULT 'root',
    previous_menu TEXT,
    state_data_json TEXT NOT NULL DEFAULT '{}',
    session_status TEXT NOT NULL DEFAULT 'active' CHECK (session_status IN ('active', 'completed', 'abandoned', 'transferred_to_human', 'failed')),
    last_prompt_ta TEXT,
    last_prompt_en TEXT,
    ended_reason TEXT,
    is_demo INTEGER NOT NULL DEFAULT 0,
    started_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    last_activity_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    ended_at TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_ivr_sessions_phone ON ivr_call_sessions(caller_phone_normalized);
CREATE INDEX IF NOT EXISTS idx_ivr_sessions_status ON ivr_call_sessions(session_status);

CREATE TABLE IF NOT EXISTS ivr_interaction_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL REFERENCES ivr_call_sessions(id) ON DELETE CASCADE,
    turn_number INTEGER NOT NULL DEFAULT 1,
    menu_state TEXT NOT NULL,
    step_state TEXT NOT NULL,
    dtmf_input TEXT,
    speech_transcript TEXT,
    prompt_ta TEXT NOT NULL,
    prompt_en TEXT,
    action_taken TEXT,
    linked_entity_type TEXT,
    linked_entity_id INTEGER,
    audio_mode TEXT NOT NULL DEFAULT 'text_with_browser_tts_fallback',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_ivr_logs_session ON ivr_interaction_logs(session_id);

CREATE TABLE IF NOT EXISTS telephony_webhook_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    provider_name TEXT NOT NULL,
    event_type TEXT NOT NULL,
    provider_event_id TEXT UNIQUE,
    caller_phone_normalized TEXT,
    signature_valid INTEGER NOT NULL DEFAULT 1,
    processing_status TEXT NOT NULL DEFAULT 'processed' CHECK (processing_status IN ('processed', 'duplicate_ignored', 'rejected', 'failed')),
    payload_json TEXT NOT NULL DEFAULT '{}',
    error_message TEXT,
    received_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS callback_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    request_code TEXT NOT NULL UNIQUE,
    source_channel TEXT NOT NULL CHECK (source_channel IN ('missed_call', 'ivr_menu', 'web_support', 'swipe_to_call', 'sms')),
    caller_phone_raw TEXT NOT NULL,
    caller_phone_normalized TEXT NOT NULL,
    farmer_id INTEGER REFERENCES farmers(id) ON DELETE SET NULL,
    buyer_id INTEGER REFERENCES buyers(id) ON DELETE SET NULL,
    support_case_id INTEGER REFERENCES support_cases(id) ON DELETE SET NULL,
    assigned_officer_id INTEGER REFERENCES fpo_officers(id) ON DELETE SET NULL,
    assigned_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    district TEXT,
    preferred_language TEXT NOT NULL DEFAULT 'ta',
    reason_category TEXT NOT NULL DEFAULT 'general_support',
    notes TEXT,
    priority TEXT NOT NULL DEFAULT 'medium' CHECK (priority IN ('low', 'medium', 'high', 'urgent')),
    callback_status TEXT NOT NULL DEFAULT 'pending' CHECK (callback_status IN ('pending', 'assigned', 'calling', 'completed', 'retry_scheduled', 'escalated', 'cancelled')),
    attempt_count INTEGER NOT NULL DEFAULT 0,
    max_attempts INTEGER NOT NULL DEFAULT 3,
    next_retry_at TIMESTAMP,
    idempotency_key TEXT UNIQUE,
    is_demo INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    resolved_at TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_callback_status ON callback_requests(callback_status);
CREATE INDEX IF NOT EXISTS idx_callback_phone ON callback_requests(caller_phone_normalized);

CREATE TABLE IF NOT EXISTS call_attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    callback_request_id INTEGER NOT NULL REFERENCES callback_requests(id) ON DELETE CASCADE,
    attempt_number INTEGER NOT NULL DEFAULT 1,
    staff_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    staff_name TEXT NOT NULL,
    call_outcome TEXT NOT NULL CHECK (call_outcome IN ('initiated', 'connected', 'no_answer', 'busy', 'switched_off', 'wrong_number', 'resolved')),
    duration_seconds INTEGER,
    summary TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS sms_message_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    message_code TEXT NOT NULL UNIQUE,
    recipient_phone_raw TEXT NOT NULL,
    recipient_phone_normalized TEXT NOT NULL,
    farmer_id INTEGER REFERENCES farmers(id) ON DELETE SET NULL,
    user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    template_key TEXT NOT NULL,
    language TEXT NOT NULL DEFAULT 'ta',
    message_body TEXT NOT NULL,
    provider_name TEXT NOT NULL DEFAULT 'simulator_local',
    provider_message_id TEXT,
    delivery_status TEXT NOT NULL DEFAULT 'simulated_queued' CHECK (delivery_status IN ('simulated_queued', 'provider_not_configured', 'queued_with_provider', 'sent', 'delivered', 'failed', 'skipped_no_consent')),
    related_entity_type TEXT,
    related_entity_id INTEGER,
    error_message TEXT,
    is_demo INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_sms_phone ON sms_message_logs(recipient_phone_normalized);
CREATE INDEX IF NOT EXISTS idx_sms_status ON sms_message_logs(delivery_status);
