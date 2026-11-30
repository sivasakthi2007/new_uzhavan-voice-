-- =============================================================================
-- UZHAVAN360 Proposed Migration 202611300011: Nearby Crops Sharing Consent
-- =============================================================================
-- Status: PROPOSED (NOT APPLIED — do not execute without explicit authorization)
-- Purpose:
--   Add explicit opt-in consent flags to public.farmers so only farmers who
--   explicitly opt in appear in Nearby Crops, with separate area-sharing control.
-- =============================================================================

BEGIN;

ALTER TABLE public.farmers
  ADD COLUMN IF NOT EXISTS share_cultivation_nearby BOOLEAN NOT NULL DEFAULT FALSE,
  ADD COLUMN IF NOT EXISTS share_area_nearby BOOLEAN NOT NULL DEFAULT FALSE,
  ADD COLUMN IF NOT EXISTS nearby_locality_label VARCHAR(150);

CREATE INDEX IF NOT EXISTS idx_farmers_nearby_optin
  ON public.farmers(district, village)
  WHERE share_cultivation_nearby = TRUE AND is_active = TRUE AND is_demo = FALSE;

COMMIT;
