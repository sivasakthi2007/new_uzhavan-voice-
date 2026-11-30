-- =============================================================================
-- UZHAVAN360 Migration 202611300013: Farmers RLS & Privilege Final Hardening
-- =============================================================================
-- Supersedes/hardens Migration 202611300012 (which is preserved intact).
--
-- Security Decisions:
--   1. Revoke broad PUBLIC/anon/authenticated table-level INSERT/UPDATE privileges
--      on public.farmers and replace with explicit column-level GRANTs:
--      - INSERT excludes id, created_at, updated_at (enforces identity sequence).
--      - UPDATE excludes id, user_id, farmer_code, is_demo, created_at at the
--        PostgreSQL privilege layer so no authenticated PostgREST client can
--        mutate identity or demo flags.
--      - DELETE remains granted to authenticated so admin RLS policy
--        (farmers_delete_admin_only) still functions for admin users.
--   2. Harden uzhavan_guard_farmer_write() (SECURITY INVOKER, fixed search_path):
--      - Check current_user IN ('authenticated', 'anon') FIRST so a client
--        cannot bypass the trigger by spoofing request.jwt.claim.role.
--      - On FPO staff INSERT, require is_active = TRUE, is_demo = FALSE,
--        assigned_fpo_officer_id = uzhavan_current_fpo_officer_id(), and
--        user_id IS NULL or pointing to an active role='farmer' user.
--      - On Farmer INSERT, require user_id = uzhavan_current_user_id(),
--        assigned_fpo_officer_id IS NULL, is_active = TRUE, is_demo = FALSE.
--      - On UPDATE, block farmer modifications to assigned_fpo_officer_id,
--        fpo_member_code, is_active, fpo_name? (farmers can edit profile fields;
--        identity/assignment fields remain immutable), and block FPO staff
--        from reassigning assigned_fpo_officer_id.
--      - Preserve full admin operations when uzhavan_current_role() = 'admin'
--        or when executed by privileged backend roles (postgres/service_role).
--
-- Preconditions:
--   Migrations 202611290006..202611290009 and 202611300012 applied.
-- Data Impact:
--   Zero data modification. Existing rows remain untouched.
-- Rollback Plan (restores 202611300012 state):
--   BEGIN;
--   GRANT ALL ON public.farmers TO authenticated;
--   DROP POLICY IF EXISTS farmers_insert_scoped ON public.farmers;
--   CREATE POLICY farmers_insert_scoped ON public.farmers FOR INSERT TO authenticated WITH CHECK (
--       (public.uzhavan_current_role() = 'farmer'
--        AND user_id = public.uzhavan_current_user_id()
--        AND assigned_fpo_officer_id IS NULL
--        AND COALESCE(is_active, TRUE) = TRUE
--        AND COALESCE(is_demo, FALSE) = FALSE)
--       OR (public.uzhavan_current_role() = 'fpo_staff'
--           AND assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
--           AND COALESCE(is_demo, FALSE) = FALSE)
--       OR public.uzhavan_current_role() = 'admin'
--   );
--   -- Re-run 202611300012 function/trigger definition if reverting trigger logic.
--   COMMIT;
-- =============================================================================

BEGIN;

-- 1. Least-privilege table & column-level grants on public.farmers
REVOKE ALL ON public.farmers FROM PUBLIC, anon;
REVOKE INSERT, UPDATE, DELETE ON public.farmers FROM authenticated;

GRANT SELECT ON public.farmers TO authenticated;
GRANT DELETE ON public.farmers TO authenticated;

GRANT INSERT (
    user_id,
    farmer_code,
    full_name,
    tamil_name,
    phone,
    village,
    taluk,
    block,
    district,
    state,
    preferred_language,
    fpo_name,
    fpo_member_code,
    assigned_fpo_officer_id,
    primary_crops,
    notes,
    is_active,
    is_demo
) ON public.farmers TO authenticated;

GRANT UPDATE (
    full_name,
    tamil_name,
    phone,
    village,
    taluk,
    block,
    district,
    state,
    preferred_language,
    fpo_name,
    fpo_member_code,
    assigned_fpo_officer_id,
    primary_crops,
    notes,
    is_active,
    updated_at
) ON public.farmers TO authenticated;

GRANT USAGE, SELECT ON SEQUENCE public.farmers_id_seq TO authenticated;

-- 2. Align farmers_insert_scoped RLS policy with FPO user_id & active flag checks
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
        AND COALESCE(is_active, TRUE) = TRUE
        AND COALESCE(is_demo, FALSE) = FALSE
        AND (
            user_id IS NULL
            OR EXISTS (
                SELECT 1 FROM public.users u
                WHERE u.id = farmers.user_id
                  AND u.role = 'farmer'
                  AND u.is_active = TRUE
            )
        )
    )
    OR public.uzhavan_current_role() = 'admin'
);

-- 3. Harden BEFORE INSERT OR UPDATE trigger against JWT claim spoofing
CREATE OR REPLACE FUNCTION public.uzhavan_guard_farmer_write()
RETURNS TRIGGER
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = public, pg_temp
AS $$
DECLARE
    jwt_role TEXT := COALESCE(NULLIF(current_setting('request.jwt.claim.role', true), ''), '');
    is_client_context BOOLEAN := (current_user IN ('authenticated', 'anon'))
        OR (jwt_role IN ('authenticated', 'anon'));
    app_role TEXT;
BEGIN
    IF is_client_context THEN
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
                    IF COALESCE(NEW.is_active, TRUE) IS DISTINCT FROM TRUE
                       OR COALESCE(NEW.is_demo, FALSE) IS DISTINCT FROM FALSE THEN
                        RAISE EXCEPTION 'FPO staff cannot manipulate protected status flags on insert';
                    END IF;
                    IF NEW.user_id IS NOT NULL AND NOT EXISTS (
                        SELECT 1 FROM public.users u
                        WHERE u.id = NEW.user_id
                          AND u.role = 'farmer'
                          AND u.is_active = TRUE
                    ) THEN
                        RAISE EXCEPTION 'FPO staff can only link farmers to active farmer users or leave user_id NULL';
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
