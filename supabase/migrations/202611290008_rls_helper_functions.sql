-- =============================================================================
-- UZHAVAN360 Migration 202611290008: Hardened RLS Helper Functions
-- =============================================================================
-- Purpose:
--   Harden existing SECURITY DEFINER functions with SET search_path = public, pg_temp
--   and add non-recursive scope helpers for buyer, transporter, expert, and FPO officer.
-- Preconditions:
--   Tables users, farmers, buyers, transporters, experts, fpo_officers exist.
-- Data Impact:
--   None (function definitions and execute grants only).
-- Rollback Plan:
--   Re-run function definitions from 202611290005 and DROP newly added functions.
-- =============================================================================

BEGIN;

CREATE OR REPLACE FUNCTION public.uzhavan_current_user_id()
RETURNS BIGINT
LANGUAGE SQL
STABLE
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
    SELECT id FROM public.users
    WHERE supabase_uid = auth.uid() AND is_active = TRUE
    LIMIT 1;
$$;

CREATE OR REPLACE FUNCTION public.uzhavan_current_role()
RETURNS TEXT
LANGUAGE SQL
STABLE
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
    SELECT role FROM public.users
    WHERE supabase_uid = auth.uid() AND is_active = TRUE
    LIMIT 1;
$$;

CREATE OR REPLACE FUNCTION public.uzhavan_current_farmer_id()
RETURNS BIGINT
LANGUAGE SQL
STABLE
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
    SELECT CASE WHEN COUNT(*) = 1 THEN MAX(f.id) ELSE NULL END
    FROM public.farmers f
    JOIN public.users u ON u.id = f.user_id
    WHERE u.supabase_uid = auth.uid() AND u.is_active = TRUE;
$$;

CREATE OR REPLACE FUNCTION public.uzhavan_current_buyer_id()
RETURNS BIGINT
LANGUAGE SQL
STABLE
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
    SELECT CASE WHEN COUNT(*) = 1 THEN MAX(b.id) ELSE NULL END
    FROM public.buyers b
    JOIN public.users u ON u.id = b.user_id
    WHERE u.supabase_uid = auth.uid() AND u.is_active = TRUE;
$$;

CREATE OR REPLACE FUNCTION public.uzhavan_current_transporter_id()
RETURNS BIGINT
LANGUAGE SQL
STABLE
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
    SELECT CASE WHEN COUNT(*) = 1 THEN MAX(t.id) ELSE NULL END
    FROM public.transporters t
    JOIN public.users u ON u.id = t.user_id
    WHERE u.supabase_uid = auth.uid() AND u.is_active = TRUE;
$$;

CREATE OR REPLACE FUNCTION public.uzhavan_current_expert_id()
RETURNS BIGINT
LANGUAGE SQL
STABLE
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
    SELECT CASE WHEN COUNT(*) = 1 THEN MAX(e.id) ELSE NULL END
    FROM public.experts e
    JOIN public.users u ON u.id = e.user_id
    WHERE u.supabase_uid = auth.uid() AND u.is_active = TRUE;
$$;

CREATE OR REPLACE FUNCTION public.uzhavan_current_fpo_officer_id()
RETURNS BIGINT
LANGUAGE SQL
STABLE
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
    SELECT CASE WHEN COUNT(*) = 1 THEN MAX(fo.id) ELSE NULL END
    FROM public.fpo_officers fo
    JOIN public.users u ON u.id = fo.user_id
    WHERE u.supabase_uid = auth.uid() AND u.is_active = TRUE;
$$;

REVOKE ALL ON FUNCTION
    public.uzhavan_current_user_id(),
    public.uzhavan_current_role(),
    public.uzhavan_current_farmer_id(),
    public.uzhavan_current_buyer_id(),
    public.uzhavan_current_transporter_id(),
    public.uzhavan_current_expert_id(),
    public.uzhavan_current_fpo_officer_id()
FROM PUBLIC, anon;

GRANT EXECUTE ON FUNCTION
    public.uzhavan_current_user_id(),
    public.uzhavan_current_role(),
    public.uzhavan_current_farmer_id(),
    public.uzhavan_current_buyer_id(),
    public.uzhavan_current_transporter_id(),
    public.uzhavan_current_expert_id(),
    public.uzhavan_current_fpo_officer_id()
TO authenticated;

COMMIT;

-- Verification Query:
-- SELECT proname, prosecdef, proconfig FROM pg_proc WHERE pronamespace = 'public'::regnamespace AND proname LIKE 'uzhavan_%';
