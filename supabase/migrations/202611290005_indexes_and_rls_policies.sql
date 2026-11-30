-- UZHAVAN360 Supabase PostgreSQL Migration 005: Indexes, Auth Role Helper & Row-Level Security (RLS)

-- Performance Indexes
CREATE INDEX IF NOT EXISTS idx_users_supabase_uid ON users(supabase_uid);
CREATE INDEX IF NOT EXISTS idx_farmers_user_id ON farmers(user_id);
CREATE INDEX IF NOT EXISTS idx_farmers_district ON farmers(district);
CREATE INDEX IF NOT EXISTS idx_farms_farmer_id ON farms(farmer_id);
CREATE INDEX IF NOT EXISTS idx_crops_farmer_id ON crops(farmer_id);
CREATE INDEX IF NOT EXISTS idx_support_cases_farmer_id ON support_cases(farmer_id);
CREATE INDEX IF NOT EXISTS idx_support_cases_status ON support_cases(status);
CREATE INDEX IF NOT EXISTS idx_harvest_listings_farmer_id ON harvest_listings(farmer_id);
CREATE INDEX IF NOT EXISTS idx_harvest_listings_status_crop ON harvest_listings(listing_status, crop_name);
CREATE INDEX IF NOT EXISTS idx_pre_order_bookings_listing ON pre_order_bookings(harvest_listing_id);
CREATE INDEX IF NOT EXISTS idx_pre_order_bookings_farmer ON pre_order_bookings(farmer_id);
CREATE INDEX IF NOT EXISTS idx_pre_order_bookings_buyer ON pre_order_bookings(buyer_id);
CREATE INDEX IF NOT EXISTS idx_orders_farmer_id ON orders(farmer_id);
CREATE INDEX IF NOT EXISTS idx_orders_buyer_id ON orders(buyer_id);
CREATE INDEX IF NOT EXISTS idx_payments_order_id ON payments(order_id);
CREATE INDEX IF NOT EXISTS idx_payments_farmer_id ON payments(farmer_id);
CREATE INDEX IF NOT EXISTS idx_transport_jobs_order_id ON transport_jobs(order_id);
CREATE INDEX IF NOT EXISTS idx_ivr_sessions_phone ON ivr_call_sessions(caller_phone_normalized);
CREATE INDEX IF NOT EXISTS idx_callback_requests_phone_status ON callback_requests(caller_phone_normalized, callback_status);
CREATE INDEX IF NOT EXISTS idx_sms_logs_farmer ON sms_message_logs(farmer_id);

-- Helper function to inspect authenticated UZHAVAN360 user role from Supabase Auth UID
CREATE OR REPLACE FUNCTION public.uzhavan_current_role()
RETURNS TEXT
LANGUAGE SQL
STABLE
SECURITY DEFINER
AS $$
    SELECT role FROM public.users WHERE supabase_uid = auth.uid() LIMIT 1;
$$;

CREATE OR REPLACE FUNCTION public.uzhavan_current_farmer_id()
RETURNS BIGINT
LANGUAGE SQL
STABLE
SECURITY DEFINER
AS $$
    SELECT f.id
    FROM public.farmers f
    JOIN public.users u ON u.id = f.user_id
    WHERE u.supabase_uid = auth.uid()
    LIMIT 1;
$$;

-- Enable Row Level Security (RLS) on sensitive domain tables
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE farmers ENABLE ROW LEVEL SECURITY;
ALTER TABLE farms ENABLE ROW LEVEL SECURITY;
ALTER TABLE crops ENABLE ROW LEVEL SECURITY;
ALTER TABLE farm_resources ENABLE ROW LEVEL SECURITY;
ALTER TABLE harvest_records ENABLE ROW LEVEL SECURITY;
ALTER TABLE harvest_listings ENABLE ROW LEVEL SECURITY;
ALTER TABLE pre_order_bookings ENABLE ROW LEVEL SECURITY;
ALTER TABLE orders ENABLE ROW LEVEL SECURITY;
ALTER TABLE payments ENABLE ROW LEVEL SECURITY;
ALTER TABLE support_cases ENABLE ROW LEVEL SECURITY;
ALTER TABLE callback_requests ENABLE ROW LEVEL SECURITY;
ALTER TABLE ivr_call_sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE sms_message_logs ENABLE ROW LEVEL SECURITY;

-- Service-role / backend direct policies & role-scoped Supabase Auth policies
CREATE POLICY users_self_or_staff ON users
    FOR SELECT USING (
        supabase_uid = auth.uid()
        OR public.uzhavan_current_role() IN ('fpo_staff', 'admin')
    );

CREATE POLICY farmers_owner_or_staff ON farmers
    FOR ALL USING (
        id = public.uzhavan_current_farmer_id()
        OR public.uzhavan_current_role() IN ('fpo_staff', 'expert', 'admin')
    );

CREATE POLICY farms_owner_or_staff ON farms
    FOR ALL USING (
        farmer_id = public.uzhavan_current_farmer_id()
        OR public.uzhavan_current_role() IN ('fpo_staff', 'expert', 'admin')
    );

CREATE POLICY crops_owner_or_staff ON crops
    FOR ALL USING (
        farmer_id = public.uzhavan_current_farmer_id()
        OR public.uzhavan_current_role() IN ('fpo_staff', 'expert', 'admin')
    );

CREATE POLICY harvest_listings_read_market ON harvest_listings
    FOR SELECT USING (
        farmer_id = public.uzhavan_current_farmer_id()
        OR public.uzhavan_current_role() IN ('fpo_staff', 'buyer', 'admin')
    );

CREATE POLICY harvest_listings_write_owner ON harvest_listings
    FOR INSERT WITH CHECK (
        farmer_id = public.uzhavan_current_farmer_id()
        OR public.uzhavan_current_role() IN ('fpo_staff', 'admin')
    );

CREATE POLICY orders_scoped_access ON orders
    FOR SELECT USING (
        farmer_id = public.uzhavan_current_farmer_id()
        OR public.uzhavan_current_role() IN ('fpo_staff', 'buyer', 'transporter', 'admin')
    );

CREATE POLICY payments_scoped_access ON payments
    FOR SELECT USING (
        farmer_id = public.uzhavan_current_farmer_id()
        OR public.uzhavan_current_role() IN ('fpo_staff', 'buyer', 'admin')
    );

CREATE POLICY support_cases_scoped_access ON support_cases
    FOR ALL USING (
        farmer_id = public.uzhavan_current_farmer_id()
        OR public.uzhavan_current_role() IN ('fpo_staff', 'expert', 'admin')
    );

CREATE POLICY callback_requests_staff_or_owner ON callback_requests
    FOR ALL USING (
        farmer_id = public.uzhavan_current_farmer_id()
        OR public.uzhavan_current_role() IN ('fpo_staff', 'expert', 'admin')
    );

CREATE POLICY ivr_sessions_staff_or_owner ON ivr_call_sessions
    FOR SELECT USING (
        farmer_id = public.uzhavan_current_farmer_id()
        OR public.uzhavan_current_role() IN ('fpo_staff', 'admin')
    );

CREATE POLICY sms_logs_staff_or_owner ON sms_message_logs
    FOR SELECT USING (
        farmer_id = public.uzhavan_current_farmer_id()
        OR public.uzhavan_current_role() IN ('fpo_staff', 'admin')
    );
