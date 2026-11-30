import React, { useState } from 'react';
import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import {
  LayoutDashboard,
  Users,
  FolderKanban,
  Headphones,
  Boxes,
  Store,
  Truck,
  IndianRupee,
  Settings,
  LogOut,
  Languages,
  Menu,
  X,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { t } from '../utils/i18n';
import BrandLogo from '../components/common/BrandLogo';
import DemoModeBanner from '../components/common/DemoModeBanner';

export default function FpoLayout() {
  const { user, lang, setLang, logout } = useAuth();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);

  // Clean 7-category FPO desktop navigation
  const coreGroup = [
    { to: '/fpo/overview', label: t(lang, 'navFpo.overview'), icon: LayoutDashboard },
    { to: '/fpo/farmers', label: t(lang, 'navFpo.farmers'), icon: Users },
    { to: '/fpo/cases', label: t(lang, 'navFpo.cases'), icon: FolderKanban },
    { to: '/fpo/communications', label: t(lang, 'navFpo.communications'), icon: Headphones },
  ];

  const commerceGroup = [
    { to: '/fpo/aggregation', label: t(lang, 'navFpo.aggregation'), icon: Boxes },
    { to: '/fpo/buyers', label: t(lang, 'navFpo.buyers'), icon: Store },
    { to: '/fpo/orders', label: t(lang, 'navFpo.orders'), icon: Truck },
    { to: '/fpo/payments', label: t(lang, 'navFpo.payments'), icon: IndianRupee },
  ];

  const handleLogout = async () => {
    await logout();
    navigate('/');
  };

  const renderGroup = (items) =>
    items.map((item) => {
      const Icon = item.icon;
      return (
        <NavLink
          key={item.to}
          to={item.to}
          onClick={() => setSidebarOpen(false)}
          className={({ isActive }) =>
            `flex items-center gap-3 rounded-lg px-3 py-2.5 text-xs font-semibold transition-colors ${
              isActive
                ? 'bg-uzhavan-primary-container text-uzhavan-on-primary-container'
                : 'text-uzhavan-muted-strong hover:bg-uzhavan-surface-low hover:text-uzhavan-text'
            }`
          }
        >
          <Icon className="h-4 w-4 shrink-0" />
          <span className="leading-snug break-words">{item.label}</span>
        </NavLink>
      );
    });

  const navContent = (
    <div className="flex h-full flex-col justify-between">
      <div>
        <div className="px-5 py-4 border-b border-uzhavan-border flex items-center gap-3">
          <BrandLogo size={30} />
          <div className="min-w-0">
            <div className="text-sm font-semibold text-uzhavan-primary leading-tight truncate">UZHAVAN360</div>
            <div className="text-xs text-uzhavan-muted truncate">FPO Operations</div>
          </div>
        </div>

        <nav aria-label="FPO Dashboard Navigation" className="p-3 flex flex-col gap-3">
          <div className="flex flex-col gap-0.5">{renderGroup(coreGroup)}</div>
          <div className="flex flex-col gap-0.5 pt-3 border-t border-uzhavan-border">
            {renderGroup(commerceGroup)}
          </div>
        </nav>
      </div>

      <div className="p-4 border-t border-uzhavan-border space-y-2.5">
        <NavLink
          to="/fpo/settings"
          onClick={() => setSidebarOpen(false)}
          className={({ isActive }) =>
            `flex items-center gap-2.5 rounded-lg px-2.5 py-2 text-xs font-semibold transition-colors ${
              isActive
                ? 'bg-uzhavan-primary-container text-uzhavan-on-primary-container'
                : 'text-uzhavan-muted-strong hover:bg-uzhavan-surface-low'
            }`
          }
        >
          <Settings className="h-4 w-4 shrink-0" />
          <span>{t(lang, 'navFpo.settings')}</span>
        </NavLink>

        <div className="flex items-center gap-2.5 min-w-0 pt-1">
          <div className="h-8 w-8 rounded-full bg-uzhavan-primary-container text-uzhavan-on-primary-container flex items-center justify-center text-xs font-semibold shrink-0">
            {(user?.full_name || 'F').slice(0, 2).toUpperCase()}
          </div>
          <div className="min-w-0">
            <div className="text-xs font-semibold text-uzhavan-text break-words leading-snug">{user?.full_name}</div>
            <div className="text-[11px] text-uzhavan-muted capitalize break-words">
              {user?.role?.replace('_', ' ')}
            </div>
          </div>
        </div>

        <button
          type="button"
          onClick={handleLogout}
          className="w-full btn-secondary justify-start text-xs py-2 min-h-[38px]"
        >
          <LogOut className="h-3.5 w-3.5 shrink-0" />
          <span>{t(lang, 'logout')}</span>
        </button>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-uzhavan-bg flex">
      <aside className="hidden lg:block w-64 shrink-0 border-r border-uzhavan-border bg-white sticky top-0 h-screen overflow-y-auto">
        {navContent}
      </aside>

      {sidebarOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="w-64 max-w-[80vw] bg-white h-full border-r border-uzhavan-border overflow-y-auto">
            {navContent}
          </div>
          <div className="flex-1 bg-black/25" onClick={() => setSidebarOpen(false)} />
        </div>
      )}

      <div className="flex-1 min-w-0 flex flex-col">
        <header className="sticky top-0 z-20 border-b border-uzhavan-border bg-white px-4 sm:px-6 lg:px-8 py-3.5 flex items-center justify-between gap-3">
          <div className="flex items-center gap-2.5 min-w-0">
            <button
              type="button"
              onClick={() => setSidebarOpen(!sidebarOpen)}
              className="lg:hidden rounded-lg border border-uzhavan-border bg-white p-2 min-h-[40px] min-w-[40px] flex items-center justify-center shrink-0"
              aria-label="Toggle navigation"
            >
              {sidebarOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
            <div className="min-w-0">
              <div className="text-xs text-uzhavan-muted truncate">
                Simple for Farmers. Professional for FPOs. Connected for Agriculture.
              </div>
            </div>
          </div>

          <button
            type="button"
            onClick={() => setLang(lang === 'ta' ? 'en' : 'ta')}
            className="inline-flex items-center gap-1.5 rounded-full border border-uzhavan-border bg-uzhavan-surface-low px-3 py-1.5 text-xs font-semibold text-uzhavan-text transition-colors hover:bg-uzhavan-primary-container min-h-[38px] shrink-0"
          >
            <Languages className="h-3.5 w-3.5 text-uzhavan-primary shrink-0" />
            <span>{lang === 'ta' ? 'English' : 'தமிழ்'}</span>
          </button>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto min-w-0 space-y-4">
          <DemoModeBanner />
          <Outlet />
        </main>
      </div>
    </div>
  );
}
