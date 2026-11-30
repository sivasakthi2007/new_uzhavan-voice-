-- =============================================================================
-- UZHAVAN360 Migration 202611290006: Non-Destructive Schema Reconciliation
-- =============================================================================
-- Purpose:
--   Align all 45 live public tables with backend/app/models/entities.py without
--   dropping, truncating, renaming, or recreating any existing table or column.
-- Preconditions:
--   1. Existing migrations 202611290001..0005 are already applied.
--   2. A full database snapshot/backup has been taken before execution.
-- Data Impact:
--   Zero data loss. Existing columns and BIGINT primary/foreign keys remain intact.
--   Six conflicting NOT NULL constraints are relaxed because ORM models allow NULL
--   (e.g., email-only Supabase Auth users have phone=NULL).
-- Rollback Plan:
--   Drop newly added columns if unused, and re-apply NOT NULL only after
--   verifying zero NULL rows exist in those columns.
-- =============================================================================

BEGIN;

-- 1. Relax conflicting NOT NULL constraints (verified ORM nullable=True)
ALTER TABLE public.users ALTER COLUMN phone DROP NOT NULL;          -- Required for email-only Supabase Auth users
ALTER TABLE public.farmers ALTER COLUMN phone DROP NOT NULL;        -- Required when Supabase user has email only
ALTER TABLE public.farmers ALTER COLUMN village DROP NOT NULL;      -- Avoids fabricating placeholder village
ALTER TABLE public.farmers ALTER COLUMN district DROP NOT NULL;     -- Avoids fabricating placeholder district
ALTER TABLE public.farms ALTER COLUMN irrigation_source DROP NOT NULL; -- ORM Farm.irrigation_source is Optional[str]
ALTER TABLE public.farms ALTER COLUMN soil_type DROP NOT NULL;         -- ORM Farm.soil_type is Optional[str]
ALTER TABLE public.crops ALTER COLUMN crop_stage DROP NOT NULL;        -- ORM Crop.crop_stage is Optional[str]
ALTER TABLE public.farm_resources ALTER COLUMN farmer_id DROP NOT NULL; -- ORM FarmResource.farmer_id is Optional[int]
ALTER TABLE public.feedback ALTER COLUMN comment DROP NOT NULL;        -- ORM Feedback.comment is Optional[str]

-- 2. Add missing ORM columns non-destructively (preserving all existing live columns)
ALTER TABLE public.aggregation_groups
  ADD COLUMN IF NOT EXISTS group_code VARCHAR(60),
  ADD COLUMN IF NOT EXISTS village VARCHAR(150),
  ADD COLUMN IF NOT EXISTS collected_quantity_kg DOUBLE PRECISION DEFAULT 0.0,
  ADD COLUMN IF NOT EXISTS target_harvest_date VARCHAR(30);

ALTER TABLE public.aggregation_items
  ADD COLUMN IF NOT EXISTS expected_quantity_kg DOUBLE PRECISION DEFAULT 0.0,
  ADD COLUMN IF NOT EXISTS moisture_pct DOUBLE PRECISION,
  ADD COLUMN IF NOT EXISTS allocated_quantity_kg DOUBLE PRECISION DEFAULT 0.0,
  ADD COLUMN IF NOT EXISTS inspector_notes TEXT,
  ADD COLUMN IF NOT EXISTS harvest_date VARCHAR(30),
  ADD COLUMN IF NOT EXISTS grade VARCHAR(20);

ALTER TABLE public.buyers
  ADD COLUMN IF NOT EXISTS organization_name VARCHAR(200),
  ADD COLUMN IF NOT EXISTS email VARCHAR(200),
  ADD COLUMN IF NOT EXISTS location VARCHAR(150),
  ADD COLUMN IF NOT EXISTS verified_status VARCHAR(30) DEFAULT 'pending',
  ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ DEFAULT NOW();

ALTER TABLE public.call_attempts
  ADD COLUMN IF NOT EXISTS staff_user_id BIGINT REFERENCES public.users(id) ON DELETE SET NULL,
  ADD COLUMN IF NOT EXISTS staff_name VARCHAR(180),
  ADD COLUMN IF NOT EXISTS call_outcome VARCHAR(40),
  ADD COLUMN IF NOT EXISTS duration_seconds INTEGER DEFAULT 0,
  ADD COLUMN IF NOT EXISTS summary TEXT;

ALTER TABLE public.callback_requests
  ADD COLUMN IF NOT EXISTS buyer_id BIGINT REFERENCES public.buyers(id) ON DELETE SET NULL,
  ADD COLUMN IF NOT EXISTS assigned_user_id BIGINT REFERENCES public.users(id) ON DELETE SET NULL,
  ADD COLUMN IF NOT EXISTS preferred_language VARCHAR(10) DEFAULT 'ta',
  ADD COLUMN IF NOT EXISTS reason_category VARCHAR(80),
  ADD COLUMN IF NOT EXISTS idempotency_key VARCHAR(120),
  ADD COLUMN IF NOT EXISTS is_demo BOOLEAN DEFAULT FALSE,
  ADD COLUMN IF NOT EXISTS resolved_at TIMESTAMPTZ;

ALTER TABLE public.case_updates
  ADD COLUMN IF NOT EXISTS author_user_id BIGINT REFERENCES public.users(id) ON DELETE SET NULL,
  ADD COLUMN IF NOT EXISTS author_role VARCHAR(30),
  ADD COLUMN IF NOT EXISTS author_name VARCHAR(180),
  ADD COLUMN IF NOT EXISTS is_internal BOOLEAN DEFAULT FALSE,
  ADD COLUMN IF NOT EXISTS previous_status VARCHAR(40),
  ADD COLUMN IF NOT EXISTS new_status VARCHAR(40);

ALTER TABLE public.conversations
  ADD COLUMN IF NOT EXISTS support_case_id BIGINT REFERENCES public.support_cases(id) ON DELETE SET NULL,
  ADD COLUMN IF NOT EXISTS title VARCHAR(220),
  ADD COLUMN IF NOT EXISTS current_intent VARCHAR(80),
  ADD COLUMN IF NOT EXISTS last_question_field VARCHAR(80),
  ADD COLUMN IF NOT EXISTS status VARCHAR(30) DEFAULT 'active',
  ADD COLUMN IF NOT EXISTS is_demo BOOLEAN DEFAULT FALSE;

ALTER TABLE public.conversation_messages
  ADD COLUMN IF NOT EXISTS original_text TEXT,
  ADD COLUMN IF NOT EXISTS detected_language VARCHAR(30),
  ADD COLUMN IF NOT EXISTS entities_json TEXT DEFAULT '{}',
  ADD COLUMN IF NOT EXISTS nlp_provider_used VARCHAR(80),
  ADD COLUMN IF NOT EXISTS audio_meta_json TEXT;

ALTER TABLE public.crops
  ADD COLUMN IF NOT EXISTS status VARCHAR(30) DEFAULT 'active',
  ADD COLUMN IF NOT EXISTS is_demo BOOLEAN DEFAULT FALSE;

ALTER TABLE public.crop_ledger_entries
  ADD COLUMN IF NOT EXISTS crop_name VARCHAR(120),
  ADD COLUMN IF NOT EXISTS category VARCHAR(80),
  ADD COLUMN IF NOT EXISTS amount DOUBLE PRECISION DEFAULT 0.0;

ALTER TABLE public.experts
  ADD COLUMN IF NOT EXISTS tamil_name VARCHAR(180),
  ADD COLUMN IF NOT EXISTS email VARCHAR(200),
  ADD COLUMN IF NOT EXISTS district_coverage VARCHAR(200),
  ADD COLUMN IF NOT EXISTS languages_json TEXT DEFAULT '["ta","en"]',
  ADD COLUMN IF NOT EXISTS availability_status VARCHAR(30) DEFAULT 'available',
  ADD COLUMN IF NOT EXISTS is_demo BOOLEAN DEFAULT FALSE,
  ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ DEFAULT NOW();

ALTER TABLE public.expert_assignments
  ADD COLUMN IF NOT EXISTS responded_at TIMESTAMPTZ;

ALTER TABLE public.farms
  ADD COLUMN IF NOT EXISTS latitude DOUBLE PRECISION,
  ADD COLUMN IF NOT EXISTS longitude DOUBLE PRECISION,
  ADD COLUMN IF NOT EXISTS is_demo BOOLEAN DEFAULT FALSE;

ALTER TABLE public.farm_resources
  ADD COLUMN IF NOT EXISTS condition_status VARCHAR(40) DEFAULT 'good';

ALTER TABLE public.farmers
  ADD COLUMN IF NOT EXISTS taluk VARCHAR(150),
  ADD COLUMN IF NOT EXISTS fpo_member_code VARCHAR(50),
  ADD COLUMN IF NOT EXISTS assigned_fpo_officer_id BIGINT REFERENCES public.fpo_officers(id) ON DELETE SET NULL,
  ADD COLUMN IF NOT EXISTS is_active BOOLEAN DEFAULT TRUE;

ALTER TABLE public.farmer_allocations
  ADD COLUMN IF NOT EXISTS aggregation_item_id BIGINT REFERENCES public.aggregation_items(id) ON DELETE SET NULL,
  ADD COLUMN IF NOT EXISTS allocation_status VARCHAR(30) DEFAULT 'allocated',
  ADD COLUMN IF NOT EXISTS notes TEXT;

ALTER TABLE public.farmer_settlements
  ADD COLUMN IF NOT EXISTS payment_id BIGINT REFERENCES public.payments(id) ON DELETE SET NULL,
  ADD COLUMN IF NOT EXISTS allocated_quantity_kg DOUBLE PRECISION DEFAULT 0.0,
  ADD COLUMN IF NOT EXISTS gross_share_amount DOUBLE PRECISION DEFAULT 0.0,
  ADD COLUMN IF NOT EXISTS deducted_expenses_amount DOUBLE PRECISION DEFAULT 0.0,
  ADD COLUMN IF NOT EXISTS net_payable_amount DOUBLE PRECISION DEFAULT 0.0,
  ADD COLUMN IF NOT EXISTS paid_to_farmer_amount DOUBLE PRECISION DEFAULT 0.0,
  ADD COLUMN IF NOT EXISTS pending_farmer_amount DOUBLE PRECISION DEFAULT 0.0,
  ADD COLUMN IF NOT EXISTS notes TEXT;

ALTER TABLE public.feedback
  ADD COLUMN IF NOT EXISTS conversation_id BIGINT REFERENCES public.conversations(id) ON DELETE SET NULL,
  ADD COLUMN IF NOT EXISTS support_case_id BIGINT REFERENCES public.support_cases(id) ON DELETE SET NULL,
  ADD COLUMN IF NOT EXISTS helpful BOOLEAN DEFAULT TRUE;

ALTER TABLE public.fpo_officers
  ADD COLUMN IF NOT EXISTS user_id BIGINT REFERENCES public.users(id) ON DELETE SET NULL,
  ADD COLUMN IF NOT EXISTS fpo_code VARCHAR(60),
  ADD COLUMN IF NOT EXISTS taluk VARCHAR(150),
  ADD COLUMN IF NOT EXISTS verification_status VARCHAR(30) DEFAULT 'verified',
  ADD COLUMN IF NOT EXISTS is_active BOOLEAN DEFAULT TRUE;

ALTER TABLE public.ivr_call_sessions
  ADD COLUMN IF NOT EXISTS external_call_sid VARCHAR(120),
  ADD COLUMN IF NOT EXISTS provider_name VARCHAR(60) DEFAULT 'simulator_local',
  ADD COLUMN IF NOT EXISTS called_number VARCHAR(30),
  ADD COLUMN IF NOT EXISTS channel_mode VARCHAR(40) DEFAULT 'voice_ivr',
  ADD COLUMN IF NOT EXISTS buyer_id BIGINT REFERENCES public.buyers(id) ON DELETE SET NULL,
  ADD COLUMN IF NOT EXISTS fpo_officer_id BIGINT REFERENCES public.fpo_officers(id) ON DELETE SET NULL,
  ADD COLUMN IF NOT EXISTS state_data_json TEXT DEFAULT '{}',
  ADD COLUMN IF NOT EXISTS ended_reason VARCHAR(120),
  ADD COLUMN IF NOT EXISTS is_demo BOOLEAN DEFAULT FALSE,
  ADD COLUMN IF NOT EXISTS last_activity_at TIMESTAMPTZ DEFAULT NOW();

ALTER TABLE public.ivr_interaction_logs
  ADD COLUMN IF NOT EXISTS menu_state VARCHAR(60),
  ADD COLUMN IF NOT EXISTS step_state VARCHAR(80),
  ADD COLUMN IF NOT EXISTS speech_transcript TEXT,
  ADD COLUMN IF NOT EXISTS linked_entity_type VARCHAR(60),
  ADD COLUMN IF NOT EXISTS linked_entity_id BIGINT,
  ADD COLUMN IF NOT EXISTS audio_mode VARCHAR(60) DEFAULT 'dtmf_and_voice';

ALTER TABLE public.knowledge_chunks
  ADD COLUMN IF NOT EXISTS keywords_json TEXT DEFAULT '[]',
  ADD COLUMN IF NOT EXISTS token_count INTEGER DEFAULT 0,
  ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ DEFAULT NOW();

ALTER TABLE public.knowledge_documents
  ADD COLUMN IF NOT EXISTS title_ta VARCHAR(300),
  ADD COLUMN IF NOT EXISTS issuing_organization VARCHAR(200),
  ADD COLUMN IF NOT EXISTS crop VARCHAR(100),
  ADD COLUMN IF NOT EXISTS publication_date VARCHAR(40),
  ADD COLUMN IF NOT EXISTS verification_status VARCHAR(30) DEFAULT 'verified',
  ADD COLUMN IF NOT EXISTS content TEXT,
  ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ DEFAULT NOW();

ALTER TABLE public.local_support_contacts
  ADD COLUMN IF NOT EXISTS service_label_ta VARCHAR(120),
  ADD COLUMN IF NOT EXISTS service_label_en VARCHAR(120),
  ADD COLUMN IF NOT EXISTS name VARCHAR(180),
  ADD COLUMN IF NOT EXISTS organization VARCHAR(180),
  ADD COLUMN IF NOT EXISTS taluk VARCHAR(150),
  ADD COLUMN IF NOT EXISTS verification_status VARCHAR(30) DEFAULT 'verified',
  ADD COLUMN IF NOT EXISTS availability_status VARCHAR(60) DEFAULT 'available',
  ADD COLUMN IF NOT EXISTS is_active BOOLEAN DEFAULT TRUE;

ALTER TABLE public.order_cost_breakdowns
  ADD COLUMN IF NOT EXISTS farmer_id BIGINT REFERENCES public.farmers(id) ON DELETE SET NULL,
  ADD COLUMN IF NOT EXISTS reference_market_price_per_kg DOUBLE PRECISION DEFAULT 0.0,
  ADD COLUMN IF NOT EXISTS buyer_offer_price_per_kg DOUBLE PRECISION DEFAULT 0.0,
  ADD COLUMN IF NOT EXISTS final_agreed_price_per_kg DOUBLE PRECISION DEFAULT 0.0,
  ADD COLUMN IF NOT EXISTS billable_quantity_kg DOUBLE PRECISION DEFAULT 0.0,
  ADD COLUMN IF NOT EXISTS gross_selling_value DOUBLE PRECISION DEFAULT 0.0,
  ADD COLUMN IF NOT EXISTS estimated_transport_cost DOUBLE PRECISION DEFAULT 0.0,
  ADD COLUMN IF NOT EXISTS estimated_loading_cost DOUBLE PRECISION DEFAULT 0.0,
  ADD COLUMN IF NOT EXISTS estimated_commission_cost DOUBLE PRECISION DEFAULT 0.0,
  ADD COLUMN IF NOT EXISTS estimated_storage_cost DOUBLE PRECISION DEFAULT 0.0,
  ADD COLUMN IF NOT EXISTS estimated_wastage_cost DOUBLE PRECISION DEFAULT 0.0,
  ADD COLUMN IF NOT EXISTS estimated_other_expenses DOUBLE PRECISION DEFAULT 0.0,
  ADD COLUMN IF NOT EXISTS estimated_total_expenses DOUBLE PRECISION DEFAULT 0.0,
  ADD COLUMN IF NOT EXISTS estimated_net_return DOUBLE PRECISION DEFAULT 0.0,
  ADD COLUMN IF NOT EXISTS actual_transport_cost DOUBLE PRECISION DEFAULT 0.0,
  ADD COLUMN IF NOT EXISTS actual_loading_cost DOUBLE PRECISION DEFAULT 0.0,
  ADD COLUMN IF NOT EXISTS actual_commission_cost DOUBLE PRECISION DEFAULT 0.0,
  ADD COLUMN IF NOT EXISTS actual_storage_cost DOUBLE PRECISION DEFAULT 0.0,
  ADD COLUMN IF NOT EXISTS wastage_kg DOUBLE PRECISION DEFAULT 0.0,
  ADD COLUMN IF NOT EXISTS actual_wastage_cost DOUBLE PRECISION DEFAULT 0.0,
  ADD COLUMN IF NOT EXISTS actual_other_expenses DOUBLE PRECISION DEFAULT 0.0,
  ADD COLUMN IF NOT EXISTS actual_total_expenses DOUBLE PRECISION DEFAULT 0.0,
  ADD COLUMN IF NOT EXISTS actual_net_return DOUBLE PRECISION DEFAULT 0.0,
  ADD COLUMN IF NOT EXISTS is_finalized BOOLEAN DEFAULT FALSE,
  ADD COLUMN IF NOT EXISTS is_demo BOOLEAN DEFAULT FALSE;

ALTER TABLE public.payment_reminders
  ADD COLUMN IF NOT EXISTS target_role VARCHAR(30),
  ADD COLUMN IF NOT EXISTS target_id BIGINT,
  ADD COLUMN IF NOT EXISTS amount_due DOUBLE PRECISION DEFAULT 0.0,
  ADD COLUMN IF NOT EXISTS due_date VARCHAR(40),
  ADD COLUMN IF NOT EXISTS reminder_status VARCHAR(30) DEFAULT 'sent',
  ADD COLUMN IF NOT EXISTS created_by_name VARCHAR(180);

ALTER TABLE public.payment_transactions
  ADD COLUMN IF NOT EXISTS tx_code VARCHAR(60),
  ADD COLUMN IF NOT EXISTS direction VARCHAR(30),
  ADD COLUMN IF NOT EXISTS farmer_id BIGINT REFERENCES public.farmers(id) ON DELETE SET NULL,
  ADD COLUMN IF NOT EXISTS buyer_id BIGINT REFERENCES public.buyers(id) ON DELETE SET NULL,
  ADD COLUMN IF NOT EXISTS payment_stage VARCHAR(20),
  ADD COLUMN IF NOT EXISTS transaction_reference VARCHAR(120),
  ADD COLUMN IF NOT EXISTS payment_date VARCHAR(40),
  ADD COLUMN IF NOT EXISTS recorded_by_user_id BIGINT REFERENCES public.users(id) ON DELETE SET NULL,
  ADD COLUMN IF NOT EXISTS recorded_by_name VARCHAR(180),
  ADD COLUMN IF NOT EXISTS is_demo BOOLEAN DEFAULT FALSE;

ALTER TABLE public.sms_message_logs
  ADD COLUMN IF NOT EXISTS recipient_phone_raw VARCHAR(30),
  ADD COLUMN IF NOT EXISTS recipient_phone_normalized VARCHAR(30),
  ADD COLUMN IF NOT EXISTS provider_name VARCHAR(60) DEFAULT 'simulator_local',
  ADD COLUMN IF NOT EXISTS error_message TEXT,
  ADD COLUMN IF NOT EXISTS is_demo BOOLEAN DEFAULT FALSE;

ALTER TABLE public.sync_records
  ADD COLUMN IF NOT EXISTS operation VARCHAR(20) DEFAULT 'upsert',
  ADD COLUMN IF NOT EXISTS payload_json TEXT DEFAULT '{}',
  ADD COLUMN IF NOT EXISTS retry_count INTEGER DEFAULT 0,
  ADD COLUMN IF NOT EXISTS remote_target VARCHAR(255),
  ADD COLUMN IF NOT EXISTS last_synced_at TIMESTAMPTZ;

ALTER TABLE public.telephony_webhook_events
  ADD COLUMN IF NOT EXISTS provider_name VARCHAR(60),
  ADD COLUMN IF NOT EXISTS caller_phone_normalized VARCHAR(30),
  ADD COLUMN IF NOT EXISTS processing_status VARCHAR(40) DEFAULT 'received',
  ADD COLUMN IF NOT EXISTS error_message TEXT,
  ADD COLUMN IF NOT EXISTS received_at TIMESTAMPTZ DEFAULT NOW();

ALTER TABLE public.trade_messages
  ADD COLUMN IF NOT EXISTS booking_id BIGINT REFERENCES public.pre_order_bookings(id) ON DELETE SET NULL,
  ADD COLUMN IF NOT EXISTS harvest_listing_id BIGINT REFERENCES public.harvest_listings(id) ON DELETE SET NULL;

ALTER TABLE public.transport_jobs
  ADD COLUMN IF NOT EXISTS drop_location VARCHAR(180),
  ADD COLUMN IF NOT EXISTS scheduled_pickup_at VARCHAR(50),
  ADD COLUMN IF NOT EXISTS cargo_weight_kg DOUBLE PRECISION DEFAULT 0.0,
  ADD COLUMN IF NOT EXISTS estimated_transport_cost DOUBLE PRECISION DEFAULT 0.0,
  ADD COLUMN IF NOT EXISTS actual_transport_cost DOUBLE PRECISION DEFAULT 0.0,
  ADD COLUMN IF NOT EXISTS loading_confirmed_at VARCHAR(50),
  ADD COLUMN IF NOT EXISTS dispatched_at VARCHAR(50),
  ADD COLUMN IF NOT EXISTS delivered_at VARCHAR(50),
  ADD COLUMN IF NOT EXISTS driver_notes TEXT;

ALTER TABLE public.transporters
  ADD COLUMN IF NOT EXISTS full_name VARCHAR(180),
  ADD COLUMN IF NOT EXISTS organization_name VARCHAR(200),
  ADD COLUMN IF NOT EXISTS license_number VARCHAR(80),
  ADD COLUMN IF NOT EXISTS verification_status VARCHAR(30) DEFAULT 'pending',
  ADD COLUMN IF NOT EXISTS is_active BOOLEAN DEFAULT TRUE,
  ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ DEFAULT NOW();

ALTER TABLE public.vehicles
  ADD COLUMN IF NOT EXISTS availability_status VARCHAR(30) DEFAULT 'available',
  ADD COLUMN IF NOT EXISTS notes TEXT,
  ADD COLUMN IF NOT EXISTS is_demo BOOLEAN DEFAULT FALSE;

COMMIT;

-- Post-migration verification:
-- SELECT table_name, COUNT(*) AS col_count FROM information_schema.columns WHERE table_schema = 'public' GROUP BY table_name ORDER BY table_name;
