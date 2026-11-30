import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Sprout, Mic, Building2, UserPlus, LogIn, Languages, ShieldCheck } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { api, BACKEND_UNAVAILABLE_MESSAGE, isBackendDisconnectedInDeploy } from '../../services/api';
import { DEMO_ACCOUNTS } from '../../services/demoAuth';
import BrandLogo from '../../components/common/BrandLogo';
import ProviderBanner from '../../components/common/ProviderBanner';
import DemoModeBanner from '../../components/common/DemoModeBanner';

export default function WelcomePage() {
  const {
    user,
    lang,
    setLang,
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
  } = useAuth();
  const navigate = useNavigate();

  const [demoAccounts, setDemoAccounts] = useState({ demo_auth_enabled: false, farmers: [], staff: [] });
  const [selectedFarmerId, setSelectedFarmerId] = useState('');
  const [mode, setMode] = useState('login');
  const [demoRegForm, setDemoRegForm] = useState({ full_name: '', email: '' });
  const [useLegacyLogin, setUseLegacyLogin] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [busy, setBusy] = useState(false);

  const [pendingClaimToken, setPendingClaimToken] = useState('');
  const [claimForm, setClaimForm] = useState({ username: '', password: '' });

  const [supabaseLoginForm, setSupabaseLoginForm] = useState({ email: '', password: '' });
  const [loginForm, setLoginForm] = useState({ username: '', password: '' });
  const [regForm, setRegForm] = useState({
    full_name: '',
    tamil_name: '',
    email: '',
    phone: '',
    village: '',
    taluk: '',
    district: '',
    preferred_language: 'ta',
    password: '',
    confirm_password: '',
  });

  const backendDisconnected = isBackendDisconnectedInDeploy();
  const supabaseReady = Boolean(
    supabaseConfig?.supabase_auth_enabled &&
      supabaseConfig?.supabase_configured &&
      supabaseConfig?.publishable_key_configured
  );

  const routeForRole = (role) =>
    role === 'farmer'
      ? '/farmer/home'
      : role === 'transporter'
      ? '/transporter/jobs'
      : role === 'buyer'
      ? '/buyer/portal'
      : '/fpo/overview';

  const needsFarmerProfile = Boolean(user && user.role === 'farmer' && !user.farmer_id && supabaseReady);

  useEffect(() => {
    if (user && !needsFarmerProfile) {
      navigate(routeForRole(user.role), { replace: true });
    }
  }, [user, needsFarmerProfile, navigate]);

  const handleCompleteFarmerProfile = async (e) => {
    e.preventDefault();
    setError('');
    setNotice('');
    setBusy(true);
    try {
      await completeFarmerProfile({
        full_name: regForm.full_name || user?.full_name || '',
        tamil_name: regForm.tamil_name || undefined,
        phone: regForm.phone,
        village: regForm.village,
        taluk: regForm.taluk || undefined,
        district: regForm.district,
        preferred_language: regForm.preferred_language,
      });
      navigate('/farmer/home');
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  useEffect(() => {
    api
      .getDemoAccounts()
      .then((data) => {
        setDemoAccounts(data || { demo_auth_enabled: false, farmers: [], staff: [] });
        if (data?.farmers?.length) setSelectedFarmerId(String(data.farmers[0].farmer_id));
      })
      .catch(() => {});
  }, []);

  const handleDemo = async (role) => {
    setError('');
    setNotice('');
    setBusy(true);
    try {
      const loggedUser = await demoLogin(role, role === 'farmer' && selectedFarmerId ? Number(selectedFarmerId) : null);
      navigate(routeForRole(loggedUser.role));
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const handleSupabaseLogin = async (e) => {
    e.preventDefault();
    setError('');
    setNotice('');
    setPendingClaimToken('');
    setBusy(true);
    try {
      const loggedUser = await supabaseLogin(supabaseLoginForm.email, supabaseLoginForm.password);
      navigate(routeForRole(loggedUser.role));
    } catch (err) {
      if (err?.status === 409 && err?.supabaseAccessToken) {
        setPendingClaimToken(err.supabaseAccessToken);
      }
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const handleClaimAccount = async (e) => {
    e.preventDefault();
    setError('');
    setNotice('');
    setBusy(true);
    try {
      const loggedUser = await supabaseClaim(pendingClaimToken, claimForm.username, claimForm.password);
      setPendingClaimToken('');
      navigate(routeForRole(loggedUser.role));
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const handleFrontendDemoLogin = (role) => {
    setError('');
    setNotice('');
    try {
      const loggedUser = frontendDemoLogin(role);
      navigate(routeForRole(loggedUser.role));
    } catch (err) {
      setError(err.message);
    }
  };

  const handleFrontendDemoRegister = (e) => {
    e.preventDefault();
    setError('');
    setNotice('');
    if (!demoRegForm.full_name.trim()) {
      setError(lang === 'ta' ? 'முழுப் பெயரை உள்ளிடவும்.' : 'Please enter your full name.');
      return;
    }
    const loggedUser = frontendDemoRegister({
      fullName: demoRegForm.full_name.trim(),
      email: demoRegForm.email.trim(),
    });
    navigate(routeForRole(loggedUser.role));
  };

  const handlePasswordLogin = async (e) => {
    e.preventDefault();
    setError('');
    setNotice('');
    if (backendDisconnected) {
      setError(
        lang === 'ta'
          ? 'பின்தள சேவையகம் (backend) இணைக்கப்படாததால் உள்நுழைவு தற்காலிகமாக கிடைக்காது.'
          : BACKEND_UNAVAILABLE_MESSAGE
      );
      return;
    }
    setBusy(true);
    try {
      const loggedUser = await passwordLogin(loginForm.username, loginForm.password);
      navigate(routeForRole(loggedUser.role));
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const handleRegisterFarmer = async (e) => {
    e.preventDefault();
    setError('');
    setNotice('');
    setBusy(true);
    try {
      if (supabaseReady) {
        const result = await supabaseSignUp({
          email: regForm.email,
          password: regForm.password,
          fullName: regForm.full_name,
          phone: regForm.phone,
          village: regForm.village,
          district: regForm.district,
          preferredLanguage: regForm.preferred_language,
        });
        if (result.requiresEmailConfirmation) {
          setNotice(
            lang === 'ta'
              ? `உறுதிப்படுத்தல் மின்னஞ்சல் ${result.email} முகவரிக்கு அனுப்பப்பட்டுள்ளது. உறுதிப்படுத்திய பிறகு உள்நுழையவும்.`
              : `Confirmation email sent to ${result.email}. Please confirm your email, then sign in.`
          );
          setSupabaseLoginForm({ email: result.email, password: '' });
          setMode('login');
          setUseLegacyLogin(false);
          return;
        }
        navigate('/farmer/home');
        return;
      }

      if (backendDisconnected) {
        setError(
          lang === 'ta'
            ? 'பின்தள சேவையகம் (backend) இணைக்கப்படாததால் புதிய பதிவு தற்காலிகமாக கிடைக்காது.'
            : BACKEND_UNAVAILABLE_MESSAGE
        );
        setBusy(false);
        return;
      }

      if (!regForm.confirm_password || regForm.password !== regForm.confirm_password) {
        setError(lang === 'ta' ? 'கடவுச்சொற்கள் பொருந்தவில்லை.' : 'Passwords do not match.');
        setBusy(false);
        return;
      }

      await registerWithEmail({
        fullName: regForm.full_name,
        email: regForm.email,
        password: regForm.password,
        preferredLanguage: regForm.preferred_language,
      });
      setNotice(
        lang === 'ta'
          ? 'கணக்கு உருவாக்கப்பட்டது! உங்கள் மின்னஞ்சல் மற்றும் கடவுச்சொல் கொண்டு உள்நுழையவும்.'
          : 'Account created! Please sign in with your email and password.'
      );
      setLoginForm({ username: regForm.email.trim(), password: '' });
      setRegForm((prev) => ({ ...prev, password: '', confirm_password: '' }));
      setMode('login');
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
          {needsFarmerProfile ? (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-uzhavan-border pb-3">
                <div>
                  <h2 className="text-base font-semibold text-uzhavan-text">
                    {lang === 'ta' ? 'விவசாயி சுயவிவரத்தை நிறைவு செய்யவும்' : 'Complete Your Farmer Profile'}
                  </h2>
                  <p className="text-xs text-uzhavan-muted-strong">
                    {lang === 'ta'
                      ? 'உங்கள் கணக்கு உறுதிப்படுத்தப்பட்டது. தொடர உங்கள் பண்ணை விவரங்களை உள்ளிடவும்.'
                      : 'Your account is confirmed. Please enter your mobile number, village, and district to continue.'}
                  </p>
                </div>
                <button type="button" onClick={logout} className="btn-secondary text-xs py-1.5">
                  {lang === 'ta' ? 'வெளியேறு' : 'Sign Out'}
                </button>
              </div>
              {error && (
                <div className="rounded-lg bg-uzhavan-danger-soft p-3 text-sm text-uzhavan-danger-text">
                  {error}
                </div>
              )}
              <form onSubmit={handleCompleteFarmerProfile} className="grid gap-3.5 sm:grid-cols-2">
                <div>
                  <label className="block text-xs font-medium text-uzhavan-muted-strong mb-1">Full Name *</label>
                  <input
                    required
                    className="input-field"
                    value={regForm.full_name || user?.full_name || ''}
                    onChange={(e) => setRegForm({ ...regForm, full_name: e.target.value })}
                    placeholder="e.g., Arumugam Pillai"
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
                  <label className="block text-xs font-medium text-uzhavan-muted-strong mb-1">District *</label>
                  <input
                    required
                    className="input-field"
                    value={regForm.district}
                    onChange={(e) => setRegForm({ ...regForm, district: e.target.value })}
                    placeholder="e.g., Thanjavur"
                  />
                </div>
                <div className="sm:col-span-2 pt-1">
                  <button type="submit" disabled={busy} className="btn-primary w-full sm:w-auto">
                    {busy ? 'Saving Profile...' : 'Complete Farmer Profile'}
                  </button>
                </div>
              </form>
            </div>
          ) : (
            <>
          <div className="flex flex-wrap gap-2 border-b border-uzhavan-border pb-3">
            <button
              type="button"
              onClick={() => {
                setMode('login');
                setError('');
              }}
              className={mode === 'login' ? 'btn-primary' : 'btn-secondary'}
            >
              <LogIn className="h-4 w-4" />
              <span>{lang === 'ta' ? 'கணக்கு உள்நுழைவு' : 'Account Login'}</span>
            </button>
            <button
              type="button"
              onClick={() => {
                setMode('register');
                setError('');
              }}
              className={mode === 'register' ? 'btn-primary' : 'btn-secondary'}
            >
              <UserPlus className="h-4 w-4" />
              <span>{lang === 'ta' ? 'புதிய விவசாயி பதிவு' : 'Farmer Sign Up'}</span>
            </button>
            {demoAccounts.demo_auth_enabled && (
              <button
                type="button"
                onClick={() => {
                  setMode('demo');
                  setError('');
                }}
                className={mode === 'demo' ? 'btn-primary' : 'btn-secondary'}
              >
                <Sprout className="h-4 w-4" />
                <span>{lang === 'ta' ? 'டெமோ அணுகல்' : 'Demo Access'}</span>
              </button>
            )}
            {backendDisconnected && !demoAccounts.demo_auth_enabled && (
              <button
                type="button"
                onClick={() => {
                  setMode('frontend_demo');
                  setError('');
                }}
                className={mode === 'frontend_demo' ? 'btn-primary' : 'btn-secondary'}
              >
                <Sprout className="h-4 w-4" />
                <span>{lang === 'ta' ? 'டெமோ முறை' : 'Demo Mode'}</span>
              </button>
            )}
          </div>

          {backendDisconnected && mode !== 'frontend_demo' && (
            <div className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-sm text-amber-900 flex flex-wrap items-center justify-between gap-2">
              <span>
                {lang === 'ta'
                  ? 'பின்தள சேவையகம் (backend) இணைக்கப்படாததால் உள்நுழைவு மற்றும் புதிய பதிவு தற்காலிகமாக கிடைக்காது.'
                  : 'Authentication is temporarily unavailable because the backend is not connected in this preview.'}
              </span>
              <button
                type="button"
                onClick={() => {
                  setMode('frontend_demo');
                  setError('');
                }}
                className="text-xs font-semibold text-uzhavan-primary underline shrink-0"
              >
                {lang === 'ta' ? 'டெமோ முறையைத் திற' : 'Open Demo Mode'}
              </button>
            </div>
          )}

          {notice && (
            <div className="rounded-lg bg-uzhavan-primary-container p-3 text-sm text-uzhavan-primary">
              {notice}
            </div>
          )}

          {error && (
            <div className="rounded-lg bg-uzhavan-danger-soft p-3 text-sm text-uzhavan-danger-text">
              {error}
            </div>
          )}

          {backendDisconnected && mode === 'frontend_demo' && (
            <div className="space-y-4">
              <DemoModeBanner forceShow />

              <div className="grid gap-4 md:grid-cols-2">
                <div className="card-tonal space-y-3">
                  <h2 className="text-sm font-semibold text-uzhavan-text">
                    {lang === 'ta' ? 'டெமோ உள்நுழைவு (Demo Login)' : 'Demo Login'}
                  </h2>
                  <p className="text-xs text-uzhavan-muted-strong">
                    {lang === 'ta'
                      ? 'முன் வரையறுக்கப்பட்ட டெமோ கணக்குகளில் ஒன்றைத் தேர்ந்தெடுக்கவும்:'
                      : 'Sign in with a predefined non-sensitive demo profile:'}
                  </p>
                  <div className="grid gap-2">
                    {DEMO_ACCOUNTS.map((acct) => (
                      <button
                        key={acct.id}
                        type="button"
                        onClick={() => handleFrontendDemoLogin(acct.role)}
                        className="btn-secondary justify-between text-left text-xs py-2.5 px-3"
                      >
                        <span className="font-semibold text-uzhavan-text">{acct.full_name}</span>
                        <span className="text-uzhavan-muted">{acct.username} ({acct.role})</span>
                      </button>
                    ))}
                  </div>
                </div>

                <div className="card-tonal space-y-3">
                  <h2 className="text-sm font-semibold text-uzhavan-text">
                    {lang === 'ta' ? 'டெமோ பதிவு (Demo Registration)' : 'Demo Registration'}
                  </h2>
                  <p className="text-xs text-uzhavan-muted-strong">
                    {lang === 'ta'
                      ? 'தற்காலிக டெமோ விவசாயி கணக்கை உருவாக்கி டாஷ்போர்டைத் திறக்கவும்.'
                      : 'Create a temporary frontend-only demo farmer session.'}
                  </p>
                  <form onSubmit={handleFrontendDemoRegister} className="space-y-2.5">
                    <div>
                      <label htmlFor="demo-reg-name" className="block text-xs font-medium text-uzhavan-muted-strong mb-1">
                        {lang === 'ta' ? 'முழுப் பெயர் *' : 'Demo Full Name *'}
                      </label>
                      <input
                        id="demo-reg-name"
                        required
                        className="input-field bg-white"
                        value={demoRegForm.full_name}
                        onChange={(e) => setDemoRegForm({ ...demoRegForm, full_name: e.target.value })}
                        placeholder="e.g., Demo Farmer"
                      />
                    </div>
                    <div>
                      <label htmlFor="demo-reg-email" className="block text-xs font-medium text-uzhavan-muted-strong mb-1">
                        {lang === 'ta' ? 'மின்னஞ்சல் (விருப்பம்)' : 'Demo Email (optional)'}
                      </label>
                      <input
                        id="demo-reg-email"
                        type="email"
                        className="input-field bg-white"
                        value={demoRegForm.email}
                        onChange={(e) => setDemoRegForm({ ...demoRegForm, email: e.target.value })}
                        placeholder="demo.farmer@uzhavan360.app"
                      />
                    </div>
                    <button type="submit" className="btn-primary w-full">
                      {lang === 'ta' ? 'டெமோ கணக்கைத் தொடங்கு' : 'Start Demo Session'}
                    </button>
                  </form>
                </div>
              </div>
            </div>
          )}

          {demoAccounts.demo_auth_enabled && mode === 'demo' && (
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
            !supabaseReady ? (
              <form onSubmit={handleRegisterFarmer} className="grid gap-3.5 max-w-md">
                <div>
                  <label htmlFor="reg-full-name" className="block text-xs font-medium text-uzhavan-muted-strong mb-1">
                    {lang === 'ta' ? 'முழுப் பெயர் *' : 'Full Name *'}
                  </label>
                  <input
                    id="reg-full-name"
                    required
                    minLength={2}
                    className="input-field"
                    value={regForm.full_name}
                    onChange={(e) => setRegForm({ ...regForm, full_name: e.target.value })}
                    placeholder="e.g., Arumugam Pillai"
                  />
                </div>
                <div>
                  <label htmlFor="reg-email" className="block text-xs font-medium text-uzhavan-muted-strong mb-1">
                    {lang === 'ta' ? 'மின்னஞ்சல் *' : 'Email *'}
                  </label>
                  <input
                    id="reg-email"
                    required
                    type="email"
                    className="input-field"
                    value={regForm.email}
                    onChange={(e) => setRegForm({ ...regForm, email: e.target.value })}
                    placeholder="farmer@example.com"
                  />
                </div>
                <div>
                  <label htmlFor="reg-password" className="block text-xs font-medium text-uzhavan-muted-strong mb-1">
                    {lang === 'ta' ? 'கடவுச்சொல் *' : 'Password *'}
                  </label>
                  <input
                    id="reg-password"
                    required
                    minLength={6}
                    type="password"
                    className="input-field"
                    value={regForm.password}
                    onChange={(e) => setRegForm({ ...regForm, password: e.target.value })}
                    placeholder="Minimum 6 characters"
                  />
                </div>
                <div>
                  <label htmlFor="reg-confirm-password" className="block text-xs font-medium text-uzhavan-muted-strong mb-1">
                    {lang === 'ta' ? 'கடவுச்சொல்லை உறுதிப்படுத்தவும் *' : 'Confirm Password *'}
                  </label>
                  <input
                    id="reg-confirm-password"
                    required
                    minLength={6}
                    type="password"
                    className="input-field"
                    value={regForm.confirm_password}
                    onChange={(e) => setRegForm({ ...regForm, confirm_password: e.target.value })}
                    placeholder="Re-enter your password"
                  />
                </div>
                <div className="flex flex-wrap items-center gap-3 pt-1">
                  <button type="submit" disabled={busy} className="btn-primary">
                    {busy ? 'Creating Account...' : lang === 'ta' ? 'பதிவு செய்' : 'Register'}
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setMode('login');
                      setError('');
                      setNotice('');
                    }}
                    className="text-xs font-medium text-uzhavan-primary hover:underline"
                  >
                    {lang === 'ta' ? 'ஏற்கனவே கணக்கு உள்ளதா? உள்நுழையவும்' : 'Already have an account? Login'}
                  </button>
                </div>
              </form>
            ) : (
            <form onSubmit={handleRegisterFarmer} className="grid gap-3.5 sm:grid-cols-2">
              {supabaseReady && (
                <>
                  <div>
                    <label className="block text-xs font-medium text-uzhavan-muted-strong mb-1">Email *</label>
                    <input
                      required
                      type="email"
                      className="input-field"
                      value={regForm.email}
                      onChange={(e) => setRegForm({ ...regForm, email: e.target.value })}
                      placeholder="farmer@example.com"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-uzhavan-muted-strong mb-1">Password *</label>
                    <input
                      required
                      minLength={6}
                      type="password"
                      className="input-field"
                      value={regForm.password}
                      onChange={(e) => setRegForm({ ...regForm, password: e.target.value })}
                      placeholder="Minimum 6 characters"
                    />
                  </div>
                </>
              )}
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
              {!supabaseReady && (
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
              )}
              <div className="sm:col-span-2 pt-1">
                <button type="submit" disabled={busy} className="btn-primary w-full sm:w-auto">
                  {busy
                    ? 'Creating Farmer Account...'
                    : supabaseReady
                    ? 'Sign Up as Farmer'
                    : 'Save Farmer Profile & Continue'}
                </button>
              </div>
            </form>
            )
          )}

          {mode === 'login' && (
            <div className="space-y-4 max-w-md">
              {supabaseReady && !useLegacyLogin ? (
                <form onSubmit={handleSupabaseLogin} className="grid gap-3.5">
                  <div>
                    <label className="block text-xs font-medium text-uzhavan-muted-strong mb-1">Email</label>
                    <input
                      required
                      type="email"
                      className="input-field"
                      value={supabaseLoginForm.email}
                      onChange={(e) => setSupabaseLoginForm({ ...supabaseLoginForm, email: e.target.value })}
                      placeholder="you@example.com"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-uzhavan-muted-strong mb-1">Password</label>
                    <input
                      required
                      type="password"
                      className="input-field"
                      value={supabaseLoginForm.password}
                      onChange={(e) => setSupabaseLoginForm({ ...supabaseLoginForm, password: e.target.value })}
                      placeholder="Enter your password"
                    />
                  </div>
                  <button type="submit" disabled={busy} className="btn-primary">
                    {busy ? 'Signing in...' : 'Sign In with Email'}
                  </button>
                </form>
              ) : (
                <form onSubmit={handlePasswordLogin} className="grid gap-3.5">
                  <div>
                    <label htmlFor="login-email" className="block text-xs font-medium text-uzhavan-muted-strong mb-1">
                      {lang === 'ta' ? 'மின்னஞ்சல் அல்லது பயனர்பெயர்' : 'Email or Username'}
                    </label>
                    <input
                      id="login-email"
                      required
                      type="text"
                      className="input-field"
                      value={loginForm.username}
                      onChange={(e) => setLoginForm({ ...loginForm, username: e.target.value })}
                      placeholder={supabaseReady ? 'Enter username or mobile number' : 'you@example.com or username'}
                    />
                  </div>
                  <div>
                    <label htmlFor="login-password" className="block text-xs font-medium text-uzhavan-muted-strong mb-1">
                      {lang === 'ta' ? 'கடவுச்சொல்' : 'Password'}
                    </label>
                    <input
                      id="login-password"
                      required
                      type="password"
                      className="input-field"
                      value={loginForm.password}
                      onChange={(e) => setLoginForm({ ...loginForm, password: e.target.value })}
                      placeholder="Enter your password"
                    />
                  </div>
                  <div className="flex flex-wrap items-center gap-3">
                    <button type="submit" disabled={busy} className="btn-primary">
                      {busy ? 'Signing in...' : lang === 'ta' ? 'உள்நுழை' : 'Sign In'}
                    </button>
                    {!supabaseReady && (
                      <button
                        type="button"
                        onClick={() => {
                          setMode('register');
                          setError('');
                          setNotice('');
                        }}
                        className="text-xs font-medium text-uzhavan-primary hover:underline"
                      >
                        {lang === 'ta' ? 'புதிய கணக்கு உருவாக்கவும்' : 'Create an account (Register)'}
                      </button>
                    )}
                  </div>
                  {backendDisconnected && (
                    <div className="border-t border-uzhavan-border pt-3 space-y-2">
                      <div className="text-xs font-medium text-uzhavan-muted-strong">
                        {lang === 'ta'
                          ? 'டெமோ முறை — பின்தளம் இல்லாமல் உடனே பார்க்க:'
                          : 'Demo Mode — Explore without a backend:'}
                      </div>
                      <div className="flex flex-wrap items-center gap-2">
                        <button
                          type="button"
                          onClick={() => handleFrontendDemoLogin('farmer')}
                          className="btn-secondary text-xs"
                        >
                          <Sprout className="h-4 w-4 text-uzhavan-primary" />
                          <span>
                            {lang === 'ta'
                              ? 'டெமோ கணக்கில் உள்நுழையவும் (Login with Demo Account)'
                              : 'Login with Demo Account'}
                          </span>
                        </button>
                        <button
                          type="button"
                          onClick={() => {
                            setMode('frontend_demo');
                            setError('');
                          }}
                          className="text-xs font-medium text-uzhavan-primary hover:underline"
                        >
                          {lang === 'ta' ? 'பிற டெமோ பாத்திரங்கள் / பதிவு' : 'More Demo Roles / Register'}
                        </button>
                      </div>
                    </div>
                  )}
                </form>
              )}

              {supabaseReady && (
                <button
                  type="button"
                  onClick={() => {
                    setUseLegacyLogin(!useLegacyLogin);
                    setError('');
                    setPendingClaimToken('');
                  }}
                  className="text-xs font-medium text-uzhavan-primary hover:underline"
                >
                  {useLegacyLogin ? 'Use Email Sign In (Supabase Auth)' : 'Sign in with local username instead'}
                </button>
              )}

              {pendingClaimToken && (
                <form onSubmit={handleClaimAccount} className="card-tonal space-y-3 border border-uzhavan-border">
                  <div className="flex items-center gap-2 text-xs font-semibold text-uzhavan-text">
                    <ShieldCheck className="h-4 w-4 text-uzhavan-primary" />
                    <span>Link Existing UZHAVAN360 Account</span>
                  </div>
                  <p className="text-xs text-uzhavan-muted-strong">
                    Verify your existing username/phone and password to securely link this account.
                  </p>
                  <input
                    required
                    className="input-field bg-white"
                    value={claimForm.username}
                    onChange={(e) => setClaimForm({ ...claimForm, username: e.target.value })}
                    placeholder="Existing username or phone"
                  />
                  <input
                    required
                    type="password"
                    className="input-field bg-white"
                    value={claimForm.password}
                    onChange={(e) => setClaimForm({ ...claimForm, password: e.target.value })}
                    placeholder="Existing account password"
                  />
                  <button type="submit" disabled={busy} className="btn-primary w-full">
                    {busy ? 'Linking Account...' : 'Verify & Link Account'}
                  </button>
                </form>
              )}
            </div>
          )}
            </>
          )}
        </div>

        <ProviderBanner health={systemHealth} />
      </div>
    </div>
  );
}
