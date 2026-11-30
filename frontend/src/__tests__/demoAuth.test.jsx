import React from 'react';
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import App from '../App';

function mockDeployHostname(originalLocation, hostname) {
  Object.defineProperty(window, 'location', {
    configurable: true,
    value: new Proxy(originalLocation, {
      get(target, prop) {
        if (prop === 'hostname') return hostname;
        const val = Reflect.get(target, prop);
        return typeof val === 'function' ? val.bind(target) : val;
      },
    }),
  });
}

describe('Frontend Demo Authentication Mode', () => {
  const originalLocation = window.location;

  beforeEach(() => {
    sessionStorage.clear();
    localStorage.clear();
    vi.stubEnv('PROD', true);
    vi.stubEnv('VITE_API_BASE_URL', '');
    mockDeployHostname(originalLocation, 'uzhavan360-connect.vercel.app');
    window.history.pushState({}, '', '/');
    vi.stubGlobal('fetch', vi.fn());
  });

  afterEach(() => {
    vi.unstubAllEnvs();
    vi.unstubAllGlobals();
    Object.defineProperty(window, 'location', {
      configurable: true,
      value: originalLocation,
    });
  });

  it('shows Login with Demo Account directly on login page, hides backend warning in Demo Mode, and never calls fetch', async () => {
    const fetchMock = vi.fn();
    vi.stubGlobal('fetch', fetchMock);

    render(<App />);

    // "Login with Demo Account" is immediately visible on the login card
    const quickDemoBtn = await screen.findByRole('button', { name: /Login with Demo Account/i });
    expect(quickDemoBtn).toBeInTheDocument();

    // Switching to Demo Mode hides the backend-unavailable warning and shows Demo Mode notice
    fireEvent.click(screen.getByRole('button', { name: /^(Demo Mode|டெமோ முறை)$/i }));
    expect(
      screen.queryByText(/Authentication is temporarily unavailable|தற்காலிகமாக கிடைக்காது/i)
    ).not.toBeInTheDocument();
    expect(
      screen.getByText('Demo Mode – Authentication is simulated. No real account is created.')
    ).toBeInTheDocument();

    // Switch back to Account Login and click "Login with Demo Account"
    fireEvent.click(screen.getByRole('button', { name: /Account Login|கணக்கு உள்நுழைவு/i }));
    fireEvent.click(screen.getByRole('button', { name: /Login with Demo Account/i }));

    await waitFor(() =>
      expect(screen.getByRole('button', { name: /Logout|வெளியேறு/i })).toBeInTheDocument()
    );
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it('supports demo login, refresh persistence, visible demo notice, and logout without storing passwords', async () => {
    const { unmount } = render(<App />);

    // Open Demo Mode tab
    const demoTab = await screen.findByRole('button', { name: /^(Demo Mode|டெமோ முறை)$/i });
    fireEvent.click(demoTab);

    expect(
      screen.getByText('Demo Mode – Authentication is simulated. No real account is created.')
    ).toBeInTheDocument();

    // Demo login as Farmer
    fireEvent.click(screen.getByRole('button', { name: /Arumugam Pillai/i }));

    await waitFor(() =>
      expect(screen.getByRole('button', { name: /Logout|வெளியேறு/i })).toBeInTheDocument()
    );
    expect(
      screen.getByText('Demo Mode – Authentication is simulated. No real account is created.')
    ).toBeInTheDocument();

    const stored = sessionStorage.getItem('uzhavan360_demo_session');
    expect(stored).toBeTruthy();
    expect(stored).not.toContain('password');
    expect(localStorage.length).toBe(0);

    // Simulate page refresh on /farmer/home
    unmount();
    render(<App />);
    await waitFor(() =>
      expect(screen.getByRole('button', { name: /Logout|வெளியேறு/i })).toBeInTheDocument()
    );
    expect(
      screen.getByText('Demo Mode – Authentication is simulated. No real account is created.')
    ).toBeInTheDocument();

    // Logout clears demo session and returns to login page
    fireEvent.click(screen.getByRole('button', { name: /Logout|வெளியேறு/i }));
    await waitFor(() =>
      expect(screen.getByRole('button', { name: /^(Demo Mode|டெமோ முறை)$/i })).toBeInTheDocument()
    );
    expect(sessionStorage.getItem('uzhavan360_demo_session')).toBeNull();
  });

  it('supports demo registration with temporary frontend-only account and opens dashboard', async () => {
    render(<App />);

    const demoTab = await screen.findByRole('button', { name: /^(Demo Mode|டெமோ முறை)$/i });
    fireEvent.click(demoTab);

    fireEvent.change(screen.getByLabelText(/Demo Full Name|முழுப் பெயர்/i), {
      target: { value: 'Kalyani Demo' },
    });
    fireEvent.change(screen.getByLabelText(/Demo Email|மின்னஞ்சல்/i), {
      target: { value: 'kalyani.demo@uzhavan360.app' },
    });
    fireEvent.click(screen.getByRole('button', { name: /Start Demo Session|டெமோ கணக்கைத் தொடங்கு/i }));

    await waitFor(() =>
      expect(screen.getByRole('button', { name: /Logout|வெளியேறு/i })).toBeInTheDocument()
    );
    expect(
      screen.getByText('Demo Mode – Authentication is simulated. No real account is created.')
    ).toBeInTheDocument();
  });

  it('keeps real auth isolated and never falls back to demo login on failure', async () => {
    // 1. Deployed preview: real login remains blocked with BACKEND_NOT_CONNECTED
    render(<App />);

    await waitFor(() =>
      expect(screen.getByLabelText(/Email or Username|மின்னஞ்சல்/i)).toBeInTheDocument()
    );
    fireEvent.change(screen.getByLabelText(/Email or Username|மின்னஞ்சல்/i), {
      target: { value: 'real.user@example.com' },
    });
    fireEvent.change(screen.getByLabelText(/^Password|^கடவுச்சொல்/i), {
      target: { value: 'wrongpass' },
    });
    fireEvent.click(screen.getByRole('button', { name: /^Sign In$|^உள்நுழை$/i }));

    await waitFor(() =>
      expect(screen.getAllByText(/backend is not connected|இணைக்கப்படாததால்/i).length).toBeGreaterThanOrEqual(1)
    );
    expect(window.location.pathname).toBe('/');
    expect(sessionStorage.getItem('uzhavan360_demo_session')).toBeNull();
  });

  it('never treats a failed local backend login (401) as demo login', async () => {
    vi.stubEnv('PROD', false);
    mockDeployHostname(originalLocation, 'localhost');
    window.history.pushState({}, '', '/');

    vi.stubGlobal(
      'fetch',
      vi.fn(async (url) => {
        if (url.endsWith('/auth/login')) {
          return { ok: false, status: 401, json: async () => ({ detail: 'Invalid email or password' }) };
        }
        if (url.endsWith('/auth/demo-accounts')) {
          return { ok: true, status: 200, json: async () => ({ demo_auth_enabled: false, farmers: [], staff: [] }) };
        }
        if (url.endsWith('/auth/supabase/config')) {
          return { ok: true, status: 200, json: async () => ({ supabase_configured: false, supabase_auth_enabled: false }) };
        }
        return { ok: true, status: 200, json: async () => ({ status: 'healthy' }) };
      })
    );

    render(<App />);

    await waitFor(() =>
      expect(screen.getByLabelText(/Email or Username|மின்னஞ்சல்/i)).toBeInTheDocument()
    );
    fireEvent.change(screen.getByLabelText(/Email or Username|மின்னஞ்சல்/i), {
      target: { value: 'real@example.com' },
    });
    fireEvent.change(screen.getByLabelText(/^Password|^கடவுச்சொல்/i), {
      target: { value: 'badpass' },
    });
    fireEvent.click(screen.getByRole('button', { name: /^Sign In$|^உள்நுழை$/i }));

    await waitFor(() => expect(screen.getByText('Invalid email or password')).toBeInTheDocument());
    expect(window.location.pathname).toBe('/');
    expect(sessionStorage.getItem('uzhavan360_demo_session')).toBeNull();
  });
});
