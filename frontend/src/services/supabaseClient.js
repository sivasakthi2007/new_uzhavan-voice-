import { createClient } from '@supabase/supabase-js';
import { api } from './api';

let clientPromise = null;
let cachedConfig = null;

export async function getSupabaseRuntimeConfig() {
  if (cachedConfig) return cachedConfig;
  const cfg = await api.getSupabaseConfig();
  cachedConfig = cfg;
  return cfg;
}

export async function getSupabaseClient() {
  if (!clientPromise) {
    clientPromise = (async () => {
      const cfg = await getSupabaseRuntimeConfig();
      if (
        !cfg?.supabase_auth_enabled ||
        !cfg?.supabase_configured ||
        !cfg?.supabase_url ||
        !cfg?.supabase_publishable_key
      ) {
        return null;
      }
      return createClient(cfg.supabase_url, cfg.supabase_publishable_key, {
        auth: {
          persistSession: true,
          autoRefreshToken: true,
          detectSessionInUrl: true,
        },
      });
    })();
  }
  return clientPromise;
}

export function resetSupabaseClientForTests() {
  clientPromise = null;
  cachedConfig = null;
}
