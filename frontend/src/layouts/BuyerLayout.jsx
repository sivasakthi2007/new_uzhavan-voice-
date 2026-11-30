import React from 'react';
import { Outlet, useNavigate } from 'react-router-dom';
import { Store, LogOut, Languages } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import BrandLogo from '../components/common/BrandLogo';
import DemoModeBanner from '../components/common/DemoModeBanner';

export default function BuyerLayout() {
  const { user, lang, setLang, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = async () => {
    await logout();
    navigate('/');
  };

  return (
    <div className="min-h-screen bg-uzhavan-bg flex flex-col">
      <header className="sticky top-0 z-30 border-b border-uzhavan-border bg-white">
        <div className="mx-auto flex max-w-5xl items-center justify-between gap-3 px-4 py-3">
          <div className="flex items-center gap-2.5 min-w-0">
            <BrandLogo size={30} />
            <div className="min-w-0">
              <div className="text-sm font-semibold text-uzhavan-primary flex items-center gap-1.5 truncate">
                <Store className="h-4 w-4 shrink-0" />
                <span>{lang === 'ta' ? 'உழவன்360 வாங்குபவர் தளம்' : 'UZHAVAN360 Buyer Portal'}</span>
              </div>
              <div className="text-xs text-uzhavan-muted truncate">{user?.full_name}</div>
            </div>
          </div>

          <div className="flex items-center gap-1.5 sm:gap-2 shrink-0">
            <button
              type="button"
              onClick={() => setLang(lang === 'ta' ? 'en' : 'ta')}
              className="inline-flex items-center gap-1 rounded-full border border-uzhavan-border bg-uzhavan-surface-low px-2.5 sm:px-3 py-1.5 text-xs font-semibold text-uzhavan-text min-h-[38px]"
            >
              <Languages className="h-3.5 w-3.5 text-uzhavan-primary shrink-0" />
              <span>{lang === 'ta' ? 'English' : 'தமிழ்'}</span>
            </button>
            <button
              type="button"
              onClick={handleLogout}
              aria-label={lang === 'ta' ? 'வெளியேறு' : 'Logout'}
              title={lang === 'ta' ? 'வெளியேறு' : 'Logout'}
              className="inline-flex items-center gap-1 rounded-full border border-uzhavan-border bg-white px-2.5 sm:px-3 py-1.5 text-xs font-medium text-uzhavan-muted-strong min-h-[38px]"
            >
              <LogOut className="h-3.5 w-3.5 shrink-0" />
              <span className="hidden sm:inline">{lang === 'ta' ? 'வெளியேறு' : 'Logout'}</span>
            </button>
          </div>
        </div>
      </header>

      <main className="flex-1 mx-auto w-full max-w-5xl px-4 py-6 min-w-0 space-y-4">
        <DemoModeBanner />
        <Outlet />
      </main>
    </div>
  );
}
