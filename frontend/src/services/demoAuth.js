/**
 * Frontend-only demo authentication for Vercel preview deployments.
 *
 * IMPORTANT:
 * - This is NOT real authentication. No passwords are verified, no accounts are persisted.
 * - Demo sessions are stored in sessionStorage and cleared on tab close.
 * - Never silently treats a failed real backend login as a successful demo login.
 * - No sensitive data (passwords, tokens, PII) is stored in sessionStorage.
 */

const DEMO_SESSION_KEY = 'uzhavan360_demo_session';

/** Predefined demo accounts — non-sensitive display data only. */
export const DEMO_ACCOUNTS = [
  {
    id: 'demo-farmer-1',
    username: 'demo_farmer',
    email: 'demo.farmer@uzhavan360.app',
    role: 'farmer',
    full_name: 'Arumugam Pillai',
    preferred_language: 'ta',
    is_demo: true,
    farmer_id: 9001,
    buyer_id: null,
    transporter_id: null,
  },
  {
    id: 'demo-fpo-1',
    username: 'demo_fpo_staff',
    email: 'demo.fpo@uzhavan360.app',
    role: 'fpo_staff',
    full_name: 'Kavitha Coordinator',
    preferred_language: 'en',
    is_demo: true,
    farmer_id: null,
    buyer_id: null,
    transporter_id: null,
  },
  {
    id: 'demo-buyer-1',
    username: 'demo_buyer',
    email: 'demo.buyer@uzhavan360.app',
    role: 'buyer',
    full_name: 'Rajan Buyer',
    preferred_language: 'en',
    is_demo: true,
    farmer_id: null,
    buyer_id: 9002,
    transporter_id: null,
  },
  {
    id: 'demo-transporter-1',
    username: 'demo_transporter',
    email: 'demo.transport@uzhavan360.app',
    role: 'transporter',
    full_name: 'Murugan Transport',
    preferred_language: 'ta',
    is_demo: true,
    farmer_id: null,
    buyer_id: null,
    transporter_id: 9003,
  },
];

let demoRegistrationCounter = 0;

/**
 * Create a temporary demo account from registration form data.
 * Returns a user object compatible with the auth context.
 * No password or sensitive data is stored.
 */
export function createDemoRegistration({ fullName, email }) {
  demoRegistrationCounter += 1;
  return {
    id: `demo-reg-${Date.now()}-${demoRegistrationCounter}`,
    username: email ? email.split('@')[0] : `demo_user_${demoRegistrationCounter}`,
    email: email || `demo${demoRegistrationCounter}@uzhavan360.app`,
    role: 'farmer',
    full_name: fullName || 'Demo Farmer',
    preferred_language: 'ta',
    is_demo: true,
    farmer_id: 9000 + demoRegistrationCounter,
    buyer_id: null,
    transporter_id: null,
  };
}

/**
 * Find a predefined demo account by role.
 */
export function getDemoAccountByRole(role) {
  return DEMO_ACCOUNTS.find((a) => a.role === role) || null;
}

/**
 * Persist the demo session user to sessionStorage (no passwords stored).
 */
export function saveDemoSession(user) {
  if (!user) {
    sessionStorage.removeItem(DEMO_SESSION_KEY);
    return;
  }
  sessionStorage.setItem(
    DEMO_SESSION_KEY,
    JSON.stringify({ user, auth_mode: 'frontend_demo', timestamp: Date.now() })
  );
}

/**
 * Restore a demo session from sessionStorage (page refresh persistence).
 * Returns { user, auth_mode } or null.
 */
export function restoreDemoSession() {
  try {
    const raw = sessionStorage.getItem(DEMO_SESSION_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw);
    if (parsed?.user?.is_demo && parsed?.auth_mode === 'frontend_demo') {
      return parsed;
    }
    return null;
  } catch {
    return null;
  }
}

/**
 * Clear demo session from sessionStorage.
 */
export function clearDemoSession() {
  sessionStorage.removeItem(DEMO_SESSION_KEY);
}
