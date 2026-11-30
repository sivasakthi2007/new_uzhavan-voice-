import React from 'react';
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import App from '../App';
import { isBackendDisconnectedInDeploy } from '../services/api';

describe('Email + Password Auth Flow (Local SQLite Mode)', () => {
  beforeEach(() => {
    sessionStorage.clear();
    window.history.pushState({}, '', '/');
  });

  it('rejects password mismatch, registers, logs in, restores session on refresh, and logs out', async () => {
    let loggedIn = false;
    const mockUser = {
      id: 99,
      username: 'siva_test',
      email: 'siva@example.com',
      role: 'farmer',
      full_name: 'Siva Farmer',
      preferred_language: 'en',
      is_demo: false,
      farmer_id: null,
    };

    const fetchMock = vi.fn(async (url, opts = {}) => {
      if (url.endsWith('/health')) {
        return { ok: true, status: 200, json: async () => ({ status: 'healthy', nlp_provider: 'demo_rule_fallback' }) };
      }
      if (url.endsWith('/auth/supabase/config')) {
        return {
          ok: true,
          status: 200,
          json: async () => ({ supabase_configured: false, supabase_auth_enabled: false, publishable_key_configured: false }),
        };
      }
      if (url.endsWith('/auth/demo-accounts')) {
        return { ok: true, status: 200, json: async () => ({ demo_auth_enabled: false, farmers: [], staff: [] }) };
      }
      if (url.endsWith('/auth/register')) {
        return { ok: true, status: 201, json: async () => ({ access_token: 'tok-reg', auth_mode: 'password_auth', user: mockUser }) };
      }
      if (url.endsWith('/auth/login')) {
        loggedIn = true;
        return { ok: true, status: 200, json: async () => ({ access_token: 'tok-live', auth_mode: 'password_auth', user: mockUser }) };
      }
      if (url.endsWith('/auth/me')) {
        if (!loggedIn || !opts.headers?.Authorization) {
          return { ok: false, status: 401, json: async () => ({ detail: 'Unauthorized' }) };
        }
        return { ok: true, status: 200, json: async () => mockUser };
      }
      if (url.endsWith('/auth/logout')) {
        loggedIn = false;
        return { ok: true, status: 200, json: async () => ({ status: 'logged_out' }) };
      }
      return { ok: true, status: 200, json: async () => ({}) };
    });
    vi.stubGlobal('fetch', fetchMock);

    const { unmount } = render(<App />);

    // Switch to Register
    await waitFor(() => expect(screen.getByLabelText(/Email|மின்னஞ்சல்/i)).toBeInTheDocument());
    fireEvent.click(screen.getByText(/Farmer Sign Up|புதிய விவசாயி பதிவு/i));

    fireEvent.change(screen.getByLabelText(/Full Name|முழுப் பெயர்/i), { target: { value: 'Siva Farmer' } });
    fireEvent.change(screen.getByLabelText(/^Email|^மின்னஞ்சல்/i), { target: { value: 'siva@example.com' } });
    fireEvent.change(screen.getByLabelText(/^Password|^கடவுச்சொல் \*/i), { target: { value: 'secret123' } });
    fireEvent.change(screen.getByLabelText(/Confirm Password|உறுதிப்படுத்தவும்/i), { target: { value: 'mismatch' } });
    fireEvent.click(screen.getByRole('button', { name: /Register|பதிவு செய்/i }));

    await waitFor(() => expect(screen.getByText(/Passwords do not match|பொருந்தவில்லை/i)).toBeInTheDocument());
    expect(fetchMock.mock.calls.some(([u]) => u.endsWith('/auth/register'))).toBe(false);

    // Fix confirm password and register
    fireEvent.change(screen.getByLabelText(/Confirm Password|உறுதிப்படுத்தவும்/i), { target: { value: 'secret123' } });
    fireEvent.click(screen.getByRole('button', { name: /Register|பதிவு செய்/i }));

    await waitFor(() => expect(screen.getByText(/Account created|கணக்கு உருவாக்கப்பட்டது/i)).toBeInTheDocument());

    // Login with email & password
    fireEvent.change(screen.getByLabelText(/^Password|^கடவுச்சொல்/i), { target: { value: 'secret123' } });
    fireEvent.click(screen.getByRole('button', { name: /^Sign In$|^உள்நுழை$/i }));

    await waitFor(() => expect(window.location.pathname).toBe('/farmer/home'));
    expect(sessionStorage.getItem('uzhavan360_session_token')).toBe('tok-live');

    // Simulate page refresh
    unmount();
    render(<App />);
    await waitFor(() => expect(window.location.pathname).toBe('/farmer/home'));

    // Logout
    fireEvent.click(screen.getByRole('button', { name: /Logout|வெளியேறு/i }));
    await waitFor(() => expect(window.location.pathname).toBe('/'));
    expect(sessionStorage.getItem('uzhavan360_session_token')).toBeNull();
  });
});

describe('Deployed Frontend Without Backend Safeguard', () => {
  const originalLocation = window.location;

  afterEach(() => {
    vi.unstubAllEnvs();
    vi.unstubAllGlobals();
    Object.defineProperty(window, 'location', {
      configurable: true,
      value: originalLocation,
    });
  });

  it('keeps local dev enabled and blocks auth requests on deployed host when VITE_API_BASE_URL is missing', async () => {
    expect(isBackendDisconnectedInDeploy()).toBe(false);

    vi.stubEnv('PROD', true);
    vi.stubEnv('VITE_API_BASE_URL', '');
    Object.defineProperty(window, 'location', {
      configurable: true,
      value: { ...originalLocation, hostname: 'uzhavan360.vercel.app', pathname: '/' },
    });

    expect(isBackendDisconnectedInDeploy()).toBe(true);

    const fetchMock = vi.fn();
    vi.stubGlobal('fetch', fetchMock);

    render(<App />);

    await waitFor(() =>
      expect(
        screen.getByText(/Authentication is temporarily unavailable|தற்காலிகமாக கிடைக்காது/i)
      ).toBeInTheDocument()
    );

    fireEvent.change(screen.getByLabelText(/Email or Username|மின்னஞ்சல்/i), {
      target: { value: 'farmer@example.com' },
    });
    fireEvent.change(screen.getByLabelText(/^Password|^கடவுச்சொல்/i), {
      target: { value: 'secret123' },
    });
    fireEvent.click(screen.getByRole('button', { name: /^Sign In$|^உள்நுழை$/i }));

    await waitFor(() =>
      expect(
        screen.getAllByText(/backend is not connected|இணைக்கப்படாததால்/i).length
      ).toBeGreaterThanOrEqual(1)
    );
    expect(fetchMock).not.toHaveBeenCalled();
  });
});
