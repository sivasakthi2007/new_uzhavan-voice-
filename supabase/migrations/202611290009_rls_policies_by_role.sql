-- =============================================================================
-- UZHAVAN360 Migration 202611290009: Ownership & Assignment-Scoped RLS (45 Tables)
-- =============================================================================
-- Purpose:
--   1. Idempotently enable RLS and replace all blanket/overbroad policies across
--      all 45 public tables with strict ownership & assignment-scoped policies.
--   2. Enforce strict FPO officer assignment scope (never expose unassigned rows
--      with assigned_fpo_officer_id IS NULL to arbitrary FPO staff).
--   3. Eliminate unintended DELETE privileges by splitting FOR ALL into explicit
--      SELECT / INSERT / UPDATE / DELETE policies.
--   4. Require verified parent knowledge_documents for knowledge_chunks reads.
-- Preconditions:
--   Migrations 202611290006, 202611290007, and 202611290008 applied.
-- Data Impact:
--   Zero data modification. Enforces row-level isolation for anon/authenticated.
-- Rollback Plan:
--   Restore prior policies from 202611290005 for the 14 originally-enabled
--   tables; never leave RLS enabled with 0 policies.
-- =============================================================================

BEGIN;

-- ---------------------------------------------------------------------------
-- A. Core Identity & Farmer Domain
-- ---------------------------------------------------------------------------
ALTER TABLE public.users ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS users_self_or_staff ON public.users;
DROP POLICY IF EXISTS users_select_scoped ON public.users;
CREATE POLICY users_select_scoped ON public.users FOR SELECT TO authenticated USING (
    supabase_uid = auth.uid()
    OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
        SELECT 1 FROM public.farmers f
        WHERE f.user_id = users.id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
    ))
    OR public.uzhavan_current_role() = 'admin'
);
DROP POLICY IF EXISTS users_update_self_or_admin ON public.users;
CREATE POLICY users_update_self_or_admin ON public.users FOR UPDATE TO authenticated
    USING (supabase_uid = auth.uid() OR public.uzhavan_current_role() = 'admin')
    WITH CHECK (supabase_uid = auth.uid() OR public.uzhavan_current_role() = 'admin');
DROP POLICY IF EXISTS users_delete_admin_only ON public.users;
CREATE POLICY users_delete_admin_only ON public.users FOR DELETE TO authenticated
    USING (public.uzhavan_current_role() = 'admin');

ALTER TABLE public.farmers ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS farmers_owner_or_staff ON public.farmers;
DROP POLICY IF EXISTS farmers_select_scoped ON public.farmers;
CREATE POLICY farmers_select_scoped ON public.farmers FOR SELECT TO authenticated USING (
    id = public.uzhavan_current_farmer_id()
    OR (public.uzhavan_current_role() = 'fpo_staff' AND assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id())
    OR (public.uzhavan_current_role() = 'expert' AND EXISTS (
        SELECT 1 FROM public.support_cases sc
        JOIN public.expert_assignments ea ON ea.support_case_id = sc.id
        WHERE sc.farmer_id = farmers.id AND ea.expert_id = public.uzhavan_current_expert_id()
    ))
    OR public.uzhavan_current_role() = 'admin'
);
DROP POLICY IF EXISTS farmers_write_scoped ON public.farmers;
DROP POLICY IF EXISTS farmers_update_scoped ON public.farmers;
CREATE POLICY farmers_update_scoped ON public.farmers FOR UPDATE TO authenticated
    USING (
        id = public.uzhavan_current_farmer_id()
        OR (public.uzhavan_current_role() = 'fpo_staff' AND assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id())
        OR public.uzhavan_current_role() = 'admin'
    )
    WITH CHECK (
        id = public.uzhavan_current_farmer_id()
        OR (public.uzhavan_current_role() = 'fpo_staff' AND assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id())
        OR public.uzhavan_current_role() = 'admin'
    );
DROP POLICY IF EXISTS farmers_insert_staff_admin ON public.farmers;
CREATE POLICY farmers_insert_staff_admin ON public.farmers FOR INSERT TO authenticated WITH CHECK (
    user_id = public.uzhavan_current_user_id()
    OR (public.uzhavan_current_role() = 'fpo_staff' AND assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id())
    OR public.uzhavan_current_role() = 'admin'
);
DROP POLICY IF EXISTS farmers_delete_admin_only ON public.farmers;
CREATE POLICY farmers_delete_admin_only ON public.farmers FOR DELETE TO authenticated
    USING (public.uzhavan_current_role() = 'admin');

ALTER TABLE public.farms ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS farms_owner_or_staff ON public.farms;
DROP POLICY IF EXISTS farms_select_scoped ON public.farms;
CREATE POLICY farms_select_scoped ON public.farms FOR SELECT TO authenticated USING (
    farmer_id = public.uzhavan_current_farmer_id()
    OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
        SELECT 1 FROM public.farmers f WHERE f.id = farms.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
    ))
    OR (public.uzhavan_current_role() = 'expert' AND EXISTS (
        SELECT 1 FROM public.support_cases sc JOIN public.expert_assignments ea ON ea.support_case_id = sc.id
        WHERE sc.farmer_id = farms.farmer_id AND ea.expert_id = public.uzhavan_current_expert_id()
    ))
    OR public.uzhavan_current_role() = 'admin'
);
DROP POLICY IF EXISTS farms_write_owner_or_staff ON public.farms;
DROP POLICY IF EXISTS farms_insert_scoped ON public.farms;
CREATE POLICY farms_insert_scoped ON public.farms FOR INSERT TO authenticated WITH CHECK (
    farmer_id = public.uzhavan_current_farmer_id()
    OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
        SELECT 1 FROM public.farmers f WHERE f.id = farms.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
    ))
    OR public.uzhavan_current_role() = 'admin'
);
DROP POLICY IF EXISTS farms_update_scoped ON public.farms;
CREATE POLICY farms_update_scoped ON public.farms FOR UPDATE TO authenticated
    USING (
        farmer_id = public.uzhavan_current_farmer_id()
        OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
            SELECT 1 FROM public.farmers f WHERE f.id = farms.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
        ))
        OR public.uzhavan_current_role() = 'admin'
    )
    WITH CHECK (
        farmer_id = public.uzhavan_current_farmer_id()
        OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
            SELECT 1 FROM public.farmers f WHERE f.id = farms.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
        ))
        OR public.uzhavan_current_role() = 'admin'
    );
DROP POLICY IF EXISTS farms_delete_admin_only ON public.farms;
CREATE POLICY farms_delete_admin_only ON public.farms FOR DELETE TO authenticated
    USING (public.uzhavan_current_role() = 'admin');

ALTER TABLE public.crops ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS crops_owner_or_staff ON public.crops;
DROP POLICY IF EXISTS crops_select_scoped ON public.crops;
CREATE POLICY crops_select_scoped ON public.crops FOR SELECT TO authenticated USING (
    farmer_id = public.uzhavan_current_farmer_id()
    OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
        SELECT 1 FROM public.farmers f WHERE f.id = crops.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
    ))
    OR (public.uzhavan_current_role() = 'expert' AND EXISTS (
        SELECT 1 FROM public.support_cases sc JOIN public.expert_assignments ea ON ea.support_case_id = sc.id
        WHERE sc.farmer_id = crops.farmer_id AND ea.expert_id = public.uzhavan_current_expert_id()
    ))
    OR public.uzhavan_current_role() = 'admin'
);
DROP POLICY IF EXISTS crops_write_owner_or_staff ON public.crops;
DROP POLICY IF EXISTS crops_insert_scoped ON public.crops;
CREATE POLICY crops_insert_scoped ON public.crops FOR INSERT TO authenticated WITH CHECK (
    farmer_id = public.uzhavan_current_farmer_id()
    OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
        SELECT 1 FROM public.farmers f WHERE f.id = crops.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
    ))
    OR public.uzhavan_current_role() = 'admin'
);
DROP POLICY IF EXISTS crops_update_scoped ON public.crops;
CREATE POLICY crops_update_scoped ON public.crops FOR UPDATE TO authenticated
    USING (
        farmer_id = public.uzhavan_current_farmer_id()
        OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
            SELECT 1 FROM public.farmers f WHERE f.id = crops.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
        ))
        OR public.uzhavan_current_role() = 'admin'
    )
    WITH CHECK (
        farmer_id = public.uzhavan_current_farmer_id()
        OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
            SELECT 1 FROM public.farmers f WHERE f.id = crops.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
        ))
        OR public.uzhavan_current_role() = 'admin'
    );
DROP POLICY IF EXISTS crops_delete_admin_only ON public.crops;
CREATE POLICY crops_delete_admin_only ON public.crops FOR DELETE TO authenticated
    USING (public.uzhavan_current_role() = 'admin');

ALTER TABLE public.farm_resources ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS farm_resources_owner_or_staff ON public.farm_resources;
DROP POLICY IF EXISTS farm_resources_select_scoped ON public.farm_resources;
CREATE POLICY farm_resources_select_scoped ON public.farm_resources FOR SELECT TO authenticated USING (
    farmer_id = public.uzhavan_current_farmer_id()
    OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
        SELECT 1 FROM public.farmers f WHERE f.id = farm_resources.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
    ))
    OR public.uzhavan_current_role() = 'admin'
);
DROP POLICY IF EXISTS farm_resources_insert_scoped ON public.farm_resources;
CREATE POLICY farm_resources_insert_scoped ON public.farm_resources FOR INSERT TO authenticated WITH CHECK (
    farmer_id = public.uzhavan_current_farmer_id()
    OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
        SELECT 1 FROM public.farmers f WHERE f.id = farm_resources.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
    ))
    OR public.uzhavan_current_role() = 'admin'
);
DROP POLICY IF EXISTS farm_resources_update_scoped ON public.farm_resources;
CREATE POLICY farm_resources_update_scoped ON public.farm_resources FOR UPDATE TO authenticated
    USING (
        farmer_id = public.uzhavan_current_farmer_id()
        OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
            SELECT 1 FROM public.farmers f WHERE f.id = farm_resources.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
        ))
        OR public.uzhavan_current_role() = 'admin'
    )
    WITH CHECK (
        farmer_id = public.uzhavan_current_farmer_id()
        OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
            SELECT 1 FROM public.farmers f WHERE f.id = farm_resources.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
        ))
        OR public.uzhavan_current_role() = 'admin'
    );
DROP POLICY IF EXISTS farm_resources_delete_owner_or_admin ON public.farm_resources;
CREATE POLICY farm_resources_delete_owner_or_admin ON public.farm_resources FOR DELETE TO authenticated USING (
    farmer_id = public.uzhavan_current_farmer_id() OR public.uzhavan_current_role() = 'admin'
);

ALTER TABLE public.harvest_records ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS harvest_records_owner_or_staff ON public.harvest_records;
DROP POLICY IF EXISTS harvest_records_select_scoped ON public.harvest_records;
CREATE POLICY harvest_records_select_scoped ON public.harvest_records FOR SELECT TO authenticated USING (
    farmer_id = public.uzhavan_current_farmer_id()
    OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
        SELECT 1 FROM public.farmers f WHERE f.id = harvest_records.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
    ))
    OR public.uzhavan_current_role() = 'admin'
);
DROP POLICY IF EXISTS harvest_records_insert_scoped ON public.harvest_records;
CREATE POLICY harvest_records_insert_scoped ON public.harvest_records FOR INSERT TO authenticated WITH CHECK (
    farmer_id = public.uzhavan_current_farmer_id()
    OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
        SELECT 1 FROM public.farmers f WHERE f.id = harvest_records.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
    ))
    OR public.uzhavan_current_role() = 'admin'
);
DROP POLICY IF EXISTS harvest_records_update_scoped ON public.harvest_records;
CREATE POLICY harvest_records_update_scoped ON public.harvest_records FOR UPDATE TO authenticated
    USING (
        farmer_id = public.uzhavan_current_farmer_id()
        OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
            SELECT 1 FROM public.farmers f WHERE f.id = harvest_records.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
        ))
        OR public.uzhavan_current_role() = 'admin'
    )
    WITH CHECK (
        farmer_id = public.uzhavan_current_farmer_id()
        OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
            SELECT 1 FROM public.farmers f WHERE f.id = harvest_records.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
        ))
        OR public.uzhavan_current_role() = 'admin'
    );
DROP POLICY IF EXISTS harvest_records_delete_admin_only ON public.harvest_records;
CREATE POLICY harvest_records_delete_admin_only ON public.harvest_records FOR DELETE TO authenticated
    USING (public.uzhavan_current_role() = 'admin');

ALTER TABLE public.sync_records ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS sync_records_staff_admin ON public.sync_records;
DROP POLICY IF EXISTS sync_records_select_admin ON public.sync_records;
CREATE POLICY sync_records_select_admin ON public.sync_records FOR SELECT TO authenticated
    USING (public.uzhavan_current_role() = 'admin');
DROP POLICY IF EXISTS sync_records_write_admin ON public.sync_records;
CREATE POLICY sync_records_write_admin ON public.sync_records FOR INSERT TO authenticated
    WITH CHECK (public.uzhavan_current_role() = 'admin');
DROP POLICY IF EXISTS sync_records_update_admin ON public.sync_records;
CREATE POLICY sync_records_update_admin ON public.sync_records FOR UPDATE TO authenticated
    USING (public.uzhavan_current_role() = 'admin')
    WITH CHECK (public.uzhavan_current_role() = 'admin');

ALTER TABLE public.feedback ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS feedback_owner_or_staff ON public.feedback;
DROP POLICY IF EXISTS feedback_select_scoped ON public.feedback;
CREATE POLICY feedback_select_scoped ON public.feedback FOR SELECT TO authenticated USING (
    user_id = public.uzhavan_current_user_id()
    OR farmer_id = public.uzhavan_current_farmer_id()
    OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
        SELECT 1 FROM public.farmers f WHERE f.id = feedback.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
    ))
    OR public.uzhavan_current_role() = 'admin'
);
DROP POLICY IF EXISTS feedback_insert_scoped ON public.feedback;
CREATE POLICY feedback_insert_scoped ON public.feedback FOR INSERT TO authenticated WITH CHECK (
    user_id = public.uzhavan_current_user_id()
    OR farmer_id = public.uzhavan_current_farmer_id()
    OR public.uzhavan_current_role() = 'admin'
);

-- ---------------------------------------------------------------------------
-- B. Advisory, Conversations, Cases, Experts & Knowledge
-- ---------------------------------------------------------------------------
ALTER TABLE public.conversations ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS conversations_scoped ON public.conversations;
DROP POLICY IF EXISTS conversations_select_scoped ON public.conversations;
CREATE POLICY conversations_select_scoped ON public.conversations FOR SELECT TO authenticated USING (
    farmer_id = public.uzhavan_current_farmer_id()
    OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
        SELECT 1 FROM public.farmers f WHERE f.id = conversations.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
    ))
    OR (public.uzhavan_current_role() = 'expert' AND EXISTS (
        SELECT 1 FROM public.support_cases sc JOIN public.expert_assignments ea ON ea.support_case_id = sc.id
        WHERE sc.conversation_id = conversations.id AND ea.expert_id = public.uzhavan_current_expert_id()
    ))
    OR public.uzhavan_current_role() = 'admin'
);
DROP POLICY IF EXISTS conversations_insert_scoped ON public.conversations;
CREATE POLICY conversations_insert_scoped ON public.conversations FOR INSERT TO authenticated WITH CHECK (
    farmer_id = public.uzhavan_current_farmer_id() OR public.uzhavan_current_role() = 'admin'
);
DROP POLICY IF EXISTS conversations_update_scoped ON public.conversations;
CREATE POLICY conversations_update_scoped ON public.conversations FOR UPDATE TO authenticated
    USING (farmer_id = public.uzhavan_current_farmer_id() OR public.uzhavan_current_role() = 'admin')
    WITH CHECK (farmer_id = public.uzhavan_current_farmer_id() OR public.uzhavan_current_role() = 'admin');

ALTER TABLE public.conversation_messages ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS conversation_messages_scoped ON public.conversation_messages;
DROP POLICY IF EXISTS conversation_messages_select_scoped ON public.conversation_messages;
CREATE POLICY conversation_messages_select_scoped ON public.conversation_messages FOR SELECT TO authenticated USING (
    EXISTS (
        SELECT 1 FROM public.conversations c
        WHERE c.id = conversation_messages.conversation_id
          AND (
              c.farmer_id = public.uzhavan_current_farmer_id()
              OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
                  SELECT 1 FROM public.farmers f WHERE f.id = c.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
              ))
              OR public.uzhavan_current_role() = 'admin'
          )
    )
    OR (public.uzhavan_current_role() = 'expert' AND EXISTS (
        SELECT 1 FROM public.support_cases sc JOIN public.expert_assignments ea ON ea.support_case_id = sc.id
        WHERE sc.conversation_id = conversation_messages.conversation_id AND ea.expert_id = public.uzhavan_current_expert_id()
    ))
);
DROP POLICY IF EXISTS conversation_messages_insert_scoped ON public.conversation_messages;
CREATE POLICY conversation_messages_insert_scoped ON public.conversation_messages FOR INSERT TO authenticated WITH CHECK (
    EXISTS (
        SELECT 1 FROM public.conversations c
        WHERE c.id = conversation_messages.conversation_id
          AND (c.farmer_id = public.uzhavan_current_farmer_id() OR public.uzhavan_current_role() = 'admin')
    )
);

ALTER TABLE public.support_cases ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS support_cases_scoped_access ON public.support_cases;
DROP POLICY IF EXISTS support_cases_select_scoped ON public.support_cases;
CREATE POLICY support_cases_select_scoped ON public.support_cases FOR SELECT TO authenticated USING (
    farmer_id = public.uzhavan_current_farmer_id()
    OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
        SELECT 1 FROM public.farmers f WHERE f.id = support_cases.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
    ))
    OR (public.uzhavan_current_role() = 'expert' AND EXISTS (
        SELECT 1 FROM public.expert_assignments ea
        WHERE ea.support_case_id = support_cases.id AND ea.expert_id = public.uzhavan_current_expert_id()
    ))
    OR public.uzhavan_current_role() = 'admin'
);
DROP POLICY IF EXISTS support_cases_write_scoped ON public.support_cases;
DROP POLICY IF EXISTS support_cases_insert_scoped ON public.support_cases;
CREATE POLICY support_cases_insert_scoped ON public.support_cases FOR INSERT TO authenticated WITH CHECK (
    farmer_id = public.uzhavan_current_farmer_id()
    OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
        SELECT 1 FROM public.farmers f WHERE f.id = support_cases.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
    ))
    OR public.uzhavan_current_role() = 'admin'
);
DROP POLICY IF EXISTS support_cases_update_scoped ON public.support_cases;
CREATE POLICY support_cases_update_scoped ON public.support_cases FOR UPDATE TO authenticated
    USING (
        farmer_id = public.uzhavan_current_farmer_id()
        OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
            SELECT 1 FROM public.farmers f WHERE f.id = support_cases.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
        ))
        OR (public.uzhavan_current_role() = 'expert' AND EXISTS (
            SELECT 1 FROM public.expert_assignments ea
            WHERE ea.support_case_id = support_cases.id AND ea.expert_id = public.uzhavan_current_expert_id()
        ))
        OR public.uzhavan_current_role() = 'admin'
    )
    WITH CHECK (
        farmer_id = public.uzhavan_current_farmer_id()
        OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
            SELECT 1 FROM public.farmers f WHERE f.id = support_cases.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
        ))
        OR (public.uzhavan_current_role() = 'expert' AND EXISTS (
            SELECT 1 FROM public.expert_assignments ea
            WHERE ea.support_case_id = support_cases.id AND ea.expert_id = public.uzhavan_current_expert_id()
        ))
        OR public.uzhavan_current_role() = 'admin'
    );

ALTER TABLE public.case_updates ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS case_updates_select_scoped ON public.case_updates;
CREATE POLICY case_updates_select_scoped ON public.case_updates FOR SELECT TO authenticated USING (
    EXISTS (
        SELECT 1 FROM public.support_cases sc
        WHERE sc.id = case_updates.support_case_id
          AND (
              (sc.farmer_id = public.uzhavan_current_farmer_id() AND COALESCE(case_updates.is_internal, FALSE) = FALSE)
              OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
                  SELECT 1 FROM public.farmers f WHERE f.id = sc.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
              ))
              OR (public.uzhavan_current_role() = 'expert' AND EXISTS (
                  SELECT 1 FROM public.expert_assignments ea WHERE ea.support_case_id = sc.id AND ea.expert_id = public.uzhavan_current_expert_id()
              ))
              OR public.uzhavan_current_role() = 'admin'
          )
    )
);
DROP POLICY IF EXISTS case_updates_insert_scoped ON public.case_updates;
CREATE POLICY case_updates_insert_scoped ON public.case_updates FOR INSERT TO authenticated WITH CHECK (
    (public.uzhavan_current_role() = 'expert' AND EXISTS (
        SELECT 1 FROM public.expert_assignments ea WHERE ea.support_case_id = case_updates.support_case_id AND ea.expert_id = public.uzhavan_current_expert_id()
    ))
    OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
        SELECT 1 FROM public.support_cases sc JOIN public.farmers f ON f.id = sc.farmer_id
        WHERE sc.id = case_updates.support_case_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
    ))
    OR public.uzhavan_current_role() = 'admin'
);

ALTER TABLE public.experts ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.experts FROM anon;
DROP POLICY IF EXISTS experts_read_authenticated ON public.experts;
CREATE POLICY experts_read_authenticated ON public.experts FOR SELECT TO authenticated USING (
    user_id = public.uzhavan_current_user_id()
    OR (public.uzhavan_current_role() = 'farmer' AND EXISTS (
        SELECT 1 FROM public.expert_assignments ea
        JOIN public.support_cases sc ON sc.id = ea.support_case_id
        WHERE ea.expert_id = experts.id AND sc.farmer_id = public.uzhavan_current_farmer_id()
    ))
    OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
        SELECT 1 FROM public.expert_assignments ea
        JOIN public.support_cases sc ON sc.id = ea.support_case_id
        JOIN public.farmers f ON f.id = sc.farmer_id
        WHERE ea.expert_id = experts.id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
    ))
    OR public.uzhavan_current_role() = 'admin'
);
DROP POLICY IF EXISTS experts_write_self_or_admin ON public.experts;
DROP POLICY IF EXISTS experts_update_self_or_admin ON public.experts;
CREATE POLICY experts_update_self_or_admin ON public.experts FOR UPDATE TO authenticated
    USING (user_id = public.uzhavan_current_user_id() OR public.uzhavan_current_role() = 'admin')
    WITH CHECK (user_id = public.uzhavan_current_user_id() OR public.uzhavan_current_role() = 'admin');
DROP POLICY IF EXISTS experts_insert_admin ON public.experts;
CREATE POLICY experts_insert_admin ON public.experts FOR INSERT TO authenticated WITH CHECK (public.uzhavan_current_role() = 'admin');

ALTER TABLE public.expert_assignments ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS expert_assignments_scoped ON public.expert_assignments;
DROP POLICY IF EXISTS expert_assignments_select_scoped ON public.expert_assignments;
CREATE POLICY expert_assignments_select_scoped ON public.expert_assignments FOR SELECT TO authenticated USING (
    expert_id = public.uzhavan_current_expert_id()
    OR EXISTS (SELECT 1 FROM public.support_cases sc WHERE sc.id = expert_assignments.support_case_id AND sc.farmer_id = public.uzhavan_current_farmer_id())
    OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
        SELECT 1 FROM public.support_cases sc JOIN public.farmers f ON f.id = sc.farmer_id
        WHERE sc.id = expert_assignments.support_case_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
    ))
    OR public.uzhavan_current_role() = 'admin'
);
DROP POLICY IF EXISTS expert_assignments_write_staff ON public.expert_assignments;
DROP POLICY IF EXISTS expert_assignments_insert_staff ON public.expert_assignments;
CREATE POLICY expert_assignments_insert_staff ON public.expert_assignments FOR INSERT TO authenticated WITH CHECK (
    (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
        SELECT 1 FROM public.support_cases sc JOIN public.farmers f ON f.id = sc.farmer_id
        WHERE sc.id = expert_assignments.support_case_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
    ))
    OR public.uzhavan_current_role() = 'admin'
);
DROP POLICY IF EXISTS expert_assignments_update_scoped ON public.expert_assignments;
CREATE POLICY expert_assignments_update_scoped ON public.expert_assignments FOR UPDATE TO authenticated
    USING (
        expert_id = public.uzhavan_current_expert_id()
        OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
            SELECT 1 FROM public.support_cases sc JOIN public.farmers f ON f.id = sc.farmer_id
            WHERE sc.id = expert_assignments.support_case_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
        ))
        OR public.uzhavan_current_role() = 'admin'
    )
    WITH CHECK (
        expert_id = public.uzhavan_current_expert_id()
        OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
            SELECT 1 FROM public.support_cases sc JOIN public.farmers f ON f.id = sc.farmer_id
            WHERE sc.id = expert_assignments.support_case_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
        ))
        OR public.uzhavan_current_role() = 'admin'
    );

ALTER TABLE public.knowledge_documents ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS knowledge_documents_read_verified ON public.knowledge_documents;
CREATE POLICY knowledge_documents_read_verified ON public.knowledge_documents FOR SELECT TO authenticated USING (
    (auth.uid() IS NOT NULL AND COALESCE(is_verified, FALSE) = TRUE AND COALESCE(verification_status, 'verified') = 'verified')
    OR public.uzhavan_current_role() IN ('expert', 'fpo_staff', 'admin')
);
DROP POLICY IF EXISTS knowledge_documents_write_staff ON public.knowledge_documents;
DROP POLICY IF EXISTS knowledge_documents_insert_staff ON public.knowledge_documents;
CREATE POLICY knowledge_documents_insert_staff ON public.knowledge_documents FOR INSERT TO authenticated
    WITH CHECK (public.uzhavan_current_role() IN ('expert', 'admin'));
DROP POLICY IF EXISTS knowledge_documents_update_staff ON public.knowledge_documents;
CREATE POLICY knowledge_documents_update_staff ON public.knowledge_documents FOR UPDATE TO authenticated
    USING (public.uzhavan_current_role() IN ('expert', 'admin'))
    WITH CHECK (public.uzhavan_current_role() IN ('expert', 'admin'));

ALTER TABLE public.knowledge_chunks ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS knowledge_chunks_read_verified ON public.knowledge_chunks;
CREATE POLICY knowledge_chunks_read_verified ON public.knowledge_chunks FOR SELECT TO authenticated USING (
    (auth.uid() IS NOT NULL AND EXISTS (
        SELECT 1 FROM public.knowledge_documents kd
        WHERE kd.id = knowledge_chunks.document_id
          AND COALESCE(kd.is_verified, FALSE) = TRUE
          AND COALESCE(kd.verification_status, 'verified') = 'verified'
    ))
    OR public.uzhavan_current_role() IN ('expert', 'fpo_staff', 'admin')
);
DROP POLICY IF EXISTS knowledge_chunks_write_staff ON public.knowledge_chunks;
DROP POLICY IF EXISTS knowledge_chunks_insert_staff ON public.knowledge_chunks;
CREATE POLICY knowledge_chunks_insert_staff ON public.knowledge_chunks FOR INSERT TO authenticated
    WITH CHECK (public.uzhavan_current_role() IN ('expert', 'admin'));

ALTER TABLE public.crop_ledger_entries ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS crop_ledger_owner_or_staff ON public.crop_ledger_entries;
DROP POLICY IF EXISTS crop_ledger_select_scoped ON public.crop_ledger_entries;
CREATE POLICY crop_ledger_select_scoped ON public.crop_ledger_entries FOR SELECT TO authenticated USING (
    farmer_id = public.uzhavan_current_farmer_id()
    OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
        SELECT 1 FROM public.farmers f WHERE f.id = crop_ledger_entries.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
    ))
    OR public.uzhavan_current_role() = 'admin'
);
DROP POLICY IF EXISTS crop_ledger_insert_owner ON public.crop_ledger_entries;
CREATE POLICY crop_ledger_insert_owner ON public.crop_ledger_entries FOR INSERT TO authenticated WITH CHECK (
    farmer_id = public.uzhavan_current_farmer_id() OR public.uzhavan_current_role() = 'admin'
);
DROP POLICY IF EXISTS crop_ledger_update_owner ON public.crop_ledger_entries;
CREATE POLICY crop_ledger_update_owner ON public.crop_ledger_entries FOR UPDATE TO authenticated
    USING (farmer_id = public.uzhavan_current_farmer_id() OR public.uzhavan_current_role() = 'admin')
    WITH CHECK (farmer_id = public.uzhavan_current_farmer_id() OR public.uzhavan_current_role() = 'admin');

-- ---------------------------------------------------------------------------
-- C. Market, Aggregation, Pre-Orders, Orders & Payments
-- ---------------------------------------------------------------------------
ALTER TABLE public.aggregation_groups ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS aggregation_groups_read_scoped ON public.aggregation_groups;
CREATE POLICY aggregation_groups_read_scoped ON public.aggregation_groups FOR SELECT TO authenticated USING (
    EXISTS (SELECT 1 FROM public.aggregation_items ai WHERE ai.aggregation_group_id = aggregation_groups.id AND ai.farmer_id = public.uzhavan_current_farmer_id())
    OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
        SELECT 1 FROM public.aggregation_items ai JOIN public.farmers f ON f.id = ai.farmer_id
        WHERE ai.aggregation_group_id = aggregation_groups.id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
    ))
    OR (public.uzhavan_current_role() = 'buyer' AND status IN ('open', 'ready'))
    OR public.uzhavan_current_role() = 'admin'
);
DROP POLICY IF EXISTS aggregation_groups_write_staff ON public.aggregation_groups;
DROP POLICY IF EXISTS aggregation_groups_insert_staff ON public.aggregation_groups;
CREATE POLICY aggregation_groups_insert_staff ON public.aggregation_groups FOR INSERT TO authenticated
    WITH CHECK (public.uzhavan_current_role() IN ('fpo_staff', 'admin'));
DROP POLICY IF EXISTS aggregation_groups_update_staff ON public.aggregation_groups;
CREATE POLICY aggregation_groups_update_staff ON public.aggregation_groups FOR UPDATE TO authenticated
    USING (
        (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
            SELECT 1 FROM public.aggregation_items ai JOIN public.farmers f ON f.id = ai.farmer_id
            WHERE ai.aggregation_group_id = aggregation_groups.id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
        ))
        OR public.uzhavan_current_role() = 'admin'
    )
    WITH CHECK (
        (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
            SELECT 1 FROM public.aggregation_items ai JOIN public.farmers f ON f.id = ai.farmer_id
            WHERE ai.aggregation_group_id = aggregation_groups.id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
        ))
        OR public.uzhavan_current_role() = 'admin'
    );

ALTER TABLE public.aggregation_items ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS aggregation_items_scoped ON public.aggregation_items;
DROP POLICY IF EXISTS aggregation_items_select_scoped ON public.aggregation_items;
CREATE POLICY aggregation_items_select_scoped ON public.aggregation_items FOR SELECT TO authenticated USING (
    farmer_id = public.uzhavan_current_farmer_id()
    OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
        SELECT 1 FROM public.farmers f WHERE f.id = aggregation_items.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
    ))
    OR public.uzhavan_current_role() = 'admin'
);
DROP POLICY IF EXISTS aggregation_items_insert_scoped ON public.aggregation_items;
CREATE POLICY aggregation_items_insert_scoped ON public.aggregation_items FOR INSERT TO authenticated WITH CHECK (
    farmer_id = public.uzhavan_current_farmer_id()
    OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
        SELECT 1 FROM public.farmers f WHERE f.id = aggregation_items.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
    ))
    OR public.uzhavan_current_role() = 'admin'
);
DROP POLICY IF EXISTS aggregation_items_update_scoped ON public.aggregation_items;
CREATE POLICY aggregation_items_update_scoped ON public.aggregation_items FOR UPDATE TO authenticated
    USING (
        (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
            SELECT 1 FROM public.farmers f WHERE f.id = aggregation_items.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
        ))
        OR public.uzhavan_current_role() = 'admin'
    )
    WITH CHECK (
        (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
            SELECT 1 FROM public.farmers f WHERE f.id = aggregation_items.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
        ))
        OR public.uzhavan_current_role() = 'admin'
    );

ALTER TABLE public.buyers ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS buyers_self_or_staff ON public.buyers;
DROP POLICY IF EXISTS buyers_select_scoped ON public.buyers;
CREATE POLICY buyers_select_scoped ON public.buyers FOR SELECT TO authenticated USING (
    user_id = public.uzhavan_current_user_id()
    OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
        SELECT 1 FROM public.orders o JOIN public.farmers f ON f.id = o.farmer_id
        WHERE o.buyer_id = buyers.id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
    ))
    OR public.uzhavan_current_role() = 'admin'
);
DROP POLICY IF EXISTS buyers_update_self_or_admin ON public.buyers;
CREATE POLICY buyers_update_self_or_admin ON public.buyers FOR UPDATE TO authenticated
    USING (user_id = public.uzhavan_current_user_id() OR public.uzhavan_current_role() = 'admin')
    WITH CHECK (user_id = public.uzhavan_current_user_id() OR public.uzhavan_current_role() = 'admin');
DROP POLICY IF EXISTS buyers_insert_self_or_admin ON public.buyers;
CREATE POLICY buyers_insert_self_or_admin ON public.buyers FOR INSERT TO authenticated WITH CHECK (
    user_id = public.uzhavan_current_user_id() OR public.uzhavan_current_role() = 'admin'
);

ALTER TABLE public.buyer_requirements ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS buyer_requirements_read_scoped ON public.buyer_requirements;
CREATE POLICY buyer_requirements_read_scoped ON public.buyer_requirements FOR SELECT TO authenticated USING (
    buyer_id = public.uzhavan_current_buyer_id()
    OR (connection_status = 'open' AND public.uzhavan_current_role() IN ('farmer', 'fpo_staff', 'admin'))
    OR public.uzhavan_current_role() = 'admin'
);
DROP POLICY IF EXISTS buyer_requirements_write_owner ON public.buyer_requirements;
DROP POLICY IF EXISTS buyer_requirements_insert_owner ON public.buyer_requirements;
CREATE POLICY buyer_requirements_insert_owner ON public.buyer_requirements FOR INSERT TO authenticated WITH CHECK (
    buyer_id = public.uzhavan_current_buyer_id() OR public.uzhavan_current_role() = 'admin'
);
DROP POLICY IF EXISTS buyer_requirements_update_owner ON public.buyer_requirements;
CREATE POLICY buyer_requirements_update_owner ON public.buyer_requirements FOR UPDATE TO authenticated
    USING (buyer_id = public.uzhavan_current_buyer_id() OR public.uzhavan_current_role() = 'admin')
    WITH CHECK (buyer_id = public.uzhavan_current_buyer_id() OR public.uzhavan_current_role() = 'admin');

ALTER TABLE public.harvest_listings ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS harvest_listings_read_market ON public.harvest_listings;
DROP POLICY IF EXISTS harvest_listings_read_scoped ON public.harvest_listings;
CREATE POLICY harvest_listings_read_scoped ON public.harvest_listings FOR SELECT TO authenticated USING (
    farmer_id = public.uzhavan_current_farmer_id()
    OR (listing_status IN ('open', 'active', 'partially_booked') AND public.uzhavan_current_role() = 'buyer')
    OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
        SELECT 1 FROM public.farmers f WHERE f.id = harvest_listings.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
    ))
    OR public.uzhavan_current_role() = 'admin'
);
DROP POLICY IF EXISTS harvest_listings_write_owner ON public.harvest_listings;
DROP POLICY IF EXISTS harvest_listings_insert_owner ON public.harvest_listings;
CREATE POLICY harvest_listings_insert_owner ON public.harvest_listings FOR INSERT TO authenticated WITH CHECK (
    farmer_id = public.uzhavan_current_farmer_id()
    OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
        SELECT 1 FROM public.farmers f WHERE f.id = harvest_listings.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
    ))
    OR public.uzhavan_current_role() = 'admin'
);
DROP POLICY IF EXISTS harvest_listings_update_owner ON public.harvest_listings;
CREATE POLICY harvest_listings_update_owner ON public.harvest_listings FOR UPDATE TO authenticated
    USING (
        farmer_id = public.uzhavan_current_farmer_id()
        OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
            SELECT 1 FROM public.farmers f WHERE f.id = harvest_listings.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
        ))
        OR public.uzhavan_current_role() = 'admin'
    )
    WITH CHECK (
        farmer_id = public.uzhavan_current_farmer_id()
        OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
            SELECT 1 FROM public.farmers f WHERE f.id = harvest_listings.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
        ))
        OR public.uzhavan_current_role() = 'admin'
    );

ALTER TABLE public.pre_order_bookings ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS pre_order_bookings_select_scoped ON public.pre_order_bookings;
CREATE POLICY pre_order_bookings_select_scoped ON public.pre_order_bookings FOR SELECT TO authenticated USING (
    farmer_id = public.uzhavan_current_farmer_id()
    OR buyer_id = public.uzhavan_current_buyer_id()
    OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
        SELECT 1 FROM public.farmers f WHERE f.id = pre_order_bookings.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
    ))
    OR public.uzhavan_current_role() = 'admin'
);
DROP POLICY IF EXISTS pre_order_bookings_write_scoped ON public.pre_order_bookings;
DROP POLICY IF EXISTS pre_order_bookings_insert_scoped ON public.pre_order_bookings;
CREATE POLICY pre_order_bookings_insert_scoped ON public.pre_order_bookings FOR INSERT TO authenticated WITH CHECK (
    buyer_id = public.uzhavan_current_buyer_id() OR public.uzhavan_current_role() = 'admin'
);
DROP POLICY IF EXISTS pre_order_bookings_update_scoped ON public.pre_order_bookings;
CREATE POLICY pre_order_bookings_update_scoped ON public.pre_order_bookings FOR UPDATE TO authenticated
    USING (
        farmer_id = public.uzhavan_current_farmer_id()
        OR buyer_id = public.uzhavan_current_buyer_id()
        OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
            SELECT 1 FROM public.farmers f WHERE f.id = pre_order_bookings.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
        ))
        OR public.uzhavan_current_role() = 'admin'
    )
    WITH CHECK (
        farmer_id = public.uzhavan_current_farmer_id()
        OR buyer_id = public.uzhavan_current_buyer_id()
        OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
            SELECT 1 FROM public.farmers f WHERE f.id = pre_order_bookings.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
        ))
        OR public.uzhavan_current_role() = 'admin'
    );

ALTER TABLE public.negotiation_offers ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS negotiation_offers_scoped ON public.negotiation_offers;
DROP POLICY IF EXISTS negotiation_offers_select_scoped ON public.negotiation_offers;
CREATE POLICY negotiation_offers_select_scoped ON public.negotiation_offers FOR SELECT TO authenticated USING (
    EXISTS (
        SELECT 1 FROM public.pre_order_bookings b
        WHERE b.id = negotiation_offers.booking_id
          AND (
              b.farmer_id = public.uzhavan_current_farmer_id()
              OR b.buyer_id = public.uzhavan_current_buyer_id()
              OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
                  SELECT 1 FROM public.farmers f WHERE f.id = b.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
              ))
              OR public.uzhavan_current_role() = 'admin'
          )
    )
);
DROP POLICY IF EXISTS negotiation_offers_insert_scoped ON public.negotiation_offers;
CREATE POLICY negotiation_offers_insert_scoped ON public.negotiation_offers FOR INSERT TO authenticated WITH CHECK (
    offered_by_user_id = public.uzhavan_current_user_id()
    AND EXISTS (
        SELECT 1 FROM public.pre_order_bookings b
        WHERE b.id = negotiation_offers.booking_id
          AND (b.farmer_id = public.uzhavan_current_farmer_id() OR b.buyer_id = public.uzhavan_current_buyer_id() OR public.uzhavan_current_role() = 'admin')
    )
);

ALTER TABLE public.audit_logs ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS audit_logs_staff_admin_only ON public.audit_logs;
CREATE POLICY audit_logs_staff_admin_only ON public.audit_logs FOR SELECT TO authenticated USING (
    public.uzhavan_current_role() = 'admin'
);

ALTER TABLE public.orders ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS orders_scoped_access ON public.orders;
DROP POLICY IF EXISTS orders_select_scoped ON public.orders;
CREATE POLICY orders_select_scoped ON public.orders FOR SELECT TO authenticated USING (
    farmer_id = public.uzhavan_current_farmer_id()
    OR buyer_id = public.uzhavan_current_buyer_id()
    OR EXISTS (
        SELECT 1 FROM public.transport_jobs tj
        WHERE tj.order_id = orders.id AND tj.transporter_id = public.uzhavan_current_transporter_id()
    )
    OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
        SELECT 1 FROM public.farmers f WHERE f.id = orders.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
    ))
    OR public.uzhavan_current_role() = 'admin'
);
DROP POLICY IF EXISTS orders_write_staff ON public.orders;
DROP POLICY IF EXISTS orders_insert_staff ON public.orders;
CREATE POLICY orders_insert_staff ON public.orders FOR INSERT TO authenticated WITH CHECK (
    (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
        SELECT 1 FROM public.farmers f WHERE f.id = orders.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
    ))
    OR public.uzhavan_current_role() = 'admin'
);
DROP POLICY IF EXISTS orders_update_staff ON public.orders;
CREATE POLICY orders_update_staff ON public.orders FOR UPDATE TO authenticated
    USING (
        (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
            SELECT 1 FROM public.farmers f WHERE f.id = orders.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
        ))
        OR public.uzhavan_current_role() = 'admin'
    )
    WITH CHECK (
        (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
            SELECT 1 FROM public.farmers f WHERE f.id = orders.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
        ))
        OR public.uzhavan_current_role() = 'admin'
    );

ALTER TABLE public.farmer_allocations ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS farmer_allocations_scoped ON public.farmer_allocations;
CREATE POLICY farmer_allocations_scoped ON public.farmer_allocations FOR SELECT TO authenticated USING (
    farmer_id = public.uzhavan_current_farmer_id()
    OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
        SELECT 1 FROM public.farmers f WHERE f.id = farmer_allocations.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
    ))
    OR public.uzhavan_current_role() = 'admin'
);
DROP POLICY IF EXISTS farmer_allocations_write_staff ON public.farmer_allocations;
DROP POLICY IF EXISTS farmer_allocations_insert_staff ON public.farmer_allocations;
CREATE POLICY farmer_allocations_insert_staff ON public.farmer_allocations FOR INSERT TO authenticated WITH CHECK (
    (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
        SELECT 1 FROM public.farmers f WHERE f.id = farmer_allocations.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
    ))
    OR public.uzhavan_current_role() = 'admin'
);

ALTER TABLE public.order_cost_breakdowns ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS order_cost_breakdowns_scoped ON public.order_cost_breakdowns;
CREATE POLICY order_cost_breakdowns_scoped ON public.order_cost_breakdowns FOR SELECT TO authenticated USING (
    EXISTS (
        SELECT 1 FROM public.orders o
        WHERE o.id = order_cost_breakdowns.order_id
          AND (
              o.farmer_id = public.uzhavan_current_farmer_id()
              OR o.buyer_id = public.uzhavan_current_buyer_id()
              OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
                  SELECT 1 FROM public.farmers f WHERE f.id = o.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
              ))
              OR public.uzhavan_current_role() = 'admin'
          )
    )
);
DROP POLICY IF EXISTS order_cost_breakdowns_write_staff ON public.order_cost_breakdowns;
DROP POLICY IF EXISTS order_cost_breakdowns_insert_staff ON public.order_cost_breakdowns;
CREATE POLICY order_cost_breakdowns_insert_staff ON public.order_cost_breakdowns FOR INSERT TO authenticated WITH CHECK (
    public.uzhavan_current_role() = 'admin'
    OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
        SELECT 1 FROM public.orders o JOIN public.farmers f ON f.id = o.farmer_id
        WHERE o.id = order_cost_breakdowns.order_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
    ))
);

ALTER TABLE public.payments ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS payments_scoped_access ON public.payments;
DROP POLICY IF EXISTS payments_select_scoped ON public.payments;
CREATE POLICY payments_select_scoped ON public.payments FOR SELECT TO authenticated USING (
    farmer_id = public.uzhavan_current_farmer_id()
    OR buyer_id = public.uzhavan_current_buyer_id()
    OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
        SELECT 1 FROM public.farmers f WHERE f.id = payments.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
    ))
    OR public.uzhavan_current_role() = 'admin'
);
DROP POLICY IF EXISTS payments_write_scoped ON public.payments;
DROP POLICY IF EXISTS payments_insert_scoped ON public.payments;
CREATE POLICY payments_insert_scoped ON public.payments FOR INSERT TO authenticated WITH CHECK (
    buyer_id = public.uzhavan_current_buyer_id()
    OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
        SELECT 1 FROM public.farmers f WHERE f.id = payments.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
    ))
    OR public.uzhavan_current_role() = 'admin'
);
DROP POLICY IF EXISTS payments_update_scoped ON public.payments;
CREATE POLICY payments_update_scoped ON public.payments FOR UPDATE TO authenticated
    USING (
        (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
            SELECT 1 FROM public.farmers f WHERE f.id = payments.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
        ))
        OR public.uzhavan_current_role() = 'admin'
    )
    WITH CHECK (
        (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
            SELECT 1 FROM public.farmers f WHERE f.id = payments.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
        ))
        OR public.uzhavan_current_role() = 'admin'
    );

ALTER TABLE public.payment_transactions ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS payment_transactions_scoped ON public.payment_transactions;
CREATE POLICY payment_transactions_scoped ON public.payment_transactions FOR SELECT TO authenticated USING (
    farmer_id = public.uzhavan_current_farmer_id()
    OR buyer_id = public.uzhavan_current_buyer_id()
    OR EXISTS (SELECT 1 FROM public.payments p WHERE p.id = payment_transactions.payment_id AND (p.farmer_id = public.uzhavan_current_farmer_id() OR p.buyer_id = public.uzhavan_current_buyer_id()))
    OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
        SELECT 1 FROM public.farmers f WHERE f.id = payment_transactions.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
    ))
    OR public.uzhavan_current_role() = 'admin'
);
DROP POLICY IF EXISTS payment_transactions_write_staff ON public.payment_transactions;
DROP POLICY IF EXISTS payment_transactions_insert_staff ON public.payment_transactions;
CREATE POLICY payment_transactions_insert_staff ON public.payment_transactions FOR INSERT TO authenticated WITH CHECK (
    (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
        SELECT 1 FROM public.farmers f WHERE f.id = payment_transactions.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
    ))
    OR public.uzhavan_current_role() = 'admin'
);

ALTER TABLE public.farmer_settlements ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS farmer_settlements_scoped ON public.farmer_settlements;
CREATE POLICY farmer_settlements_scoped ON public.farmer_settlements FOR SELECT TO authenticated USING (
    farmer_id = public.uzhavan_current_farmer_id()
    OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
        SELECT 1 FROM public.farmers f WHERE f.id = farmer_settlements.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
    ))
    OR public.uzhavan_current_role() = 'admin'
);
DROP POLICY IF EXISTS farmer_settlements_write_staff ON public.farmer_settlements;
DROP POLICY IF EXISTS farmer_settlements_insert_staff ON public.farmer_settlements;
CREATE POLICY farmer_settlements_insert_staff ON public.farmer_settlements FOR INSERT TO authenticated WITH CHECK (
    (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
        SELECT 1 FROM public.farmers f WHERE f.id = farmer_settlements.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
    ))
    OR public.uzhavan_current_role() = 'admin'
);

ALTER TABLE public.payment_reminders ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS payment_reminders_scoped ON public.payment_reminders;
CREATE POLICY payment_reminders_scoped ON public.payment_reminders FOR SELECT TO authenticated USING (
    EXISTS (
        SELECT 1 FROM public.orders o
        WHERE o.id = payment_reminders.order_id
          AND (
              o.farmer_id = public.uzhavan_current_farmer_id()
              OR o.buyer_id = public.uzhavan_current_buyer_id()
              OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
                  SELECT 1 FROM public.farmers f WHERE f.id = o.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
              ))
              OR public.uzhavan_current_role() = 'admin'
          )
    )
);
DROP POLICY IF EXISTS payment_reminders_write_staff ON public.payment_reminders;
DROP POLICY IF EXISTS payment_reminders_insert_staff ON public.payment_reminders;
CREATE POLICY payment_reminders_insert_staff ON public.payment_reminders FOR INSERT TO authenticated WITH CHECK (
    (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
        SELECT 1 FROM public.orders o JOIN public.farmers f ON f.id = o.farmer_id
        WHERE o.id = payment_reminders.order_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
    ))
    OR public.uzhavan_current_role() = 'admin'
);

ALTER TABLE public.trade_messages ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS trade_messages_scoped ON public.trade_messages;
DROP POLICY IF EXISTS trade_messages_select_scoped ON public.trade_messages;
CREATE POLICY trade_messages_select_scoped ON public.trade_messages FOR SELECT TO authenticated USING (
    sender_user_id = public.uzhavan_current_user_id()
    OR EXISTS (
        SELECT 1 FROM public.pre_order_bookings b
        WHERE b.id = trade_messages.booking_id
          AND (
              b.farmer_id = public.uzhavan_current_farmer_id()
              OR b.buyer_id = public.uzhavan_current_buyer_id()
              OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
                  SELECT 1 FROM public.farmers f WHERE f.id = b.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
              ))
          )
    )
    OR public.uzhavan_current_role() = 'admin'
);
DROP POLICY IF EXISTS trade_messages_insert_scoped ON public.trade_messages;
CREATE POLICY trade_messages_insert_scoped ON public.trade_messages FOR INSERT TO authenticated WITH CHECK (
    sender_user_id = public.uzhavan_current_user_id() OR public.uzhavan_current_role() = 'admin'
);

-- ---------------------------------------------------------------------------
-- D. Logistics, FPO Support & IVR/SMS Multi-Channel
-- ---------------------------------------------------------------------------
ALTER TABLE public.transporters ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS transporters_self_or_staff ON public.transporters;
DROP POLICY IF EXISTS transporters_select_scoped ON public.transporters;
CREATE POLICY transporters_select_scoped ON public.transporters FOR SELECT TO authenticated USING (
    user_id = public.uzhavan_current_user_id()
    OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
        SELECT 1 FROM public.transport_jobs tj JOIN public.orders o ON o.id = tj.order_id JOIN public.farmers f ON f.id = o.farmer_id
        WHERE tj.transporter_id = transporters.id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
    ))
    OR public.uzhavan_current_role() = 'admin'
);
DROP POLICY IF EXISTS transporters_update_self_or_admin ON public.transporters;
CREATE POLICY transporters_update_self_or_admin ON public.transporters FOR UPDATE TO authenticated
    USING (user_id = public.uzhavan_current_user_id() OR public.uzhavan_current_role() = 'admin')
    WITH CHECK (user_id = public.uzhavan_current_user_id() OR public.uzhavan_current_role() = 'admin');

ALTER TABLE public.vehicles ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS vehicles_owner_or_staff ON public.vehicles;
DROP POLICY IF EXISTS vehicles_select_scoped ON public.vehicles;
CREATE POLICY vehicles_select_scoped ON public.vehicles FOR SELECT TO authenticated USING (
    transporter_id = public.uzhavan_current_transporter_id()
    OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
        SELECT 1 FROM public.transport_jobs tj
        JOIN public.orders o ON o.id = tj.order_id
        JOIN public.farmers f ON f.id = o.farmer_id
        WHERE tj.vehicle_id = vehicles.id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
    ))
    OR public.uzhavan_current_role() = 'admin'
);
DROP POLICY IF EXISTS vehicles_insert_owner ON public.vehicles;
CREATE POLICY vehicles_insert_owner ON public.vehicles FOR INSERT TO authenticated WITH CHECK (
    transporter_id = public.uzhavan_current_transporter_id() OR public.uzhavan_current_role() = 'admin'
);
DROP POLICY IF EXISTS vehicles_update_owner ON public.vehicles;
CREATE POLICY vehicles_update_owner ON public.vehicles FOR UPDATE TO authenticated
    USING (transporter_id = public.uzhavan_current_transporter_id() OR public.uzhavan_current_role() = 'admin')
    WITH CHECK (transporter_id = public.uzhavan_current_transporter_id() OR public.uzhavan_current_role() = 'admin');

ALTER TABLE public.transport_jobs ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS transport_jobs_select_scoped ON public.transport_jobs;
CREATE POLICY transport_jobs_select_scoped ON public.transport_jobs FOR SELECT TO authenticated USING (
    transporter_id = public.uzhavan_current_transporter_id()
    OR EXISTS (
        SELECT 1 FROM public.orders o
        WHERE o.id = transport_jobs.order_id
          AND (
              o.farmer_id = public.uzhavan_current_farmer_id()
              OR o.buyer_id = public.uzhavan_current_buyer_id()
              OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
                  SELECT 1 FROM public.farmers f WHERE f.id = o.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
              ))
          )
    )
    OR public.uzhavan_current_role() = 'admin'
);
DROP POLICY IF EXISTS transport_jobs_write_scoped ON public.transport_jobs;
DROP POLICY IF EXISTS transport_jobs_insert_staff ON public.transport_jobs;
CREATE POLICY transport_jobs_insert_staff ON public.transport_jobs FOR INSERT TO authenticated WITH CHECK (
    (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
        SELECT 1 FROM public.orders o JOIN public.farmers f ON f.id = o.farmer_id
        WHERE o.id = transport_jobs.order_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
    ))
    OR public.uzhavan_current_role() = 'admin'
);
DROP POLICY IF EXISTS transport_jobs_update_scoped ON public.transport_jobs;
CREATE POLICY transport_jobs_update_scoped ON public.transport_jobs FOR UPDATE TO authenticated
    USING (
        transporter_id = public.uzhavan_current_transporter_id()
        OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
            SELECT 1 FROM public.orders o JOIN public.farmers f ON f.id = o.farmer_id
            WHERE o.id = transport_jobs.order_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
        ))
        OR public.uzhavan_current_role() = 'admin'
    )
    WITH CHECK (
        (transporter_id = public.uzhavan_current_transporter_id() AND EXISTS (
            SELECT 1 FROM public.transport_jobs existing_tj
            WHERE existing_tj.id = transport_jobs.id
              AND existing_tj.order_id = transport_jobs.order_id
              AND existing_tj.transporter_id = public.uzhavan_current_transporter_id()
        ))
        OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
            SELECT 1 FROM public.orders o JOIN public.farmers f ON f.id = o.farmer_id
            WHERE o.id = transport_jobs.order_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
        ))
        OR public.uzhavan_current_role() = 'admin'
    );

ALTER TABLE public.logistics_updates ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS logistics_updates_select_scoped ON public.logistics_updates;
CREATE POLICY logistics_updates_select_scoped ON public.logistics_updates FOR SELECT TO authenticated USING (
    EXISTS (
        SELECT 1 FROM public.orders o
        WHERE o.id = logistics_updates.order_id
          AND (
              o.farmer_id = public.uzhavan_current_farmer_id()
              OR o.buyer_id = public.uzhavan_current_buyer_id()
              OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
                  SELECT 1 FROM public.farmers f WHERE f.id = o.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
              ))
          )
    )
    OR EXISTS (
        SELECT 1 FROM public.transport_jobs tj
        WHERE tj.order_id = logistics_updates.order_id AND tj.transporter_id = public.uzhavan_current_transporter_id()
    )
    OR public.uzhavan_current_role() = 'admin'
);
DROP POLICY IF EXISTS logistics_updates_insert_scoped ON public.logistics_updates;
CREATE POLICY logistics_updates_insert_scoped ON public.logistics_updates FOR INSERT TO authenticated WITH CHECK (
    EXISTS (
        SELECT 1 FROM public.transport_jobs tj
        WHERE tj.order_id = logistics_updates.order_id AND tj.transporter_id = public.uzhavan_current_transporter_id()
    )
    OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
        SELECT 1 FROM public.orders o JOIN public.farmers f ON f.id = o.farmer_id
        WHERE o.id = logistics_updates.order_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
    ))
    OR public.uzhavan_current_role() = 'admin'
);

ALTER TABLE public.fpo_officers ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS fpo_officers_read_authenticated ON public.fpo_officers;
CREATE POLICY fpo_officers_read_authenticated ON public.fpo_officers FOR SELECT TO authenticated USING (
    user_id = public.uzhavan_current_user_id()
    OR EXISTS (
        SELECT 1 FROM public.farmers f
        WHERE f.id = public.uzhavan_current_farmer_id() AND f.assigned_fpo_officer_id = fpo_officers.id
    )
    OR public.uzhavan_current_role() = 'admin'
);
DROP POLICY IF EXISTS fpo_officers_write_admin ON public.fpo_officers;
DROP POLICY IF EXISTS fpo_officers_insert_admin ON public.fpo_officers;
CREATE POLICY fpo_officers_insert_admin ON public.fpo_officers FOR INSERT TO authenticated
    WITH CHECK (public.uzhavan_current_role() = 'admin');
DROP POLICY IF EXISTS fpo_officers_update_admin ON public.fpo_officers;
CREATE POLICY fpo_officers_update_admin ON public.fpo_officers FOR UPDATE TO authenticated
    USING (public.uzhavan_current_role() = 'admin')
    WITH CHECK (public.uzhavan_current_role() = 'admin');

ALTER TABLE public.local_support_contacts ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS local_support_contacts_read_verified ON public.local_support_contacts;
CREATE POLICY local_support_contacts_read_verified ON public.local_support_contacts FOR SELECT TO authenticated USING (
    (auth.uid() IS NOT NULL AND COALESCE(is_active, TRUE) = TRUE AND COALESCE(is_verified, TRUE) = TRUE)
    OR public.uzhavan_current_role() = 'admin'
);
DROP POLICY IF EXISTS local_support_contacts_write_staff ON public.local_support_contacts;
DROP POLICY IF EXISTS local_support_contacts_insert_admin ON public.local_support_contacts;
CREATE POLICY local_support_contacts_insert_admin ON public.local_support_contacts FOR INSERT TO authenticated
    WITH CHECK (public.uzhavan_current_role() = 'admin');

ALTER TABLE public.ivr_call_sessions ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS ivr_sessions_staff_or_owner ON public.ivr_call_sessions;
CREATE POLICY ivr_sessions_staff_or_owner ON public.ivr_call_sessions FOR SELECT TO authenticated USING (
    farmer_id = public.uzhavan_current_farmer_id()
    OR user_id = public.uzhavan_current_user_id()
    OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
        SELECT 1 FROM public.farmers f WHERE f.id = ivr_call_sessions.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
    ))
    OR public.uzhavan_current_role() = 'admin'
);

ALTER TABLE public.ivr_interaction_logs ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS ivr_interaction_logs_scoped ON public.ivr_interaction_logs;
CREATE POLICY ivr_interaction_logs_scoped ON public.ivr_interaction_logs FOR SELECT TO authenticated USING (
    EXISTS (
        SELECT 1 FROM public.ivr_call_sessions s
        WHERE s.id = ivr_interaction_logs.session_id
          AND (
              s.farmer_id = public.uzhavan_current_farmer_id()
              OR s.user_id = public.uzhavan_current_user_id()
              OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
                  SELECT 1 FROM public.farmers f WHERE f.id = s.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
              ))
          )
    )
    OR public.uzhavan_current_role() = 'admin'
);

ALTER TABLE public.telephony_webhook_events ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS telephony_webhooks_staff_admin ON public.telephony_webhook_events;
CREATE POLICY telephony_webhooks_staff_admin ON public.telephony_webhook_events FOR SELECT TO authenticated USING (
    public.uzhavan_current_role() = 'admin'
);

ALTER TABLE public.callback_requests ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS callback_requests_staff_or_owner ON public.callback_requests;
DROP POLICY IF EXISTS callback_requests_scoped ON public.callback_requests;
DROP POLICY IF EXISTS callback_requests_select_scoped ON public.callback_requests;
CREATE POLICY callback_requests_select_scoped ON public.callback_requests FOR SELECT TO authenticated USING (
    farmer_id = public.uzhavan_current_farmer_id()
    OR (public.uzhavan_current_role() = 'fpo_staff' AND (
        assigned_officer_id = public.uzhavan_current_fpo_officer_id()
        OR assigned_user_id = public.uzhavan_current_user_id()
        OR EXISTS (SELECT 1 FROM public.farmers f WHERE f.id = callback_requests.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id())
    ))
    OR (public.uzhavan_current_role() = 'expert' AND assigned_user_id = public.uzhavan_current_user_id())
    OR public.uzhavan_current_role() = 'admin'
);
DROP POLICY IF EXISTS callback_requests_insert_scoped ON public.callback_requests;
CREATE POLICY callback_requests_insert_scoped ON public.callback_requests FOR INSERT TO authenticated WITH CHECK (
    farmer_id = public.uzhavan_current_farmer_id() OR public.uzhavan_current_role() = 'admin'
);
DROP POLICY IF EXISTS callback_requests_update_scoped ON public.callback_requests;
CREATE POLICY callback_requests_update_scoped ON public.callback_requests FOR UPDATE TO authenticated
    USING (
        (public.uzhavan_current_role() = 'fpo_staff' AND (
            assigned_officer_id = public.uzhavan_current_fpo_officer_id()
            OR assigned_user_id = public.uzhavan_current_user_id()
        ))
        OR (public.uzhavan_current_role() = 'expert' AND assigned_user_id = public.uzhavan_current_user_id())
        OR public.uzhavan_current_role() = 'admin'
    )
    WITH CHECK (
        (public.uzhavan_current_role() = 'fpo_staff' AND (
            assigned_officer_id = public.uzhavan_current_fpo_officer_id()
            OR assigned_user_id = public.uzhavan_current_user_id()
        ) AND (
            farmer_id IS NULL OR EXISTS (
                SELECT 1 FROM public.farmers f
                WHERE f.id = callback_requests.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
            )
        ))
        OR (public.uzhavan_current_role() = 'expert' AND assigned_user_id = public.uzhavan_current_user_id())
        OR public.uzhavan_current_role() = 'admin'
    );

ALTER TABLE public.call_attempts ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS call_attempts_staff_or_assigned ON public.call_attempts;
DROP POLICY IF EXISTS call_attempts_select_scoped ON public.call_attempts;
CREATE POLICY call_attempts_select_scoped ON public.call_attempts FOR SELECT TO authenticated USING (
    staff_user_id = public.uzhavan_current_user_id()
    OR officer_user_id = public.uzhavan_current_user_id()
    OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
        SELECT 1 FROM public.callback_requests cr
        WHERE cr.id = call_attempts.callback_request_id AND cr.assigned_officer_id = public.uzhavan_current_fpo_officer_id()
    ))
    OR public.uzhavan_current_role() = 'admin'
);
DROP POLICY IF EXISTS call_attempts_insert_scoped ON public.call_attempts;
CREATE POLICY call_attempts_insert_scoped ON public.call_attempts FOR INSERT TO authenticated WITH CHECK (
    (public.uzhavan_current_role() IN ('fpo_staff', 'expert') AND EXISTS (
        SELECT 1 FROM public.callback_requests cr
        WHERE cr.id = call_attempts.callback_request_id
          AND (cr.assigned_officer_id = public.uzhavan_current_fpo_officer_id() OR cr.assigned_user_id = public.uzhavan_current_user_id())
    ))
    OR public.uzhavan_current_role() = 'admin'
);

ALTER TABLE public.sms_message_logs ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS sms_logs_staff_or_owner ON public.sms_message_logs;
CREATE POLICY sms_logs_staff_or_owner ON public.sms_message_logs FOR SELECT TO authenticated USING (
    farmer_id = public.uzhavan_current_farmer_id()
    OR user_id = public.uzhavan_current_user_id()
    OR (public.uzhavan_current_role() = 'fpo_staff' AND EXISTS (
        SELECT 1 FROM public.farmers f WHERE f.id = sms_message_logs.farmer_id AND f.assigned_fpo_officer_id = public.uzhavan_current_fpo_officer_id()
    ))
    OR public.uzhavan_current_role() = 'admin'
);

COMMIT;
