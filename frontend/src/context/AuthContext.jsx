import React, { createContext, useContext, useEffect, useState } from 'react';
import { api, getAuthToken, setAuthToken } from '../services/api';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [authMode, setAuthMode] = useState(null);
  const [loading, setLoading] = useState(true);
  const [lang, setLang] = useState('ta');
  const [isOnline, setIsOnline] = useState(typeof navigator !== 'undefined' ? navigator.onLine : true);
  const [systemHealth, setSystemHealth] = useState(null);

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

  useEffect(() => {
    async function bootstrap() {
      try {
        const health = await api.health();
        setSystemHealth(health);
      } catch {
        // backend may still be starting
      }
      const token = getAuthToken();
      if (!token) {
        setLoading(false);
        return;
      }
      try {
        const me = await api.me();
        setUser(me);
        if (me.preferred_language) setLang(me.preferred_language);
      } catch (err) {
        if (err?.status === 401 || err?.status === 403) {
          setAuthToken('');
        }
      } finally {
        setLoading(false);
      }
    }
    bootstrap();
  }, []);

  const demoLogin = async (role, farmerId = null) => {
    const res = await api.demoLogin(role, farmerId);
    setAuthToken(res.access_token);
    setUser(res.user);
    setAuthMode(res.auth_mode);
    if (res.user.preferred_language) setLang(res.user.preferred_language);
    return res.user;
  };

  const passwordLogin = async (username, password) => {
    const res = await api.login(username, password);
    setAuthToken(res.access_token);
    setUser(res.user);
    setAuthMode(res.auth_mode);
    if (res.user.preferred_language) setLang(res.user.preferred_language);
    return res.user;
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

  const logout = async () => {
    try {
      await api.logout();
    } catch {
      // ignore if token already expired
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
        demoLogin,
        passwordLogin,
        registerFarmer,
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
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
