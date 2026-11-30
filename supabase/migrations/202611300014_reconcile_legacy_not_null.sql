-- =============================================================================
-- UZHAVAN360 Proposed Migration 202611300014: Reconcile Legacy NOT NULL Columns
-- =============================================================================
-- Status: PROPOSED (NOT APPLIED — do not execute without explicit authorization)
-- Purpose:
--   Migrations 202611290001..202611290004 defined 39 legacy/pre-reconciliation
--   columns across 21 tables as NOT NULL without DEFAULT values. Migration
--   202611290006 added the canonical SQLAlchemy ORM column names, leaving these
--   39 legacy columns unused by the FastAPI application.
--
--   Dropping NOT NULL (rather than adding '' or 0 defaults) prevents:
--     1. NotNullViolation on ORM inserts (including startup KnowledgeService ingestion).
--     2. UniqueViolation on UNIQUE legacy code columns (farmer_code, lot_code,
--        buyer_code, transaction_code, settlement_code) where multiple NULLs are valid.
--
-- Security & Integrity:
--   - Zero RLS policies, foreign keys, CHECK constraints, or triggers are weakened.
--   - Compatible with 202611300012/0013 farmers triggers (IS DISTINCT FROM handles NULL).
--   - Idempotent: PostgreSQL DROP NOT NULL is a safe no-op if already nullable.
-- =============================================================================

BEGIN;

-- 202611290001_core_identity_and_farms.sql
ALTER TABLE IF EXISTS public.farmers
  ALTER COLUMN farmer_code DROP NOT NULL;

ALTER TABLE IF EXISTS public.feedback
  ALTER COLUMN target_type DROP NOT NULL;

-- 202611290002_advisory_knowledge_cases.sql
ALTER TABLE IF EXISTS public.conversation_messages
  ALTER COLUMN raw_text DROP NOT NULL;

ALTER TABLE IF EXISTS public.case_updates
  ALTER COLUMN actor_name DROP NOT NULL,
  ALTER COLUMN actor_role DROP NOT NULL;

ALTER TABLE IF EXISTS public.knowledge_documents
  ALTER COLUMN crop_name DROP NOT NULL,
  ALTER COLUMN source_name DROP NOT NULL,
  ALTER COLUMN content_text DROP NOT NULL;

ALTER TABLE IF EXISTS public.knowledge_chunks
  ALTER COLUMN crop_name DROP NOT NULL;

ALTER TABLE IF EXISTS public.crop_ledger_entries
  ALTER COLUMN description DROP NOT NULL,
  ALTER COLUMN amount_inr DROP NOT NULL;

-- 202611290003_market_preorders_orders_payments.sql
ALTER TABLE IF EXISTS public.aggregation_groups
  ALTER COLUMN lot_code DROP NOT NULL,
  ALTER COLUMN expected_ready_date DROP NOT NULL;

ALTER TABLE IF EXISTS public.buyers
  ALTER COLUMN buyer_code DROP NOT NULL,
  ALTER COLUMN company_name DROP NOT NULL;

ALTER TABLE IF EXISTS public.farmer_allocations
  ALTER COLUMN net_payable_amount DROP NOT NULL;

ALTER TABLE IF EXISTS public.order_cost_breakdowns
  ALTER COLUMN quantity_kg DROP NOT NULL,
  ALTER COLUMN gross_price_per_kg DROP NOT NULL,
  ALTER COLUMN gross_value DROP NOT NULL,
  ALTER COLUMN net_farmer_return DROP NOT NULL,
  ALTER COLUMN net_price_per_kg DROP NOT NULL;

ALTER TABLE IF EXISTS public.payment_transactions
  ALTER COLUMN transaction_code DROP NOT NULL,
  ALTER COLUMN paid_date DROP NOT NULL,
  ALTER COLUMN recorded_by DROP NOT NULL;

ALTER TABLE IF EXISTS public.farmer_settlements
  ALTER COLUMN settlement_code DROP NOT NULL,
  ALTER COLUMN gross_amount DROP NOT NULL,
  ALTER COLUMN net_payable DROP NOT NULL;

ALTER TABLE IF EXISTS public.payment_reminders
  ALTER COLUMN created_by DROP NOT NULL;

ALTER TABLE IF EXISTS public.trade_messages
  ALTER COLUMN context_type DROP NOT NULL,
  ALTER COLUMN context_id DROP NOT NULL;

-- 202611290004_logistics_ivr_multichannel.sql
ALTER TABLE IF EXISTS public.transporters
  ALTER COLUMN company_name DROP NOT NULL,
  ALTER COLUMN contact_person DROP NOT NULL;

ALTER TABLE IF EXISTS public.vehicles
  ALTER COLUMN driver_name DROP NOT NULL,
  ALTER COLUMN driver_phone DROP NOT NULL;

ALTER TABLE IF EXISTS public.transport_jobs
  ALTER COLUMN delivery_location DROP NOT NULL,
  ALTER COLUMN scheduled_pickup_date DROP NOT NULL;

ALTER TABLE IF EXISTS public.local_support_contacts
  ALTER COLUMN contact_name DROP NOT NULL;

ALTER TABLE IF EXISTS public.call_attempts
  ALTER COLUMN outcome DROP NOT NULL;

ALTER TABLE IF EXISTS public.sms_message_logs
  ALTER COLUMN recipient_phone DROP NOT NULL;

COMMIT;
