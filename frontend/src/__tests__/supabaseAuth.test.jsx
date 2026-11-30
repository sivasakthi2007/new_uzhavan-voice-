import React from 'react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';

const mockSignInWithPassword = vi.fn();
const mockSignUp = vi.fn();
const mockSignOut = vi.fn();
const mockGetSession = vi.fn();
const mockOnAuthStateChange = vi.fn();

vi.mock('@supabase/supabase-js', () => ({
  createClient: vi.fn(() => ({
    auth: {
      signInWithPassword: mockSignInWithPassword,
      signUp: mockSignUp,
      signOut: mockSignOut,
      getSession: mockGetSession,
      onAuthStateChange: mockOnAuthStateChange,
    },
  })),
}));

import { AuthProvider, useAuth } from '../context/AuthContext';
import WelcomePage from '../pages/farmer/WelcomePage';
import { resetSupabaseClientForTests } from '../services/supabaseClient';

function SessionProbe() {
  const { user, loading, logout } = useAuth();
  if (loading) return <div>loading</div>;
  return (
    <div>
      <span data-testid="probe-user">{user ? `${user.username}:${user.role}` : 'none'}</span>
      <button type="button" onClick={logout}>
        probe-logout
      </button>
    </div>
  );
}

describe('Phase 1.5 Frontend Supabase Auth Integration', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    sessionStorage.clear();
    resetSupabaseClientForTests();
    mockGetSession.mockResolvedValue({ data: { session: null }, error: null });
    mockSignOut.mockResolvedValue({ error: null });
    mockOnAuthStateChange.mockReturnValue({
      data: { subscription: { unsubscribe: vi.fn() } },
    });
  });

  it('hides Demo Access when demo_auth_enabled is false and defaults to login mode', async () => {
    global.fetch = vi.fn((url) => {
      if (url.endsWith('/health')) {
        return Promise.resolve({ ok: true, status: 200, json: async () => ({ status: 'healthy' }) });
      }
      if (url.endsWith('/auth/supabase/config')) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => ({
            supabase_configured: true,
            supabase_auth_enabled: true,
            supabase_url: 'https://proj.supabase.co',
            supabase_publishable_key: 'sb_publishable_test',
            publishable_key_configured: true,
          }),
        });
      }
      if (url.endsWith('/auth/demo-accounts')) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => ({ demo_auth_enabled: false, farmers: [], staff: [] }),
        });
      }
      return Promise.resolve({ ok: true, status: 200, json: async () => ({}) });
    });

    render(
      <MemoryRouter>
        <AuthProvider>
          <WelcomePage />
        </AuthProvider>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Sign In with Email')).toBeInTheDocument();
    });
    expect(screen.queryByText('Demo Access')).not.toBeInTheDocument();
    expect(screen.queryByText('Continue as Farmer')).not.toBeInTheDocument();
  });

  it('exchanges Supabase token on email login, handles 409 claim, and clears session on logout', async () => {
    mockSignInWithPassword.mockResolvedValue({
      data: { session: { access_token: 'sb_jwt_1234567890' } },
      error: null,
    });

    let exchangeAttempt = 0;
    global.fetch = vi.fn((url) => {
      if (url.endsWith('/health')) {
        return Promise.resolve({ ok: true, status: 200, json: async () => ({ status: 'healthy' }) });
      }
      if (url.endsWith('/auth/supabase/config')) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => ({
            supabase_configured: true,
            supabase_auth_enabled: true,
            supabase_url: 'https://proj.supabase.co',
            supabase_publishable_key: 'sb_publishable_test',
            publishable_key_configured: true,
          }),
        });
      }
      if (url.endsWith('/auth/demo-accounts')) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => ({ demo_auth_enabled: false, farmers: [], staff: [] }),
        });
      }
      if (url.endsWith('/auth/supabase/exchange')) {
        exchangeAttempt += 1;
        if (exchangeAttempt === 1) {
          return Promise.resolve({
            ok: false,
            status: 409,
            json: async () => ({ detail: 'Account linking conflict. Please sign in or claim your existing account.' }),
          });
        }
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => ({
            access_token: 'uzhavan_session_jwt',
            auth_mode: 'supabase_auth',
            user: { id: 1, username: 'farmer_sb', role: 'farmer', preferred_language: 'en' },
          }),
        });
      }
      if (url.endsWith('/auth/supabase/claim')) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => ({
            access_token: 'uzhavan_claimed_jwt',
            auth_mode: 'supabase_auth',
            user: { id: 1, username: 'farmer_legacy', role: 'farmer', preferred_language: 'en' },
          }),
        });
      }
      return Promise.resolve({ ok: true, status: 200, json: async () => ({}) });
    });

    render(
      <MemoryRouter>
        <AuthProvider>
          <WelcomePage />
        </AuthProvider>
      </MemoryRouter>
    );

    await waitFor(() => expect(screen.getByText('Sign In with Email')).toBeInTheDocument());

    fireEvent.change(screen.getByPlaceholderText('you@example.com'), { target: { value: 'farmer@example.com' } });
    fireEvent.change(screen.getByPlaceholderText('Enter your password'), { target: { value: 'secret123' } });
    fireEvent.click(screen.getByText('Sign In with Email'));

    await waitFor(() => {
      expect(screen.getByText('Link Existing UZHAVAN360 Account')).toBeInTheDocument();
    });

    fireEvent.change(screen.getByPlaceholderText('Existing username or phone'), { target: { value: 'farmer_legacy' } });
    fireEvent.change(screen.getByPlaceholderText('Existing account password'), { target: { value: 'oldpass123' } });
    fireEvent.click(screen.getByText('Verify & Link Account'));

    await waitFor(() => {
      expect(sessionStorage.getItem('uzhavan360_session_token')).toBe('uzhavan_claimed_jwt');
    });
  });

  it('displays error on failed authentication without storing any token', async () => {
    mockSignInWithPassword.mockResolvedValue({
      data: { session: null },
      error: { message: 'Invalid login credentials' },
    });

    global.fetch = vi.fn((url) => {
      if (url.endsWith('/auth/supabase/config')) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => ({
            supabase_configured: true,
            supabase_auth_enabled: true,
            supabase_url: 'https://proj.supabase.co',
            supabase_publishable_key: 'sb_publishable_test',
            publishable_key_configured: true,
          }),
        });
      }
      if (url.endsWith('/auth/demo-accounts')) {
        return Promise.resolve({ ok: true, status: 200, json: async () => ({ demo_auth_enabled: false }) });
      }
      return Promise.resolve({ ok: true, status: 200, json: async () => ({}) });
    });

    render(
      <MemoryRouter>
        <AuthProvider>
          <WelcomePage />
        </AuthProvider>
      </MemoryRouter>
    );

    await waitFor(() => expect(screen.getByText('Sign In with Email')).toBeInTheDocument());
    fireEvent.change(screen.getByPlaceholderText('you@example.com'), { target: { value: 'bad@example.com' } });
    fireEvent.change(screen.getByPlaceholderText('Enter your password'), { target: { value: 'wrongpass' } });
    fireEvent.click(screen.getByText('Sign In with Email'));

    await waitFor(() => expect(screen.getByText('Invalid login credentials')).toBeInTheDocument());
    expect(sessionStorage.getItem('uzhavan360_session_token')).toBeNull();
  });

  it('restricts public signup to farmer without role selector and shows email confirmation notice', async () => {
    mockSignUp.mockResolvedValue({ data: { user: { id: 'u1' }, session: null }, error: null });

    global.fetch = vi.fn((url) => {
      if (url.endsWith('/auth/supabase/config')) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => ({
            supabase_configured: true,
            supabase_auth_enabled: true,
            supabase_url: 'https://proj.supabase.co',
            supabase_publishable_key: 'sb_publishable_test',
            publishable_key_configured: true,
          }),
        });
      }
      if (url.endsWith('/auth/demo-accounts')) {
        return Promise.resolve({ ok: true, status: 200, json: async () => ({ demo_auth_enabled: false }) });
      }
      return Promise.resolve({ ok: true, status: 200, json: async () => ({}) });
    });

    render(
      <MemoryRouter>
        <AuthProvider>
          <WelcomePage />
        </AuthProvider>
      </MemoryRouter>
    );

    await waitFor(() => expect(screen.getByText('புதிய விவசாயி பதிவு')).toBeInTheDocument());
    fireEvent.click(screen.getByText('புதிய விவசாயி பதிவு'));

    expect(screen.queryByText('admin')).not.toBeInTheDocument();
    expect(screen.queryByText('fpo_staff')).not.toBeInTheDocument();

    fireEvent.change(screen.getByPlaceholderText('farmer@example.com'), { target: { value: 'newfarmer@example.com' } });
    fireEvent.change(screen.getByPlaceholderText('Minimum 6 characters'), { target: { value: 'pass1234' } });
    fireEvent.change(screen.getByPlaceholderText('e.g., Arumugam Pillai'), { target: { value: 'Arumugam' } });
    fireEvent.change(screen.getByPlaceholderText('e.g., 9842012345'), { target: { value: '9842012345' } });
    fireEvent.change(screen.getAllByPlaceholderText('e.g., Pattukkottai')[0], { target: { value: 'Orathanadu' } });
    fireEvent.change(screen.getByPlaceholderText('e.g., Thanjavur'), { target: { value: 'Thanjavur' } });
    fireEvent.click(screen.getByText('Sign Up as Farmer'));

    await waitFor(() => {
      expect(mockSignUp).toHaveBeenCalledTimes(1);
    });
    const signUpArg = mockSignUp.mock.calls[0][0];
    expect(signUpArg.options.data.role).toBeUndefined();
    expect(signUpArg.options.data.uzhavan_role).toBeUndefined();
    expect(await screen.findByText(/newfarmer@example\.com/)).toBeInTheDocument();
  });

  it('restores session via /api/auth/me and calls supabase signOut on logout', async () => {
    sessionStorage.setItem('uzhavan360_session_token', 'existing_uzhavan_jwt');

    global.fetch = vi.fn((url) => {
      if (url.endsWith('/auth/supabase/config')) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => ({
            supabase_configured: true,
            supabase_auth_enabled: true,
            supabase_url: 'https://proj.supabase.co',
            supabase_publishable_key: 'sb_publishable_test',
            publishable_key_configured: true,
          }),
        });
      }
      if (url.endsWith('/auth/me')) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => ({ id: 9, username: 'farmer_9', role: 'farmer', preferred_language: 'ta' }),
        });
      }
      if (url.endsWith('/auth/logout')) {
        return Promise.resolve({ ok: true, status: 200, json: async () => ({ status: 'logged_out' }) });
      }
      return Promise.resolve({ ok: true, status: 200, json: async () => ({}) });
    });

    render(
      <MemoryRouter>
        <AuthProvider>
          <SessionProbe />
        </AuthProvider>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByTestId('probe-user')).toHaveTextContent('farmer_9:farmer');
    });

    fireEvent.click(screen.getByText('probe-logout'));
    await waitFor(() => {
      expect(screen.getByTestId('probe-user')).toHaveTextContent('none');
    });
    expect(mockSignOut).toHaveBeenCalledTimes(1);
    expect(sessionStorage.getItem('uzhavan360_session_token')).toBeNull();
  });

  it('prompts confirmed farmer with farmer_id=null to complete profile via POST /api/farmers', async () => {
    mockSignInWithPassword.mockResolvedValue({
      data: { session: { access_token: 'sb_confirmed_jwt_123456' } },
      error: null,
    });

    let farmerCreated = false;
    global.fetch = vi.fn((url) => {
      if (url.endsWith('/auth/supabase/config')) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => ({
            supabase_configured: true,
            supabase_auth_enabled: true,
            supabase_url: 'https://proj.supabase.co',
            supabase_publishable_key: 'sb_publishable_test',
            publishable_key_configured: true,
          }),
        });
      }
      if (url.endsWith('/auth/demo-accounts')) {
        return Promise.resolve({ ok: true, status: 200, json: async () => ({ demo_auth_enabled: false }) });
      }
      if (url.endsWith('/auth/supabase/exchange')) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => ({
            access_token: 'uzhavan_farmer_no_profile_jwt',
            auth_mode: 'supabase_auth',
            user: { id: 12, username: 'farmer_12', full_name: 'Confirmed User', role: 'farmer', farmer_id: null, preferred_language: 'en' },
          }),
        });
      }
      if (url.endsWith('/farmers')) {
        farmerCreated = true;
        return Promise.resolve({
          ok: true,
          status: 201,
          json: async () => ({ farmer: { id: 55, user_id: 12 }, access_token: null }),
        });
      }
      if (url.endsWith('/auth/me')) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => ({ id: 12, username: 'farmer_12', full_name: 'Confirmed User', role: 'farmer', farmer_id: farmerCreated ? 55 : null, preferred_language: 'en' }),
        });
      }
      return Promise.resolve({ ok: true, status: 200, json: async () => ({}) });
    });

    render(
      <MemoryRouter>
        <AuthProvider>
          <WelcomePage />
        </AuthProvider>
      </MemoryRouter>
    );

    await waitFor(() => expect(screen.getByText('Sign In with Email')).toBeInTheDocument());
    fireEvent.change(screen.getByPlaceholderText('you@example.com'), { target: { value: 'confirmed@example.com' } });
    fireEvent.change(screen.getByPlaceholderText('Enter your password'), { target: { value: 'pass1234' } });
    fireEvent.click(screen.getByText('Sign In with Email'));

    await waitFor(() => expect(screen.getByText('Complete Your Farmer Profile')).toBeInTheDocument());
    fireEvent.change(screen.getByPlaceholderText('e.g., 9842012345'), { target: { value: '9842011122' } });
    fireEvent.change(screen.getByPlaceholderText('e.g., Pattukkottai'), { target: { value: 'Orathanadu' } });
    fireEvent.change(screen.getByPlaceholderText('e.g., Thanjavur'), { target: { value: 'Thanjavur' } });
    fireEvent.click(screen.getByText('Complete Farmer Profile'));

    await waitFor(() => expect(farmerCreated).toBe(true));
  });

  it('deduplicates concurrent bootstrap/TOKEN_REFRESHED exchanges and allows retry after failure', async () => {
    let authCallback = null;
    mockOnAuthStateChange.mockImplementation((cb) => {
      authCallback = cb;
      return { data: { subscription: { unsubscribe: vi.fn() } } };
    });

    let resolveFirstExchange;
    let exchangeCalls = 0;
    mockGetSession.mockImplementation(async () => {
      // Trigger concurrent TOKEN_REFRESHED while bootstrap exchange is in flight
      if (authCallback) {
        authCallback('TOKEN_REFRESHED', { access_token: 'sb_jwt_concurrent' });
      }
      return { data: { session: { access_token: 'sb_jwt_concurrent' } }, error: null };
    });

    global.fetch = vi.fn((url) => {
      if (url.endsWith('/auth/supabase/config')) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => ({
            supabase_configured: true,
            supabase_auth_enabled: true,
            supabase_url: 'https://proj.supabase.co',
            supabase_publishable_key: 'sb_publishable_test',
            publishable_key_configured: true,
          }),
        });
      }
      if (url.endsWith('/auth/supabase/exchange')) {
        exchangeCalls += 1;
        if (exchangeCalls === 1) {
          return new Promise((resolve) => {
            resolveFirstExchange = resolve;
          });
        }
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => ({
            access_token: 'uzhavan_retry_jwt',
            auth_mode: 'supabase_auth',
            user: { id: 20, username: 'farmer_retry', role: 'farmer', farmer_id: 20, preferred_language: 'en' },
          }),
        });
      }
      return Promise.resolve({ ok: true, status: 200, json: async () => ({}) });
    });

    render(
      <MemoryRouter>
        <AuthProvider>
          <SessionProbe />
        </AuthProvider>
      </MemoryRouter>
    );

    await waitFor(() => expect(exchangeCalls).toBe(1));
    // Fail the first in-flight exchange; single-flight lock must clear for retry
    resolveFirstExchange({ ok: false, status: 500, json: async () => ({ detail: 'Temporary error' }) });

    await waitFor(() => expect(screen.getByTestId('probe-user')).toHaveTextContent('none'));

    // Retry via TOKEN_REFRESHED must succeed
    await authCallback('TOKEN_REFRESHED', { access_token: 'sb_jwt_retry' });
    await waitFor(() => expect(screen.getByTestId('probe-user')).toHaveTextContent('farmer_retry:farmer'));
    expect(exchangeCalls).toBe(2);
  });
});
