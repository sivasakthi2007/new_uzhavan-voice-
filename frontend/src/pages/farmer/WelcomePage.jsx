import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Sprout, Mic, Building2, UserPlus, LogIn, Languages } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { api } from '../../services/api';
import BrandLogo from '../../components/common/BrandLogo';
import ProviderBanner from '../../components/common/ProviderBanner';

export default function WelcomePage() {
  const { user, lang, setLang, systemHealth, demoLogin, passwordLogin, registerFarmer } = useAuth();
  const navigate = useNavigate();

  const [demoAccounts, setDemoAccounts] = useState({ demo_auth_enabled: true, farmers: [], staff: [] });
  const [selectedFarmerId, setSelectedFarmerId] = useState('');
  const [mode, setMode] = useState('demo');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const [loginForm, setLoginForm] = useState({ username: '', password: '' });
  const [regForm, setRegForm] = useState({
    full_name: '',
    tamil_name: '',
    phone: '',
    village: '',
    taluk: '',
    district: '',
    preferred_language: 'ta',
    password: '',
  });

  useEffect(() => {
    if (user) {
      const dest =
        user.role === 'farmer'
          ? '/farmer/home'
          : user.role === 'transporter'
          ? '/transporter/jobs'
          : user.role === 'buyer'
          ? '/buyer/portal'
          : '/fpo/overview';
      navigate(dest, { replace: true });
    }
  }, [user, navigate]);

  useEffect(() => {
    api
      .getDemoAccounts()
      .then((data) => {
        setDemoAccounts(data);
        if (data.farmers?.length) setSelectedFarmerId(String(data.farmers[0].farmer_id));
      })
      .catch(() => {});
  }, []);

  const handleDemo = async (role) => {
    setError('');
    setBusy(true);
    try {
      const loggedUser = await demoLogin(role, role === 'farmer' && selectedFarmerId ? Number(selectedFarmerId) : null);
      const dest =
        loggedUser.role === 'farmer'
          ? '/farmer/home'
          : loggedUser.role === 'transporter'
          ? '/transporter/jobs'
          : loggedUser.role === 'buyer'
          ? '/buyer/portal'
          : '/fpo/overview';
      navigate(dest);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const handlePasswordLogin = async (e) => {
    e.preventDefault();
    setError('');
    setBusy(true);
    try {
      const loggedUser = await passwordLogin(loginForm.username, loginForm.password);
      const dest =
        loggedUser.role === 'farmer'
          ? '/farmer/home'
          : loggedUser.role === 'transporter'
          ? '/transporter/jobs'
          : loggedUser.role === 'buyer'
          ? '/buyer/portal'
          : '/fpo/overview';
      navigate(dest);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const handleRegisterFarmer = async (e) => {
    e.preventDefault();
    setError('');
    setBusy(true);
    try {
      await registerFarmer({
        ...regForm,
        password: regForm.password || undefined,
      });
      navigate('/farmer/home');
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="min-h-screen bg-uzhavan-bg px-4 py-8 sm:py-10">
      <div className="mx-auto max-w-4xl space-y-6">
        <header className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <BrandLogo size={38} />
            <div>
              <h1 className="text-xl font-bold text-uzhavan-primary">
                {lang === 'ta' ? 'உழவன்360 (UZHAVAN360)' : 'UZHAVAN360'}
              </h1>
              <p className="text-xs sm:text-sm text-uzhavan-muted-strong">
                {lang === 'ta'
                  ? 'விவசாயிகளுக்கு எளிமையானது. FPO-களுக்குத் தொழில்முறையானது. வேளாண்மைக்காக இணைந்தது.'
                  : 'Simple for Farmers. Professional for FPOs. Connected for Agriculture.'}
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={() => setLang(lang === 'ta' ? 'en' : 'ta')}
            className="inline-flex items-center gap-1.5 rounded-full border border-uzhavan-border bg-white px-3.5 py-2 text-xs font-semibold text-uzhavan-text hover:bg-uzhavan-surface-low min-h-[40px]"
          >
            <Languages className="h-4 w-4 text-uzhavan-primary" />
            <span>{lang === 'ta' ? 'English' : 'தமிழ்'}</span>
          </button>
        </header>

        <div className="grid gap-4 md:grid-cols-2">
          <div className="card space-y-1.5">
            <div className="flex items-center gap-2 text-uzhavan-primary text-sm font-semibold">
              <Mic className="h-4 w-4 shrink-0" />
              <span>{lang === 'ta' ? 'விவசாயி குரல் (Vivasayi Kural)' : 'Farmer Voice Experience'}</span>
            </div>
            <p className="text-sm text-uzhavan-muted-strong">
              {lang === 'ta'
                ? 'தமிழ் மற்றும் Tanglish-ல் பேசிப் பயிர் பிரச்சனைகளுக்குத் தெளிவான ஆலோசனையும் பண்ணை நினைவகமும் பெறுங்கள்.'
                : 'Speak naturally in Tamil or Tanglish with Farm Memory context and verified TNAU/ICAR guidance.'}
            </p>
          </div>
          <div className="card space-y-1.5">
            <div className="flex items-center gap-2 text-uzhavan-primary text-sm font-semibold">
              <Building2 className="h-4 w-4 shrink-0" />
              <span>{lang === 'ta' ? 'FPO செயல்பாட்டு மையம்' : 'FPO Operations Platform'}</span>
            </div>
            <p className="text-sm text-uzhavan-muted-strong">
              {lang === 'ta'
                ? 'விவசாயி வழக்குகள், வேளாண் நிபுணர்கள், பயிர் திரட்டல், வாங்குபவர் இணைப்பு மற்றும் ஆர்டர் கண்காணிப்பு.'
                : 'Structured case triage, expert coordination, crop aggregation, buyer connect, and logistics tracking.'}
            </p>
          </div>
        </div>

        <div className="card space-y-5">
          <div className="flex flex-wrap gap-2 border-b border-uzhavan-border pb-3">
            <button
              type="button"
              onClick={() => setMode('demo')}
              className={mode === 'demo' ? 'btn-primary' : 'btn-secondary'}
            >
              <Sprout className="h-4 w-4" />
              <span>{lang === 'ta' ? 'டெமோ அணுகல்' : 'Demo Access'}</span>
            </button>
            <button
              type="button"
              onClick={() => setMode('register')}
              className={mode === 'register' ? 'btn-primary' : 'btn-secondary'}
            >
              <UserPlus className="h-4 w-4" />
              <span>{lang === 'ta' ? 'புதிய விவசாயி பதிவு' : 'Create Farmer Profile'}</span>
            </button>
            <button
              type="button"
              onClick={() => setMode('login')}
              className={mode === 'login' ? 'btn-primary' : 'btn-secondary'}
            >
              <LogIn className="h-4 w-4" />
              <span>{lang === 'ta' ? 'கணக்கு உள்நுழைவு' : 'Account Login'}</span>
            </button>
          </div>

          {error && (
            <div className="rounded-lg bg-uzhavan-danger-soft p-3 text-sm text-uzhavan-danger-text">
              {error}
            </div>
          )}

          {mode === 'demo' && (
            <div className="space-y-4">
              <p className="text-xs text-uzhavan-muted">
                Local evaluation role selector (separated from production password authentication).
              </p>

              <div className="grid gap-4 md:grid-cols-2">
                <div className="card-tonal space-y-3">
                  <h2 className="text-sm font-semibold text-uzhavan-text">
                    {lang === 'ta' ? 'விவசாயி முகப்பு (Farmer View)' : 'Farmer Mobile Experience'}
                  </h2>
                  {demoAccounts.farmers?.length > 0 && (
                    <div>
                      <label className="block text-xs font-medium text-uzhavan-muted-strong mb-1">
                        Demo Farmer Profile
                      </label>
                      <select
                        value={selectedFarmerId}
                        onChange={(e) => setSelectedFarmerId(e.target.value)}
                        className="input-field bg-white"
                      >
                        {demoAccounts.farmers.map((f) => (
                          <option key={f.farmer_id} value={f.farmer_id}>
                            {f.tamil_name ? `${f.tamil_name} (${f.full_name})` : f.full_name} — {f.village}
                          </option>
                        ))}
                      </select>
                    </div>
                  )}
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() => handleDemo('farmer')}
                    className="btn-primary w-full"
                  >
                    {lang === 'ta' ? 'விவசாயியாகத் தொடரவும்' : 'Continue as Farmer'}
                  </button>
                </div>

                <div className="card-tonal space-y-3">
                  <h2 className="text-sm font-semibold text-uzhavan-text">
                    {lang === 'ta' ? 'FPO நிர்வாகம் & நிபுணர்' : 'FPO Desktop Experience'}
                  </h2>
                  <p className="text-xs text-uzhavan-muted-strong">
                    Manage farmer cases, assign agronomists, pool harvests, and coordinate buyers.
                  </p>
                  <div className="flex flex-col sm:flex-row gap-2 pt-1">
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => handleDemo('fpo_staff')}
                      className="btn-primary flex-1"
                    >
                      {lang === 'ta' ? 'FPO ஒருங்கிணைப்பாளர்' : 'FPO Coordinator'}
                    </button>
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => handleDemo('expert')}
                      className="btn-secondary flex-1"
                    >
                      {lang === 'ta' ? 'வேளாண் நிபுணர்' : 'Agri Expert'}
                    </button>
                  </div>
                </div>
              </div>

              <div className="grid gap-3 sm:grid-cols-2">
                <div className="card-tonal flex flex-wrap sm:flex-nowrap items-center justify-between gap-3">
                  <div className="min-w-0">
                    <div className="text-sm font-semibold text-uzhavan-text">
                      {lang === 'ta' ? 'போக்குவரத்து நிறுவனம்' : 'Transporter Portal'}
                    </div>
                    <div className="text-xs text-uzhavan-muted-strong">
                      Vehicles, pickup schedules & delivery confirmation
                    </div>
                  </div>
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() => handleDemo('transporter')}
                    className="btn-secondary shrink-0 text-xs py-2 min-h-[38px]"
                  >
                    {lang === 'ta' ? 'போக்குவரத்து' : 'Transporter'}
                  </button>
                </div>

                <div className="card-tonal flex flex-wrap sm:flex-nowrap items-center justify-between gap-3">
                  <div className="min-w-0">
                    <div className="text-sm font-semibold text-uzhavan-text">
                      {lang === 'ta' ? 'வாங்குபவர் தளம்' : 'Buyer Portal'}
                    </div>
                    <div className="text-xs text-uzhavan-muted-strong">
                      Crop demand, pre-order offers & payment history
                    </div>
                  </div>
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() => handleDemo('buyer')}
                    className="btn-secondary shrink-0 text-xs py-2 min-h-[38px]"
                  >
                    {lang === 'ta' ? 'வாங்குபவர்' : 'Buyer'}
                  </button>
                </div>
              </div>
            </div>
          )}

          {mode === 'register' && (
            <form onSubmit={handleRegisterFarmer} className="grid gap-3.5 sm:grid-cols-2">
              <div>
                <label className="block text-xs font-medium text-uzhavan-muted-strong mb-1">Full Name *</label>
                <input
                  required
                  className="input-field"
                  value={regForm.full_name}
                  onChange={(e) => setRegForm({ ...regForm, full_name: e.target.value })}
                  placeholder="e.g., Arumugam Pillai"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-uzhavan-muted-strong mb-1">தமிழ் பெயர்</label>
                <input
                  className="input-field"
                  value={regForm.tamil_name}
                  onChange={(e) => setRegForm({ ...regForm, tamil_name: e.target.value })}
                  placeholder="எ.கா: ஆறுமுகம் பிள்ளை"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-uzhavan-muted-strong mb-1">Mobile Number *</label>
                <input
                  required
                  className="input-field"
                  value={regForm.phone}
                  onChange={(e) => setRegForm({ ...regForm, phone: e.target.value })}
                  placeholder="e.g., 9842012345"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-uzhavan-muted-strong mb-1">Village *</label>
                <input
                  required
                  className="input-field"
                  value={regForm.village}
                  onChange={(e) => setRegForm({ ...regForm, village: e.target.value })}
                  placeholder="e.g., Pattukkottai"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-uzhavan-muted-strong mb-1">Taluk</label>
                <input
                  className="input-field"
                  value={regForm.taluk}
                  onChange={(e) => setRegForm({ ...regForm, taluk: e.target.value })}
                  placeholder="e.g., Pattukkottai"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-uzhavan-muted-strong mb-1">District *</label>
                <input
                  required
                  className="input-field"
                  value={regForm.district}
                  onChange={(e) => setRegForm({ ...regForm, district: e.target.value })}
                  placeholder="e.g., Thanjavur"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-uzhavan-muted-strong mb-1">Preferred Language</label>
                <select
                  className="input-field"
                  value={regForm.preferred_language}
                  onChange={(e) => setRegForm({ ...regForm, preferred_language: e.target.value })}
                >
                  <option value="ta">தமிழ் (Tamil)</option>
                  <option value="en">English</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-medium text-uzhavan-muted-strong mb-1">Optional Password</label>
                <input
                  type="password"
                  className="input-field"
                  value={regForm.password}
                  onChange={(e) => setRegForm({ ...regForm, password: e.target.value })}
                  placeholder="Optional for future login"
                />
              </div>
              <div className="sm:col-span-2 pt-1">
                <button type="submit" disabled={busy} className="btn-primary w-full sm:w-auto">
                  {busy ? 'Creating Profile...' : 'Save Farmer Profile & Continue'}
                </button>
              </div>
            </form>
          )}

          {mode === 'login' && (
            <form onSubmit={handlePasswordLogin} className="grid gap-3.5 max-w-md">
              <div>
                <label className="block text-xs font-medium text-uzhavan-muted-strong mb-1">Username or Phone</label>
                <input
                  required
                  className="input-field"
                  value={loginForm.username}
                  onChange={(e) => setLoginForm({ ...loginForm, username: e.target.value })}
                  placeholder="e.g., farmer_murugan or fpo_coordinator"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-uzhavan-muted-strong mb-1">Password</label>
                <input
                  required
                  type="password"
                  className="input-field"
                  value={loginForm.password}
                  onChange={(e) => setLoginForm({ ...loginForm, password: e.target.value })}
                  placeholder="Demo password: demo1234"
                />
              </div>
              <button type="submit" disabled={busy} className="btn-primary">
                {busy ? 'Signing in...' : 'Sign In'}
              </button>
            </form>
          )}
        </div>

        <ProviderBanner health={systemHealth} />
      </div>
    </div>
  );
}
