import React, { createContext, useContext, useEffect, useRef, useState } from 'react';
import { api, getAuthToken, setAuthToken } from '../services/api';
import { getSupabaseClient, getSupabaseRuntimeConfig } from '../services/supabaseClient';
import {
  clearDemoSession,
  createDemoRegistration,
  getDemoAccountByRole,
  restoreDemoSession,
  saveDemoSession,
} from '../services/demoAuth';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [authMode, setAuthMode] = useState(null);
  const [loading, setLoading] = useState(true);
  const [lang, setLang] = useState('ta');
  const [isOnline, setIsOnline] = useState(typeof navigator !== 'undefined' ? navigator.onLine : true);
  const [systemHealth, setSystemHealth] = useState(null);
  const [supabaseConfig, setSupabaseConfig] = useState(null);
  const langRef = useRef(lang);
  langRef.current = lang;
  const exchangeInFlightRef = useRef(null);

  useEffect(() => {
    const onOnline = () => setIsOnline(true);
    const onOffline = () => setIsOnline(false);
    window.addEventListener('online', onOnline);
    window.addEventListener('offline', onOffline);
    return () => {
      window.removeEventListener('online', onOnline);
      window.removeEventListener('offline', onOffline);
    };
  }, []);

  const applyAuthSession = (res) => {
    setAuthToken(res.access_token);
    setUser(res.user);
    setAuthMode(res.auth_mode);
    if (res.user?.preferred_language) setLang(res.user.preferred_language);
    return res.user;
  };

  const exchangeSupabaseTokenSingleFlight = async (sbToken, preferredLang) => {
    if (exchangeInFlightRef.current) {
      return exchangeInFlightRef.current;
    }
    const promise = (async () => {
      try {
        const res = await api.exchangeSupabaseSession(sbToken, preferredLang);
        return applyAuthSession(res);
      } finally {
        exchangeInFlightRef.current = null;
      }
    })();
    exchangeInFlightRef.current = promise;
    return promise;
  };

  useEffect(() => {
    let active = true;
    let subscription = null;

    async function tryExchangeSupabaseSession(sb) {
      if (!sb) return false;
      const { data, error } = await sb.auth.getSession();
      if (error || !data?.session?.access_token) return false;
      try {
        await exchangeSupabaseTokenSingleFlight(data.session.access_token, langRef.current);
        return true;
      } catch {
        return false;
      }
    }

    async function bootstrap() {
      try {
        const health = await api.health();
        if (active) setSystemHealth(health);
      } catch {
        // backend may still be starting
      }

      let sb = null;
      try {
        const cfg = await getSupabaseRuntimeConfig();
        if (active) setSupabaseConfig(cfg);
        sb = await getSupabaseClient();
      } catch {
        // Supabase config optional
      }

      if (sb?.auth?.onAuthStateChange) {
        const { data: listener } = sb.auth.onAuthStateChange(async (event, session) => {
          if (!active) return;
          if (event === 'TOKEN_REFRESHED' && session?.access_token) {
            try {
              await exchangeSupabaseTokenSingleFlight(session.access_token, langRef.current);
            } catch {
              if (active) {
                setAuthToken('');
                setUser(null);
                setAuthMode(null);
              }
            }
          } else if (event === 'SIGNED_OUT') {
            setAuthToken('');
            setUser(null);
            setAuthMode(null);
          }
        });
        subscription = listener?.subscription || null;
      }

      // Check for demo session before real token bootstrap
      const demoSession = restoreDemoSession();
      if (demoSession) {
        if (active) {
          setUser(demoSession.user);
          setAuthMode(demoSession.auth_mode);
          if (demoSession.user.preferred_language) setLang(demoSession.user.preferred_language);
          setLoading(false);
        }
        return;
      }

      const token = getAuthToken();
      if (token) {
        try {
          const me = await api.me();
          if (active) {
            setUser(me);
            if (me.preferred_language) setLang(me.preferred_language);
          }
          if (active) setLoading(false);
          return;
        } catch (err) {
          if (err?.status === 401 || err?.status === 403) {
            setAuthToken('');
          }
        }
      }

      await tryExchangeSupabaseSession(sb);
      if (active) setLoading(false);
    }

    bootstrap();
    return () => {
      active = false;
      subscription?.unsubscribe?.();
    };
  }, []);

  const demoLogin = async (role, farmerId = null) => {
    const res = await api.demoLogin(role, farmerId);
    return applyAuthSession(res);
  };

  const passwordLogin = async (username, password) => {
    const res = await api.login(username, password);
    return applyAuthSession(res);
  };

  const registerWithEmail = async ({ fullName, email, password, preferredLanguage }) => {
    return api.register({
      full_name: fullName,
      email,
      password,
      preferred_language: preferredLanguage || lang,
    });
  };

  const supabaseLogin = async (email, password) => {
    const sb = await getSupabaseClient();
    if (!sb) {
      throw new Error('Supabase Auth is not configured in this environment.');
    }
    const { data, error } = await sb.auth.signInWithPassword({ email: email.trim(), password });
    if (error) {
      throw new Error(error.message || 'Supabase sign-in failed');
    }
    const sbToken = data?.session?.access_token;
    if (!sbToken) {
      throw new Error('Email confirmation is required before signing in.');
    }
    try {
      return await exchangeSupabaseTokenSingleFlight(sbToken, lang);
    } catch (err) {
      if (err?.status === 409) {
        err.supabaseAccessToken = sbToken;
      }
      throw err;
    }
  };

  const supabaseSignUp = async ({
    email,
    password,
    fullName,
    phone,
    village,
    district,
    preferredLanguage,
  }) => {
    const sb = await getSupabaseClient();
    if (!sb) {
      throw new Error('Supabase Auth is not configured in this environment.');
    }
    const effectiveLang = preferredLanguage || lang;
    // Security: never pass any role metadata; backend assigns default 'farmer' role.
    const { data, error } = await sb.auth.signUp({
      email: email.trim(),
      password,
      options: {
        data: {
          full_name: fullName.trim(),
          phone: phone?.trim() || undefined,
          village: village?.trim() || undefined,
          district: district?.trim() || undefined,
          preferred_language: effectiveLang,
        },
      },
    });
    if (error) {
      throw new Error(error.message || 'Supabase sign-up failed');
    }
    const sbToken = data?.session?.access_token;
    if (!sbToken) {
      return { user: null, requiresEmailConfirmation: true, email: email.trim() };
    }
    let loggedUser = await exchangeSupabaseTokenSingleFlight(sbToken, effectiveLang);
    if (
      loggedUser.role === 'farmer' &&
      !loggedUser.farmer_id &&
      fullName?.trim() &&
      phone?.trim() &&
      village?.trim() &&
      district?.trim()
    ) {
      await api.createFarmer({
        full_name: fullName.trim(),
        phone: phone.trim(),
        village: village.trim(),
        district: district.trim(),
        preferred_language: effectiveLang,
      });
      loggedUser = await api.me();
      setUser(loggedUser);
    }
    return { user: loggedUser, requiresEmailConfirmation: false, email: email.trim() };
  };

  const completeFarmerProfile = async (payload) => {
    await api.createFarmer(payload);
    const me = await api.me();
    setUser(me);
    if (me.preferred_language) setLang(me.preferred_language);
    return me;
  };

  const supabaseClaim = async (supabaseAccessToken, username, password) => {
    const res = await api.claimSupabaseAccount(supabaseAccessToken, username.trim(), password);
    return applyAuthSession(res);
  };

  const registerFarmer = async (payload) => {
    const res = await api.createFarmer(payload);
    if (res.access_token) {
      setAuthToken(res.access_token);
      const me = await api.me();
      setUser(me);
      setAuthMode('farmer_registration');
      if (me.preferred_language) setLang(me.preferred_language);
      return { farmer: res.farmer, user: me };
    }
    return { farmer: res.farmer, user: null };
  };

  const frontendDemoLogin = (role) => {
    const demoUser = getDemoAccountByRole(role);
    if (!demoUser) throw new Error(`No demo account for role '${role}'`);
    saveDemoSession(demoUser);
    setUser(demoUser);
    setAuthMode('frontend_demo');
    if (demoUser.preferred_language) setLang(demoUser.preferred_language);
    return demoUser;
  };

  const frontendDemoRegister = ({ fullName, email }) => {
    const demoUser = createDemoRegistration({ fullName, email });
    saveDemoSession(demoUser);
    setUser(demoUser);
    setAuthMode('frontend_demo');
    if (demoUser.preferred_language) setLang(demoUser.preferred_language);
    return demoUser;
  };

  const logout = async () => {
    // Clear demo session first (always safe, no-op if not demo)
    clearDemoSession();
    try {
      await api.logout();
    } catch {
      // ignore if token already expired
    }
    try {
      const sb = await getSupabaseClient();
      if (sb) await sb.auth.signOut();
    } catch {
      // ignore signOut failure
    }
    setAuthToken('');
    setUser(null);
    setAuthMode(null);
  };

  const refreshMe = async () => {
    const me = await api.me();
    setUser(me);
    return me;
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        authMode,
        loading,
        lang,
        setLang,
        isOnline,
        systemHealth,
        supabaseConfig,
        demoLogin,
        passwordLogin,
        registerWithEmail,
        supabaseLogin,
        supabaseSignUp,
        supabaseClaim,
        completeFarmerProfile,
        registerFarmer,
        frontendDemoLogin,
        frontendDemoRegister,
        logout,
        refreshMe,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
}
