-- =============================================================================
-- UZHAVAN360 Migration 202611290010: Deduplicated Indexes & Uniqueness Guards
-- =============================================================================
-- Purpose:
--   1. Remove duplicate non-unique idx_users_supabase_uid (users_supabase_uid_key
--      already enforces uniqueness and indexes users.supabase_uid).
--   2. Enforce 1:1 user_id uniqueness (WHERE user_id IS NOT NULL) on profile tables
--      so RLS helper functions are unambiguous without duplicating indexes.
--   3. Create indexes supporting RLS join predicates and ORM queries.
-- Preconditions:
--   Migrations 202611290006 through 202611290009 applied, and duplicate user_id
--   precheck returns 0 rows on farmers/buyers/transporters/experts/fpo_officers.
-- Data Impact:
--   Zero row changes. Index metadata only.
-- Rollback Plan:
--   DROP INDEX IF EXISTS <new_index_name>;
-- =============================================================================

BEGIN;

-- 1. Drop duplicate index on users.supabase_uid (covered by UNIQUE constraint users_supabase_uid_key)
DROP INDEX IF EXISTS public.idx_users_supabase_uid;

-- 2. Partial unique indexes for unambiguous 1:1 user_id -> profile mapping
DROP INDEX IF EXISTS public.idx_farmers_user_id;
CREATE UNIQUE INDEX IF NOT EXISTS uq_farmers_user_id ON public.farmers(user_id) WHERE user_id IS NOT NULL;
CREATE UNIQUE INDEX IF NOT EXISTS uq_buyers_user_id ON public.buyers(user_id) WHERE user_id IS NOT NULL;
CREATE UNIQUE INDEX IF NOT EXISTS uq_transporters_user_id ON public.transporters(user_id) WHERE user_id IS NOT NULL;
CREATE UNIQUE INDEX IF NOT EXISTS uq_experts_user_id ON public.experts(user_id) WHERE user_id IS NOT NULL;
CREATE UNIQUE INDEX IF NOT EXISTS uq_fpo_officers_user_id ON public.fpo_officers(user_id) WHERE user_id IS NOT NULL;

-- 3. RLS join & query performance indexes
CREATE INDEX IF NOT EXISTS idx_farmers_assigned_fpo_officer ON public.farmers(assigned_fpo_officer_id);
CREATE INDEX IF NOT EXISTS idx_expert_assignments_case_expert ON public.expert_assignments(support_case_id, expert_id);
CREATE INDEX IF NOT EXISTS idx_transport_jobs_transporter_order ON public.transport_jobs(transporter_id, order_id);
CREATE INDEX IF NOT EXISTS idx_case_updates_support_case_id ON public.case_updates(support_case_id);
CREATE INDEX IF NOT EXISTS idx_callback_requests_assigned_user ON public.callback_requests(assigned_user_id);
CREATE INDEX IF NOT EXISTS idx_payment_transactions_payment_id ON public.payment_transactions(payment_id);

COMMIT;

-- Post-migration verification:
-- SELECT tablename, indexname FROM pg_indexes WHERE schemaname = 'public' AND (indexname LIKE 'idx_%' OR indexname LIKE 'uq_%') ORDER BY tablename, indexname;
