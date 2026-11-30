import React from 'react';
import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import { Home, Sprout, Mic, Store, LayoutGrid, LogOut, Languages } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { t } from '../utils/i18n';
import BrandLogo from '../components/common/BrandLogo';
import DemoModeBanner from '../components/common/DemoModeBanner';

export default function FarmerLayout() {
  const { lang, setLang, logout } = useAuth();
  const navigate = useNavigate();

  // Strictly 5 primary mobile destinations with clean icons (no cluttered bar images)
  const navItems = [
    { to: '/farmer/home', label: t(lang, 'navFarmer.home'), icon: Home },
    { to: '/farmer/farm', label: t(lang, 'navFarmer.farm'), icon: Sprout },
    { to: '/farmer/voice', label: t(lang, 'navFarmer.voice'), icon: Mic },
    { to: '/farmer/market', label: t(lang, 'navFarmer.market'), icon: Store },
    { to: '/farmer/more', label: t(lang, 'navFarmer.more'), icon: LayoutGrid },
  ];

  const handleLogout = async () => {
    await logout();
    navigate('/');
  };

  return (
    <div className="min-h-screen bg-uzhavan-bg flex flex-col">
      <header className="sticky top-0 z-30 border-b border-uzhavan-border bg-white">
        <div className="mx-auto flex max-w-4xl items-center justify-between gap-2 px-3 sm:px-4 py-2.5 sm:py-3">
          <div className="flex items-center gap-2 min-w-0">
            <BrandLogo size={28} />
            <span className="text-sm sm:text-base font-semibold text-uzhavan-primary truncate">
              {lang === 'ta' ? 'உழவன்360' : 'UZHAVAN360'}
            </span>
          </div>

          <div className="flex items-center gap-1.5 sm:gap-2 shrink-0">
            <button
              type="button"
              onClick={() => setLang(lang === 'ta' ? 'en' : 'ta')}
              className="inline-flex items-center gap-1 rounded-full border border-uzhavan-border bg-uzhavan-surface-low px-2.5 sm:px-3 py-1.5 text-xs font-semibold text-uzhavan-text transition-colors hover:bg-uzhavan-primary-container min-h-[38px]"
            >
              <Languages className="h-3.5 w-3.5 text-uzhavan-primary shrink-0" />
              <span>{lang === 'ta' ? 'English' : 'தமிழ்'}</span>
            </button>

            <button
              type="button"
              onClick={handleLogout}
              className="inline-flex items-center gap-1 rounded-full border border-uzhavan-border bg-white px-2.5 sm:px-3 py-1.5 text-xs font-medium text-uzhavan-muted-strong transition-colors hover:bg-uzhavan-surface-low min-h-[38px]"
              aria-label={t(lang, 'logout')}
              title={t(lang, 'logout')}
            >
              <LogOut className="h-3.5 w-3.5 shrink-0" />
              <span className="hidden sm:inline">{t(lang, 'logout')}</span>
            </button>
          </div>
        </div>

        {/* Tablet & Desktop horizontal icon navigation */}
        <nav aria-label="Farmer navigation" className="hidden md:flex mx-auto max-w-4xl gap-1 px-4 pb-2.5 overflow-x-auto">
          {navItems.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                className={({ isActive }) =>
                  `inline-flex items-center gap-2 rounded-lg px-3.5 py-2 text-sm font-semibold whitespace-nowrap transition-colors ${
                    isActive
                      ? 'bg-uzhavan-primary-container text-uzhavan-on-primary-container'
                      : 'text-uzhavan-muted-strong hover:bg-uzhavan-surface-low hover:text-uzhavan-text'
                  }`
                }
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span>{item.label}</span>
              </NavLink>
            );
          })}
        </nav>
      </header>

      <main className="flex-1 mx-auto w-full max-w-4xl px-3 sm:px-4 py-4 sm:py-5 pb-24 md:pb-8 min-w-0 space-y-3">
        <DemoModeBanner />
        <Outlet />
      </main>

      {/* Mobile 5-item icon bottom navigation */}
      <nav
        aria-label="Primary farmer navigation"
        className="md:hidden fixed bottom-0 left-0 right-0 z-30 grid grid-cols-5 border-t border-uzhavan-border bg-white px-1 py-1"
      >
        {navItems.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) =>
                `flex flex-col items-center justify-center py-1.5 px-0.5 text-[10px] sm:text-[11px] leading-tight font-medium min-h-[56px] min-w-0 rounded-lg transition-colors ${
                  isActive
                    ? 'text-uzhavan-primary font-semibold bg-uzhavan-primary-container/40'
                    : 'text-uzhavan-muted-strong hover:text-uzhavan-text'
                }`
              }
            >
              <Icon className="h-5 w-5 mb-1 shrink-0" />
              <span className="text-center break-words w-full">{item.label}</span>
            </NavLink>
          );
        })}
      </nav>
    </div>
  );
}
