import React from 'react';
import { useAuth } from '../../context/AuthContext';

export const DEMO_MODE_NOTICE =
  'Demo Mode – Authentication is simulated. No real account is created.';

export default function DemoModeBanner({ forceShow = false }) {
  const { authMode } = useAuth();
  if (!forceShow && authMode !== 'frontend_demo') return null;

  return (
    <div
      role="status"
      className="rounded-lg border border-sky-200 bg-sky-50 px-3 py-2 text-xs sm:text-sm font-medium text-sky-900"
    >
      {DEMO_MODE_NOTICE}
    </div>
  );
}
