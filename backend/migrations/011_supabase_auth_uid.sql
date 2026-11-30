-- Migration 011: Add supabase_uid column on users for Supabase Auth identity linking
ALTER TABLE users ADD COLUMN supabase_uid TEXT;
CREATE UNIQUE INDEX IF NOT EXISTS ix_users_supabase_uid ON users(supabase_uid);
