import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  Mic,
  MapPin,
  Sprout,
  Store,
  Handshake,
  Truck,
  CalendarClock,
  History,
  Stethoscope,
  FolderKanban,
  TrendingUp,
  IndianRupee,
  Receipt,
  User,
  ArrowRight,
  Volume2,
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { api } from '../../services/api';
import { speakTamilCue } from '../../utils/voiceCue';
import SupportNetworkPanel from '../../components/support/SupportNetworkPanel';
import NearbyCropsSection from '../../components/farmer/NearbyCropsSection';

export default function FarmerHomePage() {
  const { user, lang } = useAuth();
  const navigate = useNavigate();
  const [memory, setMemory] = useState(null);

  useEffect(() => {
    if (!user?.farmer_id) return;
    api.getFarmerMemory(user.farmer_id).then(setMemory).catch(() => {});
  }, [user]);

  const farmer = memory?.farmer;
  const latestConv = memory?.conversations?.[0];
  const openCase = memory?.open_cases?.[0];
  const displayName = farmer?.tamil_name || farmer?.full_name || user?.full_name || 'விவசாயி';

  // Priority 1 — Six Main Farmer Action Feature Boxes
  const primaryActions = [
    {
      to: '/farmer/voice',
      icon: Mic,
      title: lang === 'ta' ? 'குரல் உதவி' : 'Vivasayi Kural',
      desc: lang === 'ta' ? 'தமிழில் பேசவும்' : 'Speak to assistant',
    },
    {
      to: '/farmer/farm?tab=farms',
      icon: MapPin,
      title: lang === 'ta' ? 'என் நிலம்' : 'My Farm',
      desc: lang === 'ta' ? 'நிலம் & பாசனம்' : 'Farm details',
    },
    {
      to: '/farmer/farm?tab=crops',
      icon: Sprout,
      title: lang === 'ta' ? 'பயிர்கள்' : 'Crops',
      desc: lang === 'ta' ? 'பயிர் பராமரிப்பு' : 'Crop management',
    },
    {
      to: '/farmer/market?tab=available',
      icon: Store,
      title: lang === 'ta' ? 'சந்தை' : 'Market',
      desc: lang === 'ta' ? 'வாங்கல் & விற்றல்' : 'Buy & Sell',
    },
    {
      to: '/farmer/market?tab=preorders',
      icon: Handshake,
      title: lang === 'ta' ? 'முன்பதிவு' : 'Pre-Bookings',
      desc: lang === 'ta' ? 'விளைச்சல் முன்பதிவு' : 'Reserve produce',
    },
    {
      to: '/farmer/orders',
      icon: Truck,
      title: lang === 'ta' ? 'ஆர்டர்கள்' : 'Orders',
      desc: lang === 'ta' ? 'ஆர்டர் நிலை' : 'Track orders',
    },
  ];

  // Priority 2 — Compact Supporting Feature Shortcuts
  const supportingShortcuts = [
    {
      to: '/farmer/farm?tab=expected',
      icon: CalendarClock,
      title: lang === 'ta' ? 'வரவிருக்கும் அறுவடை' : 'Expected Harvest',
    },
    {
      to: '/farmer/memory',
      icon: History,
      title: lang === 'ta' ? 'பண்ணை நினைவகம்' : 'Farm Memory',
    },
    {
      to: '/farmer/support',
      icon: Stethoscope,
      title: lang === 'ta' ? 'நிபுணர் உதவி' : 'Expert Support',
    },
    {
      to: '/farmer/support',
      icon: FolderKanban,
      title: lang === 'ta' ? 'உதவி வழக்குகள்' : 'Support Cases',
    },
    {
      to: '/farmer/market?tab=requirements',
      icon: TrendingUp,
      title: lang === 'ta' ? 'சந்தை விலை' : 'Market Prices',
    },
    {
      to: '/farmer/orders',
      icon: Truck,
      title: lang === 'ta' ? 'போக்குவரத்து' : 'Logistics',
    },
    {
      to: '/farmer/payments?tab=pending',
      icon: IndianRupee,
      title: lang === 'ta' ? 'பணம் வரவு' : 'Payments',
    },
    {
      to: '/farmer/payments?tab=transactions',
      icon: Receipt,
      title: lang === 'ta' ? 'பரிவர்த்தனைகள்' : 'Transactions',
    },
    {
      to: '/farmer/profile',
      icon: User,
      title: lang === 'ta' ? 'சுயவிவரம்' : 'Profile',
    },
  ];

  const handleVoiceGuide = () => {
    speakTamilCue(
      lang === 'ta'
        ? 'வணக்கம். குரலில் பேச பெரிய பச்சை பொத்தானைத் தொடவும். என் நிலம், பயிர்கள், சந்தை, முன்பதிவு, ஆர்டர் பெட்டிகளைப் பயன்படுத்தலாம்.'
        : 'Welcome. Tap Speak Now for Vivasayi Kural voice support, or select any action box below.'
    );
  };

  return (
    <div className="space-y-6">
      {/* Simple Welcome Header */}
      <section className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3 min-w-0">
          <div className="h-11 w-11 shrink-0 rounded-full bg-uzhavan-primary-container text-uzhavan-on-primary-container border border-uzhavan-border flex items-center justify-center text-sm font-semibold">
            {displayName.slice(0, 2).toUpperCase()}
          </div>
          <div className="min-w-0">
            <h1 className="text-base font-semibold text-uzhavan-text truncate">{displayName}</h1>
            <p className="text-xs text-uzhavan-muted-strong truncate">
              {farmer ? `${farmer.village}, ${farmer.district}` : 'UZHAVAN360'}
            </p>
          </div>
        </div>

        <button
          type="button"
          onClick={handleVoiceGuide}
          className="inline-flex items-center gap-1.5 rounded-full border border-uzhavan-border bg-white px-3 py-1.5 text-xs font-semibold text-uzhavan-primary hover:bg-uzhavan-primary-container min-h-[38px] shrink-0"
        >
          <Volume2 className="h-3.5 w-3.5 shrink-0" />
          <span>{lang === 'ta' ? 'கேட்க' : 'Audio Guide'}</span>
        </button>
      </section>

      {/* One Prominent Vivasayi Kural Voice-Assistant Section */}
      <section className="card flex flex-col sm:flex-row items-center justify-between gap-4 p-5 sm:p-6">
        <div className="text-center sm:text-left space-y-1.5 min-w-0">
          <div className="text-xs font-semibold text-uzhavan-primary">
            {lang === 'ta' ? 'விவசாயி குரல் (Vivasayi Kural)' : 'Vivasayi Kural Voice Assistant'}
          </div>
          <h2 className="text-lg sm:text-xl font-bold text-uzhavan-text leading-snug">
            {lang === 'ta'
              ? 'உங்கள் பயிர் கேள்விகளைத் தமிழில் கேளுங்கள்'
              : 'Ask crop, soil, or market questions by voice'}
          </h2>
          <p className="text-xs text-uzhavan-muted-strong">
            {lang === 'ta' ? 'தமிழ் / Tanglish பேச்சு உதவி' : 'Supports natural Tamil and Tanglish speech'}
          </p>
        </div>

        <button
          type="button"
          onClick={() => navigate('/farmer/voice')}
          aria-label="பேச தொடங்குங்கள் — Open Vivasayi Kural"
          className="btn-primary rounded-2xl px-6 py-4 min-h-[56px] w-full sm:w-auto shrink-0"
        >
          <Mic className="h-5 w-5 shrink-0" />
          <span>{lang === 'ta' ? 'பேச தொடங்குங்கள்' : 'Tap to Speak'}</span>
        </button>
      </section>

      {/* Priority 1 — Six Main Graphical Action Feature Boxes */}
      <section className="space-y-2.5">
        <h2 className="text-xs font-semibold text-uzhavan-muted-strong">
          {lang === 'ta' ? 'முக்கிய சேவைகள் (Main Actions)' : 'Main Actions'}
        </h2>
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
          {primaryActions.map((item) => {
            const Icon = item.icon;
            return (
              <Link
                key={item.title}
                to={item.to}
                className="group rounded-xl border border-uzhavan-border bg-white p-4 hover:border-uzhavan-primary hover:bg-uzhavan-primary-container/25 transition-colors flex flex-col justify-between gap-3 min-h-[108px]"
              >
                <div className="h-10 w-10 rounded-lg bg-uzhavan-primary-container text-uzhavan-primary flex items-center justify-center shrink-0">
                  <Icon className="h-5 w-5" />
                </div>
                <div className="min-w-0">
                  <div className="text-sm font-semibold text-uzhavan-text break-words">{item.title}</div>
                  <div className="text-xs text-uzhavan-muted-strong mt-0.5 break-words">{item.desc}</div>
                </div>
              </Link>
            );
          })}
        </div>
      </section>

      {/* Priority 2 — Compact Supporting Feature Shortcuts */}
      <section className="space-y-2.5">
        <h2 className="text-xs font-semibold text-uzhavan-muted-strong">
          {lang === 'ta' ? 'பண்ணை & கணக்கு சேவைகள்' : 'Supporting Services'}
        </h2>
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
          {supportingShortcuts.map((item) => {
            const Icon = item.icon;
            return (
              <Link
                key={item.title}
                to={item.to}
                className="rounded-xl border border-uzhavan-border bg-white px-3 py-2.5 hover:border-uzhavan-primary transition-colors flex items-center gap-2.5 min-h-[48px]"
              >
                <Icon className="h-4 w-4 text-uzhavan-primary shrink-0" />
                <span className="text-xs font-semibold text-uzhavan-text break-words leading-snug">{item.title}</span>
              </Link>
            );
          })}
        </div>
      </section>

      {/* Nearby Crops (Opt-In Cultivation Discovery) */}
      <NearbyCropsSection lang={lang} farmer={farmer} />

      {/* Direct Swipe-to-Call Assigned FPO Officer & Local Support Link */}
      <SupportNetworkPanel compact />

      {/* Status & Next Actions */}
      {(latestConv || openCase) && (
        <section className="space-y-2.5">
          <h2 className="text-xs font-semibold text-uzhavan-muted-strong">
            {lang === 'ta' ? 'தற்போதைய நிலை & அடுத்த செயல்' : 'Current Status & Next Actions'}
          </h2>
          {openCase && (
            <Link
              to="/farmer/support"
              className="card-tonal flex items-center justify-between gap-3 hover:bg-uzhavan-primary-container transition-colors min-h-[56px]"
            >
              <div className="min-w-0">
                <div className="text-xs font-medium text-uzhavan-muted-strong">
                  <span className="mono-id text-uzhavan-primary">{openCase.case_code}</span> • {openCase.status}
                </div>
                <div className="text-sm font-semibold text-uzhavan-text truncate">{openCase.problem_title}</div>
              </div>
              <ArrowRight className="h-4 w-4 text-uzhavan-primary shrink-0" />
            </Link>
          )}
          {latestConv && (
            <Link
              to={`/farmer/voice?conv=${latestConv.id}`}
              className="card-tonal flex items-center justify-between gap-3 hover:bg-uzhavan-primary-container transition-colors min-h-[56px]"
            >
              <div className="min-w-0">
                <div className="text-xs font-medium text-uzhavan-muted-strong">
                  {lang === 'ta' ? 'சமீபத்திய ஆலோசனை' : 'Recent Consultation'}
                </div>
                <div className="text-sm font-semibold text-uzhavan-text truncate">{latestConv.title}</div>
              </div>
              <ArrowRight className="h-4 w-4 text-uzhavan-primary shrink-0" />
            </Link>
          )}
        </section>
      )}
    </div>
  );
}
