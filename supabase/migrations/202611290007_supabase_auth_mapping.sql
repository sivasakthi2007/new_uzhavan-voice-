-- =============================================================================
-- UZHAVAN360 Migration 202611290007: Supabase Auth Mapping & Privilege Guards
-- =============================================================================
-- Purpose:
--   1. Preserve BIGINT users.id, existing FKs, and password_hash/ivr_pin_hash.
--   2. Prevent PostgREST anon/authenticated clients from reading credential hashes.
--   3. Prevent self-role escalation or supabase_uid tampering via BEFORE UPDATE trigger.
-- Preconditions:
--   Migration 202611290006 applied.
-- Data Impact:
--   Zero data modification. Existing users and hashes remain untouched.
--   FK from public.users(supabase_uid) -> auth.users(id) is intentionally deferred
--   until orphan-check verification passes (and should use ON DELETE SET NULL).
-- Rollback Plan:
--   DROP TRIGGER IF EXISTS trg_users_prevent_role_escalation ON public.users;
--   DROP FUNCTION IF EXISTS public.uzhavan_guard_user_update();
--   GRANT SELECT ON public.users TO authenticated;
-- =============================================================================

BEGIN;

-- Restrict credential hash columns and anon access on public.users
REVOKE ALL ON public.users FROM anon;
REVOKE SELECT, UPDATE ON public.users FROM authenticated;
GRANT SELECT (
    id, supabase_uid, username, email, phone, role, full_name,
    preferred_language, is_active, is_demo, sms_consent, voice_consent,
    created_at, updated_at
) ON public.users TO authenticated;
GRANT UPDATE (
    full_name, preferred_language, sms_consent, voice_consent, email, phone
) ON public.users TO authenticated;

-- Guard against self-role escalation or credential tampering from client roles.
-- Uses SECURITY INVOKER so current_user reflects the actual invoking role (not owner).
CREATE OR REPLACE FUNCTION public.uzhavan_guard_user_update()
RETURNS TRIGGER
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = public, pg_temp
AS $$
DECLARE
    invoking_role TEXT := COALESCE(NULLIF(current_setting('request.jwt.claim.role', true), ''), current_user);
BEGIN
    IF invoking_role IN ('authenticated', 'anon') THEN
        IF NEW.role IS DISTINCT FROM OLD.role
           OR NEW.is_active IS DISTINCT FROM OLD.is_active
           OR NEW.supabase_uid IS DISTINCT FROM OLD.supabase_uid
           OR NEW.password_hash IS DISTINCT FROM OLD.password_hash
           OR NEW.ivr_pin_hash IS DISTINCT FROM OLD.ivr_pin_hash THEN
            RAISE EXCEPTION 'Protected user columns cannot be modified by client role %', invoking_role;
        END IF;
    END IF;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_users_prevent_role_escalation ON public.users;
CREATE TRIGGER trg_users_prevent_role_escalation
    BEFORE UPDATE ON public.users
    FOR EACH ROW
    EXECUTE FUNCTION public.uzhavan_guard_user_update();

COMMIT;

-- Pre-FK Verification Query (run before ever adding FK to auth.users):
-- SELECT u.id, u.username, u.supabase_uid FROM public.users u
-- LEFT JOIN auth.users au ON au.id = u.supabase_uid
-- WHERE u.supabase_uid IS NOT NULL AND au.id IS NULL;
