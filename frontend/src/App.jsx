import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import { GlobalVoiceProvider } from './context/GlobalVoiceContext';
import GlobalJarvisWidget from './components/jarvis/GlobalJarvisWidget';
import FarmerLayout from './layouts/FarmerLayout';
import FpoLayout from './layouts/FpoLayout';

import WelcomePage from './pages/farmer/WelcomePage';
import FarmerHomePage from './pages/farmer/FarmerHomePage';
import MyFarmPage from './pages/farmer/MyFarmPage';
import VivasayiKuralPage from './pages/farmer/VivasayiKuralPage';
import FarmerMarketPage from './pages/farmer/FarmerMarketPage';
import FarmerMorePage from './pages/farmer/FarmerMorePage';
import FarmerOrdersPaymentsPage from './pages/farmer/FarmerOrdersPaymentsPage';
import MySupportPage from './pages/farmer/MySupportPage';
import FarmMemoryPage from './pages/farmer/FarmMemoryPage';
import FarmerProfilePage from './pages/farmer/FarmerProfilePage';
import ButtonPhoneSimulatorPage from './pages/farmer/ButtonPhoneSimulatorPage';

import FpoOverviewPage from './pages/fpo/FpoOverviewPage';
import FpoFarmersPage from './pages/fpo/FpoFarmersPage';
import FpoCasesPage from './pages/fpo/FpoCasesPage';
import FpoMultiChannelDeskPage from './pages/fpo/FpoMultiChannelDeskPage';
import FpoExpertsPage from './pages/fpo/FpoExpertsPage';
import FpoAggregationPage from './pages/fpo/FpoAggregationPage';
import FpoBuyersPage from './pages/fpo/FpoBuyersPage';
import FpoOrdersPage from './pages/fpo/FpoOrdersPage';
import FpoPaymentsPage from './pages/fpo/FpoPaymentsPage';
import FpoSettingsPage from './pages/fpo/FpoSettingsPage';
import TransporterLayout from './layouts/TransporterLayout';
import TransporterPortalPage from './pages/transporter/TransporterPortalPage';
import BuyerLayout from './layouts/BuyerLayout';
import BuyerPortalPage from './pages/buyer/BuyerPortalPage';

function RequireRole({ allowedRoles, children }) {
  const { user, authMode, loading } = useAuth();
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-uzhavan-bg text-sm text-uzhavan-muted">
        Loading UZHAVAN360...
      </div>
    );
  }
  if (!user) return <Navigate to="/" replace />;
  if (user.role === 'farmer' && !user.farmer_id && authMode === 'supabase_auth') {
    return <Navigate to="/" replace />;
  }
  if (!allowedRoles.includes(user.role)) {
    const fallback =
      user.role === 'farmer'
        ? '/farmer/home'
        : user.role === 'transporter'
        ? '/transporter/jobs'
        : user.role === 'buyer'
        ? '/buyer/portal'
        : '/fpo/overview';
    return <Navigate to={fallback} replace />;
  }
  return children;
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <GlobalVoiceProvider>
          <Routes>
          <Route path="/" element={<WelcomePage />} />

          {/* Farmer Experience */}
          <Route
            path="/farmer"
            element={
              <RequireRole allowedRoles={['farmer']}>
                <FarmerLayout />
              </RequireRole>
            }
          >
            <Route index element={<Navigate to="home" replace />} />
            <Route path="home" element={<FarmerHomePage />} />
            <Route path="farm" element={<MyFarmPage />} />
            <Route path="voice" element={<VivasayiKuralPage />} />
            <Route path="market" element={<FarmerMarketPage />} />
            <Route path="more" element={<FarmerMorePage />} />
            <Route path="orders" element={<FarmerOrdersPaymentsPage />} />
            <Route path="payments" element={<FarmerOrdersPaymentsPage />} />
            <Route path="support" element={<MySupportPage />} />
            <Route path="ivr-simulator" element={<ButtonPhoneSimulatorPage />} />
            <Route path="memory" element={<FarmMemoryPage />} />
            <Route path="profile" element={<FarmerProfilePage />} />
          </Route>

          {/* FPO Experience */}
          <Route
            path="/fpo"
            element={
              <RequireRole allowedRoles={['fpo_staff', 'expert', 'admin']}>
                <FpoLayout />
              </RequireRole>
            }
          >
            <Route index element={<Navigate to="overview" replace />} />
            <Route path="overview" element={<FpoOverviewPage />} />
            <Route path="farmers" element={<FpoFarmersPage />} />
            <Route path="cases" element={<FpoCasesPage />} />
            <Route path="communications" element={<FpoMultiChannelDeskPage />} />
            <Route path="experts" element={<FpoExpertsPage />} />
            <Route path="aggregation" element={<FpoAggregationPage />} />
            <Route path="buyers" element={<FpoBuyersPage />} />
            <Route path="orders" element={<FpoOrdersPage />} />
            <Route path="payments" element={<FpoPaymentsPage />} />
            <Route path="settings" element={<FpoSettingsPage />} />
          </Route>

          {/* Transporter Experience */}
          <Route
            path="/transporter"
            element={
              <RequireRole allowedRoles={['transporter']}>
                <TransporterLayout />
              </RequireRole>
            }
          >
            <Route index element={<Navigate to="jobs" replace />} />
            <Route path="jobs" element={<TransporterPortalPage />} />
          </Route>

          {/* Buyer Experience */}
          <Route
            path="/buyer"
            element={
              <RequireRole allowedRoles={['buyer']}>
                <BuyerLayout />
              </RequireRole>
            }
          >
            <Route index element={<Navigate to="portal" replace />} />
            <Route path="portal" element={<BuyerPortalPage />} />
          </Route>

          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
          <GlobalJarvisWidget />
        </GlobalVoiceProvider>
      </BrowserRouter>
    </AuthProvider>
  );
}
