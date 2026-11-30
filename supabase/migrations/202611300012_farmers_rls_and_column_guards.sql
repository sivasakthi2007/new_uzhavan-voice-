-- =============================================================================
-- UZHAVAN360 Migration 202611300012: Farmers RLS & Protected Column Guards
-- =============================================================================
-- Purpose:
--   Close the P1 privilege-escalation gap on public.farmers via PostgREST:
--   1. Revoke all direct privileges on public.farmers from anon.
--   2. Restrict farmers INSERT policy so:
--      - Farmers can only insert their own profile (uzhavan_current_role() = 'farmer',
--        user_id = uzhavan_current_user_id(), assigned_fpo_officer_id IS NULL,
--        is_active = TRUE, is_demo = FALSE).
--      - FPO staff can only insert farmers assigned to themselves.
--      - Non-farmer/non-staff/non-admin roles (buyer, transporter, expert) cannot
--        self-register a farmer profile.
--   3. Add BEFORE INSERT OR UPDATE trigger (SECURITY INVOKER) on public.farmers
--      to prevent authenticated client roles from modifying protected columns
--      (id, user_id, farmer_code, fpo_member_code, assigned_fpo_officer_id,
--      is_active, is_demo) outside explicit role authority.
-- Preconditions:
--   Migrations 202611290006, 202611290007, 202611290008, and 202611290009 applied.
-- Data Impact:
--   Zero data modification. Existing farmer rows remain untouched.
-- Rollback Plan:
--   DROP TRIGGER IF EXISTS trg_farmers_guard_protected_columns ON public.farmers;
--   DROP FUNCTION IF EXISTS public.uzhavan_guard_farmer_write();
--   DROP POLICY IF EXISTS farmers_insert_scoped ON public.farmers;
--   Restore farmers_insert_staff_admin from 202611290009 if needed.
-- =============================================================================

BEGIN;

-- 1. Explicitly revoke anon privileges on public.farmers
REVOKE ALL ON public.farmers FROM anon;

-- 2. Tighten farmers INSERT policy (idempotent replacement)
DROP POLICY IF EXISTS farmers_insert_staff_admin ON public.farmers;
DROP POLICY IF EXISTS farmers_insert_scoped ON public.farmers;
CREATE POLICY farmers_insert_scoped ON public.farmers FOR INSERT TO authenticated WITH CHECK (
    (
        public.uzhavan_current_role() = 'farmer'
        AND user_id = public.uzhavan_current_user_id()
        AND assigned_fpo_officer_id IS NULL
        AND COALESCE(is_active, TRUE) = TRUE
        AND COALESCE(is_demo, FALSE) = FALSE
    )
    OR (
        public.uzhavan_current_role() = 'fpo_staff'
        AND assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
        AND COALESCE(is_demo, FALSE) = FALSE
    )
    OR public.uzhavan_current_role() = 'admin'
);

-- 3. BEFORE INSERT OR UPDATE trigger to protect identity & FPO assignment fields.
-- Uses SECURITY INVOKER so current_user reflects the invoking client role.
CREATE OR REPLACE FUNCTION public.uzhavan_guard_farmer_write()
RETURNS TRIGGER
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = public, pg_temp
AS $$
DECLARE
    invoking_role TEXT := COALESCE(NULLIF(current_setting('request.jwt.claim.role', true), ''), current_user);
    app_role TEXT;
BEGIN
    IF invoking_role IN ('authenticated', 'anon') THEN
        app_role := public.uzhavan_current_role();

        IF app_role IS DISTINCT FROM 'admin' THEN
            IF TG_OP = 'INSERT' THEN
                IF app_role = 'farmer' THEN
                    IF NEW.user_id IS DISTINCT FROM public.uzhavan_current_user_id() THEN
                        RAISE EXCEPTION 'Farmers can only create their own farmer profile';
                    END IF;
                    IF NEW.assigned_fpo_officer_id IS NOT NULL THEN
                        RAISE EXCEPTION 'Farmers cannot self-assign assigned_fpo_officer_id';
                    END IF;
                    IF COALESCE(NEW.is_active, TRUE) IS DISTINCT FROM TRUE
                       OR COALESCE(NEW.is_demo, FALSE) IS DISTINCT FROM FALSE THEN
                        RAISE EXCEPTION 'Farmers cannot set protected status flags on insert';
                    END IF;
                ELSIF app_role = 'fpo_staff' THEN
                    IF NEW.assigned_fpo_officer_id IS DISTINCT FROM public.uzhavan_current_fpo_officer_id() THEN
                        RAISE EXCEPTION 'FPO staff can only create farmers assigned to themselves';
                    END IF;
                    IF COALESCE(NEW.is_demo, FALSE) IS DISTINCT FROM FALSE THEN
                        RAISE EXCEPTION 'FPO staff cannot create demo farmer records';
                    END IF;
                ELSE
                    RAISE EXCEPTION 'Role % is not authorized to insert into public.farmers', COALESCE(app_role, 'unknown');
                END IF;
            ELSIF TG_OP = 'UPDATE' THEN
                IF NEW.id IS DISTINCT FROM OLD.id
                   OR NEW.user_id IS DISTINCT FROM OLD.user_id
                   OR NEW.farmer_code IS DISTINCT FROM OLD.farmer_code
                   OR NEW.is_demo IS DISTINCT FROM OLD.is_demo THEN
                    RAISE EXCEPTION 'Protected farmer identity columns cannot be modified by role %', COALESCE(app_role, 'unknown');
                END IF;

                IF app_role = 'farmer' THEN
                    IF NEW.assigned_fpo_officer_id IS DISTINCT FROM OLD.assigned_fpo_officer_id
                       OR NEW.fpo_member_code IS DISTINCT FROM OLD.fpo_member_code
                       OR NEW.is_active IS DISTINCT FROM OLD.is_active THEN
                        RAISE EXCEPTION 'Farmers cannot modify FPO assignment or activation status';
                    END IF;
                ELSIF app_role = 'fpo_staff' THEN
                    IF NEW.assigned_fpo_officer_id IS DISTINCT FROM OLD.assigned_fpo_officer_id THEN
                        RAISE EXCEPTION 'FPO staff cannot reassign farmers to another FPO officer';
                    END IF;
                ELSE
                    RAISE EXCEPTION 'Role % is not authorized to update public.farmers', COALESCE(app_role, 'unknown');
                END IF;
            END IF;
        END IF;
    END IF;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_farmers_guard_protected_columns ON public.farmers;
CREATE TRIGGER trg_farmers_guard_protected_columns
    BEFORE INSERT OR UPDATE ON public.farmers
    FOR EACH ROW
    EXECUTE FUNCTION public.uzhavan_guard_farmer_write();

COMMIT;
