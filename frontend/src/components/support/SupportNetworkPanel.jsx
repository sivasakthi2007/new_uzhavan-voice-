import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Building2,
  MapPin,
  Tractor,
  Wrench,
  Users,
  Stethoscope,
  ShieldCheck,
  Navigation,
  Phone,
  ArrowRight,
} from 'lucide-react';
import { api } from '../../services/api';
import { useAuth } from '../../context/AuthContext';
import SwipeToCall from '../common/SwipeToCall';
import HorizontalTabs from '../common/HorizontalTabs';

const SERVICE_FILTERS = [
  { id: 'all', labelTa: 'அனைத்தும்', labelEn: 'All Services', icon: Users },
  { id: 'tractor_operator', labelTa: 'டிராக்டர்', labelEn: 'Tractor Operator', icon: Tractor },
  { id: 'farm_worker', labelTa: 'பண்ணை ஊழியர்', labelEn: 'Farm Workers', icon: Users },
  { id: 'equipment_provider', labelTa: 'கருவி சேவை', labelEn: 'Equipment', icon: Wrench },
  { id: 'agri_support', labelTa: 'வேளாண் உதவி', labelEn: 'Agri Support', icon: Stethoscope },
];

function ServiceIcon({ type }) {
  const found = SERVICE_FILTERS.find((s) => s.id === type);
  const Icon = found ? found.icon : Phone;
  return <Icon className="h-5 w-5 text-uzhavan-primary shrink-0" />;
}

/**
 * Displays verified FPO Officer and location-aware Local Support Network contacts
 * backed strictly by real database records, with privacy-first location handling.
 */
export default function SupportNetworkPanel({ compact = false }) {
  const { user, lang } = useAuth();
  const [contactTab, setContactTab] = useState('fpo');
  const [serviceType, setServiceType] = useState('all');
  const [manualDistrict, setManualDistrict] = useState('');
  const [showLocationBox, setShowLocationBox] = useState(false);
  const [locationNotice, setLocationNotice] = useState('');
  const [data, setData] = useState(null);
  const [channelCfg, setChannelCfg] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const fetchContacts = async (overrideDistrict = manualDistrict, svc = serviceType) => {
    setLoading(true);
    setError('');
    try {
      const res = await api.getSupportContacts({
        farmer_id: user?.farmer_id || undefined,
        district: overrideDistrict.trim() || undefined,
        service_type: svc !== 'all' ? svc : undefined,
      });
      setData(res);
    } catch (e) {
      setError(e.message || 'Unable to load verified support contacts');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (!user) return;
    fetchContacts('', 'all');
    api.getTelephonyConfig?.()?.then(setChannelCfg).catch(() => {});
  }, [user?.id, user?.farmer_id]);

  const handleRequestDeviceLocation = () => {
    setLocationNotice('');
    if (typeof navigator === 'undefined' || !navigator.geolocation) {
      setLocationNotice(
        lang === 'ta'
          ? 'சாதன GPS கிடைக்கவில்லை. கீழே மாவட்டப் பெயரை உள்ளிடவும்.'
          : 'Device location is unavailable. Enter your district manually below.'
      );
      setShowLocationBox(true);
      return;
    }
    navigator.geolocation.getCurrentPosition(
      () => {
        // Respect privacy: do not upload raw coordinates silently; keep saved district or allow manual district refinement
        setLocationNotice(
          lang === 'ta'
            ? 'இருப்பிட அனுமதி பெறப்பட்டது. உங்கள் பகுதி மாவட்டத்தைத் தேவைப்பட்டால் மாற்றலாம்.'
            : 'Location permission granted. Confirm or refine your district below.'
        );
        setShowLocationBox(true);
      },
      () => {
        setLocationNotice(
          lang === 'ta'
            ? 'இருப்பிட அனுமதி வழங்கப்படவில்லை. கீழே உங்கள் மாவட்டத்தை உள்ளிடவும்.'
            : 'Location permission denied. Enter your district manually below.'
        );
        setShowLocationBox(true);
      },
      { timeout: 6000 }
    );
  };

  const handleManualLocationApply = (e) => {
    e.preventDefault();
    fetchContacts(manualDistrict, serviceType);
  };

  const handleDialerLog = (category, id) => {
    api.logCallIntent({ contact_category: category, contact_id: id, farmer_id: user?.farmer_id || undefined }).catch(() => {});
  };

  const fpo = data?.fpo_officer || null;
  const localContacts = data?.local_contacts || [];
  const activeDistrict = data?.farmer_location?.district || '';

  // Compact card on Farmer Home Dashboard: Assigned FPO Officer + Quick Link to Local Network
  if (compact) {
    return (
      <section className="card space-y-3" aria-label="Call FPO Officer">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2 min-w-0">
            <div className="h-9 w-9 rounded-lg bg-uzhavan-primary-container text-uzhavan-primary flex items-center justify-center shrink-0">
              <Building2 className="h-4 w-4" />
            </div>
            <div className="min-w-0">
              <h2 className="text-sm font-semibold text-uzhavan-text truncate">
                {lang === 'ta' ? 'FPO அதிகாரி & உள்ளூர் உதவி' : 'Call FPO Officer & Local Help'}
              </h2>
              <p className="text-xs text-uzhavan-muted-strong truncate">
                {fpo ? `${fpo.officer_name} • ${fpo.phone}` : lang === 'ta' ? 'சரிபார்க்கப்பட்ட தொடர்புகள்' : 'Verified support contacts'}
              </p>
            </div>
          </div>

          <Link
            to="/farmer/support"
            className="text-xs font-semibold text-uzhavan-primary hover:underline inline-flex items-center gap-1 shrink-0"
          >
            <span>{lang === 'ta' ? 'உள்ளூர் தொடர்புகள்' : 'Local Network'}</span>
            <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>

        {loading ? (
          <div className="text-xs text-uzhavan-muted">Loading verified FPO officer...</div>
        ) : fpo ? (
          <div className="space-y-2.5">
            <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
              <div className="text-uzhavan-text">
                <strong>{fpo.officer_name}</strong> ({fpo.role_title}) — {fpo.fpo_name}
              </div>
              {fpo.availability_status && (
                <span className="rounded-full bg-uzhavan-leaf-soft px-2.5 py-0.5 text-[11px] font-semibold text-uzhavan-on-primary-container">
                  {fpo.availability_status}
                </span>
              )}
            </div>
            <SwipeToCall
              contactName={fpo.officer_name}
              contactRole={`${fpo.role_title} • ${fpo.fpo_name}`}
              phone={fpo.phone}
              locationText={`${fpo.taluk ? `${fpo.taluk}, ` : ''}${fpo.district}`}
              lang={lang}
              onDialerConfirmed={() => handleDialerLog('fpo_officer', fpo.id)}
            />
          </div>
        ) : (
          <div className="text-xs text-uzhavan-muted">
            {lang === 'ta'
              ? 'ஒதுக்கப்பட்ட FPO அதிகாரி விவரம் இல்லை.'
              : 'No verified FPO officer assigned to this profile yet.'}
          </div>
        )}
      </section>
    );
  }

  // Full Support Contacts View (Integrated into /farmer/support)
  return (
    <section className="card space-y-4" aria-label="Swipe to Call FPO and Local Support Network">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <h2 className="text-base font-semibold text-uzhavan-text flex items-center gap-2">
            <Phone className="h-4 w-4 text-uzhavan-primary shrink-0" />
            <span>{lang === 'ta' ? 'அழைத்து உதவி பெற (Swipe to Call)' : 'Call FPO & Local Support Network'}</span>
          </h2>
          <p className="text-xs text-uzhavan-muted-strong mt-0.5">
            {lang === 'ta'
              ? 'சரிபார்க்கப்பட்ட FPO அதிகாரி மற்றும் உங்கள் பகுதி உள்ளூர் உதவித் தொடர்புகள்.'
              : 'Verified FPO officer and nearby agricultural support contacts.'}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-1.5 text-xs">
          {activeDistrict && (
            <span className="inline-flex items-center gap-1 rounded-full bg-uzhavan-surface-low border border-uzhavan-border px-2.5 py-1 text-uzhavan-text font-medium">
              <MapPin className="h-3.5 w-3.5 text-uzhavan-primary" />
              <span>{activeDistrict}</span>
            </span>
          )}
          <button
            type="button"
            onClick={() => setShowLocationBox((s) => !s)}
            className="btn-secondary py-1 px-3 text-xs min-h-[34px]"
          >
            {lang === 'ta' ? 'இடம் மாற்று' : 'Change Location'}
          </button>
        </div>
      </div>

      {showLocationBox && (
        <div className="card-tonal space-y-2.5 border border-uzhavan-border">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="text-xs font-semibold text-uzhavan-text">
              {lang === 'ta' ? 'பகுதி அடிப்படையில் தேட (Location Filter)' : 'Search by District / Manual Location Fallback'}
            </span>
            <button
              type="button"
              onClick={handleRequestDeviceLocation}
              className="inline-flex items-center gap-1 text-xs font-semibold text-uzhavan-primary hover:underline"
            >
              <Navigation className="h-3.5 w-3.5" />
              <span>{lang === 'ta' ? 'சாதன இருப்பிட அனுமதி' : 'Check Device Location'}</span>
            </button>
          </div>

          {locationNotice && <div className="text-xs text-uzhavan-muted-strong">{locationNotice}</div>}

          <form onSubmit={handleManualLocationApply} className="flex flex-wrap gap-2">
            <input
              className="input-field flex-1 min-h-[40px]"
              placeholder={lang === 'ta' ? 'மாவட்டம் (எ.கா: Thanjavur, Erode, Dindigul)' : 'District (e.g. Thanjavur, Erode)'}
              value={manualDistrict}
              onChange={(e) => setManualDistrict(e.target.value)}
            />
            <button type="submit" className="btn-primary py-2 min-h-[40px]">
              {lang === 'ta' ? 'தேடு' : 'Apply'}
            </button>
            {manualDistrict && (
              <button
                type="button"
                onClick={() => {
                  setManualDistrict('');
                  fetchContacts('', serviceType);
                }}
                className="btn-secondary py-2 min-h-[40px]"
              >
                {lang === 'ta' ? 'மீட்டமை' : 'Reset'}
              </button>
            )}
          </form>
        </div>
      )}

      <HorizontalTabs
        lang={lang}
        activeTab={contactTab}
        onChange={setContactTab}
        ariaLabel="Contact category tabs"
        tabs={[
          { id: 'fpo', labelTa: 'FPO அதிகாரி', labelEn: 'FPO Officer', count: fpo ? 1 : 0 },
          { id: 'local', labelTa: 'உள்ளூர் உதவி', labelEn: 'Local Support Network', count: localContacts.length },
        ]}
      />

      {error && (
        <div className="rounded-lg bg-uzhavan-danger-soft p-3 text-xs text-uzhavan-danger-text">{error}</div>
      )}

      {/* Official IVR Helpline, Missed Call & Keypad Simulator Bar */}
      <div className="rounded-xl border border-uzhavan-border bg-uzhavan-surface-low p-3 flex flex-wrap items-center justify-between gap-3 text-xs">
        <div className="space-y-0.5 min-w-0">
          <div className="font-semibold text-uzhavan-text">
            {lang === 'ta'
              ? 'பட்டன் போன் தமிழ் குரல் IVR & மிஸ்டு கால் உதவி'
              : 'Keypad Phone Tamil Voice IVR & Missed-Call Helpline'}
          </div>
          <div className="text-uzhavan-muted-strong flex flex-wrap gap-x-3 gap-y-0.5">
            <span>
              IVR: <strong className="mono-id text-uzhavan-primary">{channelCfg?.helpline_number || '+91-4362-200360'}</strong>
            </span>
            <span>
              Missed Call: <strong className="mono-id text-amber-700">{channelCfg?.missed_call_number || '+91-4362-200361'}</strong>
            </span>
          </div>
        </div>
        <Link
          to="/farmer/ivr-simulator"
          className="inline-flex items-center gap-1.5 rounded-lg bg-uzhavan-primary text-white px-3 py-2 text-xs font-semibold hover:opacity-95 shrink-0 min-h-[36px]"
        >
          <Phone className="h-3.5 w-3.5" />
          <span>{lang === 'ta' ? 'பட்டன் போன் IVR சோதிக்க' : 'Open IVR Simulator'}</span>
        </Link>
      </div>

      {loading ? (
        <div className="py-4 text-sm text-uzhavan-muted">Loading verified contacts...</div>
      ) : contactTab === 'fpo' ? (
        fpo ? (
          <article className="card-tonal border border-uzhavan-border space-y-3">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div className="flex items-start gap-3 min-w-0">
                <div className="h-11 w-11 rounded-xl bg-uzhavan-primary-container text-uzhavan-primary flex items-center justify-center shrink-0">
                  <Building2 className="h-5 w-5" />
                </div>
                <div className="min-w-0">
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span className="text-base font-bold text-uzhavan-text">{fpo.officer_name}</span>
                    <span className="inline-flex items-center gap-1 rounded-full bg-uzhavan-primary-container px-2 py-0.5 text-[11px] font-semibold text-uzhavan-primary">
                      <ShieldCheck className="h-3 w-3" />
                      <span>{lang === 'ta' ? 'சரிபார்க்கப்பட்டது' : 'Verified'}</span>
                    </span>
                  </div>
                  <div className="text-xs font-medium text-uzhavan-muted-strong mt-0.5">
                    {fpo.role_title} • {fpo.fpo_name}
                  </div>
                  <div className="text-xs text-uzhavan-muted mt-0.5">
                    {fpo.taluk ? `${fpo.taluk}, ` : ''}
                    {fpo.district} • <span className="mono-id text-uzhavan-primary font-semibold">{fpo.phone}</span>
                  </div>
                </div>
              </div>

              {fpo.availability_status && (
                <span className="rounded-full bg-uzhavan-leaf-soft px-3 py-1 text-xs font-semibold text-uzhavan-on-primary-container shrink-0">
                  {fpo.availability_status}
                </span>
              )}
            </div>

            <SwipeToCall
              contactName={fpo.officer_name}
              contactRole={`${fpo.role_title} • ${fpo.fpo_name}`}
              phone={fpo.phone}
              locationText={`${fpo.taluk ? `${fpo.taluk}, ` : ''}${fpo.district}`}
              lang={lang}
              onDialerConfirmed={() => handleDialerLog('fpo_officer', fpo.id)}
            />
          </article>
        ) : (
          <div className="card-tonal text-sm text-uzhavan-muted">
            {lang === 'ta'
              ? 'இந்த மாவட்டத்தில் சரிபார்க்கப்பட்ட FPO அதிகாரி இல்லை.'
              : 'No verified FPO officer found in the database for this area.'}
          </div>
        )
      ) : (
        <div className="space-y-3">
          {/* Service Type Filter Pills */}
          <div className="flex flex-wrap gap-1.5" role="group" aria-label="Filter local services">
            {SERVICE_FILTERS.map((sf) => {
              const Icon = sf.icon;
              const active = serviceType === sf.id;
              return (
                <button
                  key={sf.id}
                  type="button"
                  onClick={() => {
                    setServiceType(sf.id);
                    fetchContacts(manualDistrict, sf.id);
                  }}
                  className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1.5 text-xs font-semibold border transition-colors min-h-[36px] ${
                    active
                      ? 'border-uzhavan-primary bg-uzhavan-primary text-white'
                      : 'border-uzhavan-border bg-white text-uzhavan-text hover:border-uzhavan-primary'
                  }`}
                >
                  <Icon className="h-3.5 w-3.5 shrink-0" />
                  <span>{lang === 'ta' ? sf.labelTa : sf.labelEn}</span>
                </button>
              );
            })}
          </div>

          {localContacts.length === 0 ? (
            <div className="card-tonal text-sm text-uzhavan-muted">
              {lang === 'ta'
                ? 'தேர்ந்தெடுத்த பகுதி / சேவை வகையில் சரிபார்க்கப்பட்ட தொடர்புகள் இல்லை.'
                : 'No verified local support contacts exist in the database for this location and service filter.'}
            </div>
          ) : (
            <div className="space-y-3">
              {localContacts.map((c) => (
                <article key={c.id} className="card-tonal border border-uzhavan-border space-y-3">
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div className="flex items-start gap-3 min-w-0">
                      <div className="h-10 w-10 rounded-lg bg-white border border-uzhavan-border flex items-center justify-center shrink-0">
                        <ServiceIcon type={c.service_type} />
                      </div>
                      <div className="min-w-0">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <span className="text-sm font-bold text-uzhavan-text">{c.name}</span>
                          <span className="inline-flex items-center gap-1 rounded-full bg-uzhavan-primary-container px-2 py-0.5 text-[11px] font-semibold text-uzhavan-primary">
                            <ShieldCheck className="h-3 w-3" />
                            <span>{lang === 'ta' ? c.service_label_ta : c.service_label_en}</span>
                          </span>
                        </div>
                        <div className="text-xs text-uzhavan-muted-strong mt-0.5">
                          {c.village}, {c.district}
                          {c.organization ? ` • ${c.organization}` : ''}
                        </div>
                        <div className="mono-id text-uzhavan-primary font-semibold mt-0.5">{c.phone}</div>
                        {c.notes && <div className="text-[11px] text-uzhavan-muted mt-0.5">{c.notes}</div>}
                      </div>
                    </div>

                    {c.availability_status && (
                      <span className="rounded-full bg-uzhavan-leaf-soft px-2.5 py-0.5 text-[11px] font-semibold text-uzhavan-on-primary-container shrink-0">
                        {c.availability_status}
                      </span>
                    )}
                  </div>

                  <SwipeToCall
                    contactName={c.name}
                    contactRole={lang === 'ta' ? c.service_label_ta : c.service_label_en}
                    phone={c.phone}
                    locationText={`${c.village}, ${c.district}`}
                    lang={lang}
                    onDialerConfirmed={() => handleDialerLog('local_support', c.id)}
                  />
                </article>
              ))}
            </div>
          )}
        </div>
      )}
    </section>
  );
}
