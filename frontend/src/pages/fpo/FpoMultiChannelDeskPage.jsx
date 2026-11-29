import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  PhoneCall,
  PhoneMissed,
  MessageSquare,
  Users,
  Headphones,
  CheckCircle2,
  Clock,
  AlertTriangle,
  Radio,
  Send,
  Smartphone,
} from 'lucide-react';
import { api } from '../../services/api';
import { useAuth } from '../../context/AuthContext';
import HorizontalTabs from '../../components/common/HorizontalTabs';
import ButtonPhoneSimulator from '../../components/ivr/ButtonPhoneSimulator';

const STATUS_BADGES = {
  pending: 'bg-amber-100 text-amber-800',
  assigned: 'bg-sky-100 text-sky-800',
  calling: 'bg-indigo-100 text-indigo-800',
  retry_scheduled: 'bg-orange-100 text-orange-800',
  escalated: 'bg-rose-100 text-rose-800',
  completed: 'bg-emerald-100 text-emerald-800',
  cancelled: 'bg-slate-200 text-slate-700',
  simulated_queued: 'bg-amber-100 text-amber-800',
  delivered: 'bg-emerald-100 text-emerald-800',
  provider_not_configured: 'bg-slate-200 text-slate-700',
  failed: 'bg-rose-100 text-rose-800',
  skipped_no_consent: 'bg-slate-200 text-slate-700',
};

export default function FpoMultiChannelDeskPage() {
  const { lang } = useAuth();
  const [activeTab, setActiveTab] = useState('overview');
  const [summary, setSummary] = useState(null);
  const [sessions, setSessions] = useState([]);
  const [callbacks, setCallbacks] = useState([]);
  const [cases, setCases] = useState([]);
  const [smsLogs, setSmsLogs] = useState([]);
  const [contactsBundle, setContactsBundle] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [showSimulator, setShowSimulator] = useState(false);

  // SMS quick form
  const [smsPhone, setSmsPhone] = useState('9876543210');
  const [smsTemplate, setSmsTemplate] = useState('callback_ack');
  const [smsText, setSmsText] = useState('');

  // Attempt inline editor
  const [attemptTargetId, setAttemptTargetId] = useState(null);
  const [attemptOutcome, setAttemptOutcome] = useState('connected');
  const [attemptSummary, setAttemptSummary] = useState('');

  const loadAll = async () => {
    setLoading(true);
    setError('');
    try {
      const [sumRes, sessRes, cbRes, caseRes, smsRes, cntRes] = await Promise.all([
        api.getFpoCommunicationsSummary(),
        api.listIvrSessions(),
        api.listCallbacks(),
        api.listCases(),
        api.listSmsLogs(),
        api.getSupportContacts({ include_unverified: true }),
      ]);
      setSummary(sumRes);
      setSessions(Array.isArray(sessRes) ? sessRes : []);
      setCallbacks(Array.isArray(cbRes) ? cbRes : []);
      setCases(Array.isArray(caseRes) ? caseRes : []);
      setSmsLogs(Array.isArray(smsRes) ? smsRes : []);
      setContactsBundle(cntRes);
    } catch (e) {
      setError(e.message || 'Unable to load multi-channel operations data');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleAssignOfficer = async (cbId, officerId) => {
    setNotice('');
    try {
      await api.assignCallback(cbId, { officer_id: officerId ? Number(officerId) : null });
      setNotice('Officer assigned to callback request.');
      await loadAll();
    } catch (e) {
      setError(e.message);
    }
  };

  const handleStatusChange = async (cbId, statusVal) => {
    setNotice('');
    try {
      await api.updateCallbackStatus(cbId, { callback_status: statusVal });
      setNotice(`Callback marked ${statusVal}.`);
      await loadAll();
    } catch (e) {
      setError(e.message);
    }
  };

  const handleSubmitAttempt = async (cbId) => {
    setNotice('');
    try {
      await api.logCallbackAttempt(cbId, {
        call_outcome: attemptOutcome,
        duration_seconds: attemptOutcome === 'connected' || attemptOutcome === 'resolved' ? 120 : 0,
        summary: attemptSummary || `Call attempt logged (${attemptOutcome}) by FPO desk.`,
      });
      setAttemptTargetId(null);
      setAttemptSummary('');
      setNotice(`Logged attempt (${attemptOutcome}) on callback.`);
      await loadAll();
    } catch (e) {
      setError(e.message);
    }
  };

  const handleSendSms = async (e) => {
    e.preventDefault();
    setNotice('');
    setError('');
    try {
      const res = await api.sendSms({
        recipient_phone: smsPhone,
        template_key: smsTemplate,
        language: lang === 'en' ? 'en' : 'ta',
        message_body: smsText.trim() || undefined,
        variables: { code: 'FPO-DESK', officer: 'FPO Coordinator', crop: 'Paddy', ref: '24' },
      });
      setSmsText('');
      setNotice(`SMS queued (${res.message_code} — ${res.delivery_status}).`);
      await loadAll();
    } catch (e2) {
      setError(e2.message);
    }
  };

  const handleVerifyLocal = async (contactId, statusVal) => {
    try {
      await api.verifyLocalSupportContact(contactId, statusVal);
      setNotice(`Contact status updated to ${statusVal}.`);
      await loadAll();
    } catch (e) {
      setError(e.message);
    }
  };

  const metrics = summary?.metrics || {};
  const channelCfg = summary?.channel_config || {};
  const officers = summary?.officers || [];
  const missedCalls = callbacks.filter((c) => c.source_channel === 'missed_call');

  const tabs = [
    { id: 'overview', labelTa: 'மேற்பார்வை', labelEn: 'Overview', count: metrics.pending_callbacks },
    { id: 'ivr_calls', labelTa: 'IVR அழைப்புகள்', labelEn: 'IVR Calls', count: sessions.length },
    { id: 'missed_calls', labelTa: 'மிஸ்டு கால்கள்', labelEn: 'Missed Calls', count: missedCalls.length },
    { id: 'callbacks', labelTa: 'திரும்ப அழைப்பு', labelEn: 'Callback Queue', count: callbacks.length },
    { id: 'cases', labelTa: 'உதவி வழக்குகள்', labelEn: 'Support Cases', count: cases.length },
    { id: 'sms_logs', labelTa: 'SMS பதிவுகள்', labelEn: 'SMS Logs', count: smsLogs.length },
    { id: 'local_contacts', labelTa: 'உள்ளூர் தொடர்புகள்', labelEn: 'Local Contacts' },
  ];

  const renderCallbackRows = (rows) => (
    <div className="overflow-x-auto">
      <table className="w-full text-left text-xs border-collapse">
        <thead>
          <tr className="border-b border-uzhavan-border text-uzhavan-muted uppercase text-[11px]">
            <th className="py-2.5 pr-3">Code / Channel</th>
            <th className="py-2.5 pr-3">Caller</th>
            <th className="py-2.5 pr-3">District & Notes</th>
            <th className="py-2.5 pr-3">Officer</th>
            <th className="py-2.5 pr-3">Status & Attempts</th>
            <th className="py-2.5 text-right">Actions</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-uzhavan-border">
          {rows.map((cb) => (
            <React.Fragment key={cb.id}>
              <tr className="align-top hover:bg-uzhavan-surface-low/60">
                <td className="py-3 pr-3 whitespace-nowrap">
                  <div className="mono-id font-semibold text-uzhavan-text">{cb.request_code}</div>
                  <div className="text-[11px] text-uzhavan-muted capitalize mt-0.5">
                    {cb.source_channel.replace('_', ' ')}
                  </div>
                </td>
                <td className="py-3 pr-3">
                  <div className="font-semibold text-uzhavan-text">{cb.caller_name}</div>
                  <div className="font-mono text-[11px] text-uzhavan-primary">{cb.caller_phone_masked}</div>
                </td>
                <td className="py-3 pr-3 max-w-[240px]">
                  <div className="font-medium text-uzhavan-text">{cb.district || 'General'}</div>
                  <div className="text-[11px] text-uzhavan-muted-strong break-words">{cb.notes}</div>
                </td>
                <td className="py-3 pr-3 min-w-[150px]">
                  <select
                    value={cb.assigned_officer_id || ''}
                    onChange={(e) => handleAssignOfficer(cb.id, e.target.value)}
                    className="input-field py-1 text-xs min-h-[34px]"
                    aria-label={`Assign officer for ${cb.request_code}`}
                  >
                    <option value="">-- Unassigned --</option>
                    {officers.map((off) => (
                      <option key={off.id} value={off.id}>
                        {off.officer_name} ({off.district})
                      </option>
                    ))}
                  </select>
                </td>
                <td className="py-3 pr-3 whitespace-nowrap">
                  <span
                    className={`inline-block rounded-full px-2 py-0.5 text-[11px] font-semibold capitalize ${
                      STATUS_BADGES[cb.callback_status] || 'bg-slate-100 text-slate-700'
                    }`}
                  >
                    {cb.callback_status.replace('_', ' ')}
                  </span>
                  <div className="text-[11px] text-uzhavan-muted mt-1">
                    Attempts: {cb.attempt_count}/{cb.max_attempts}
                  </div>
                </td>
                <td className="py-3 text-right whitespace-nowrap space-x-1.5">
                  {cb.callback_status !== 'completed' && (
                    <>
                      <button
                        type="button"
                        onClick={() => handleStatusChange(cb.id, 'calling')}
                        className="btn-secondary py-1 px-2 text-[11px] min-h-[30px]"
                      >
                        Call Now
                      </button>
                      <button
                        type="button"
                        onClick={() => {
                          setAttemptTargetId(attemptTargetId === cb.id ? null : cb.id);
                          setAttemptOutcome('resolved');
                        }}
                        className="btn-primary py-1 px-2 text-[11px] min-h-[30px]"
                      >
                        Log Call
                      </button>
                    </>
                  )}
                </td>
              </tr>
              {attemptTargetId === cb.id && (
                <tr className="bg-uzhavan-surface-low">
                  <td colSpan={6} className="p-3">
                    <div className="flex flex-wrap items-center gap-2">
                      <select
                        value={attemptOutcome}
                        onChange={(e) => setAttemptOutcome(e.target.value)}
                        className="input-field w-44 min-h-[36px] text-xs"
                      >
                        <option value="resolved">Resolved</option>
                        <option value="connected">Connected</option>
                        <option value="no_answer">No Answer (Schedule Retry)</option>
                        <option value="busy">Busy (Schedule Retry)</option>
                        <option value="switched_off">Switched Off</option>
                        <option value="wrong_number">Wrong Number</option>
                      </select>
                      <input
                        type="text"
                        value={attemptSummary}
                        onChange={(e) => setAttemptSummary(e.target.value)}
                        placeholder="Outcome summary / FPO notes..."
                        className="input-field flex-1 min-w-[200px] min-h-[36px] text-xs"
                      />
                      <button
                        type="button"
                        onClick={() => handleSubmitAttempt(cb.id)}
                        className="btn-primary py-1.5 px-3 text-xs min-h-[36px]"
                      >
                        Save Attempt
                      </button>
                      <button
                        type="button"
                        onClick={() => setAttemptTargetId(null)}
                        className="btn-secondary py-1.5 px-3 text-xs min-h-[36px]"
                      >
                        Cancel
                      </button>
                    </div>
                  </td>
                </tr>
              )}
            </React.Fragment>
          ))}
        </tbody>
      </table>
      {rows.length === 0 && (
        <div className="py-6 text-center text-xs text-uzhavan-muted">
          No callback entries match this channel yet.
        </div>
      )}
    </div>
  );

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-uzhavan-text flex items-center gap-2">
            <Headphones className="h-5 w-5 text-uzhavan-primary shrink-0" />
            <span>
              {lang === 'ta'
                ? 'FPO பல்தட தொடர்பு & குரல் IVR மையம்'
                : 'FPO Multi-Channel IVR & Callback Desk'}
            </span>
          </h1>
          <p className="text-xs text-uzhavan-muted-strong mt-0.5">
            Unified Voice IVR calls, missed-call callbacks, support cases, SMS alerts & verified local contacts.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <span className="inline-flex items-center gap-1.5 rounded-full border border-uzhavan-border bg-uzhavan-surface-low px-3 py-1.5 text-xs font-semibold text-uzhavan-primary">
            <Radio className="h-3.5 w-3.5" />
            <span>{channelCfg.telephony_mode || 'SIMULATOR_MODE'}</span>
          </span>
          <button
            type="button"
            onClick={() => setShowSimulator((s) => !s)}
            className="btn-primary py-1.5 px-3 text-xs min-h-[36px]"
          >
            <Smartphone className="h-3.5 w-3.5" />
            <span>{showSimulator ? 'Hide Phone Simulator' : 'Test Button Phone IVR'}</span>
          </button>
        </div>
      </div>

      {notice && (
        <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-3.5 py-2.5 text-xs font-medium text-emerald-800 flex items-center gap-2">
          <CheckCircle2 className="h-4 w-4 text-emerald-600 shrink-0" />
          <span>{notice}</span>
        </div>
      )}
      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs font-medium text-rose-800 flex items-center gap-2">
          <AlertTriangle className="h-4 w-4 text-rose-600 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {showSimulator && (
        <div className="card border-2 border-uzhavan-primary/30 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-uzhavan-text">
              Embedded Button Phone IVR Simulator (Real Local Backend)
            </h2>
            <button
              type="button"
              onClick={loadAll}
              className="btn-secondary py-1 px-2.5 text-xs min-h-[32px]"
            >
              Refresh Desk Data
            </button>
          </div>
          <ButtonPhoneSimulator />
        </div>
      )}

      <HorizontalTabs lang={lang} tabs={tabs} activeTab={activeTab} onChange={setActiveTab} ariaLabel="FPO communications sections" />

      {loading && !summary ? (
        <div className="card text-xs text-uzhavan-muted">Loading multi-channel desk...</div>
      ) : activeTab === 'overview' ? (
        <div className="space-y-4">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            <div className="card-tonal">
              <div className="text-xs text-uzhavan-muted">Total IVR Calls</div>
              <div className="text-2xl font-bold text-uzhavan-text mt-1">{metrics.total_ivr_calls ?? 0}</div>
              <div className="text-[11px] text-uzhavan-primary mt-0.5">{metrics.active_ivr_calls ?? 0} live</div>
            </div>
            <div className="card-tonal">
              <div className="text-xs text-uzhavan-muted">Pending Callbacks</div>
              <div className="text-2xl font-bold text-uzhavan-text mt-1">{metrics.pending_callbacks ?? 0}</div>
              <div className="text-[11px] text-amber-700 mt-0.5">{metrics.missed_calls_total ?? 0} from missed calls</div>
            </div>
            <div className="card-tonal">
              <div className="text-xs text-uzhavan-muted">Completed Callbacks</div>
              <div className="text-2xl font-bold text-uzhavan-text mt-1">{metrics.completed_callbacks ?? 0}</div>
              <div className="text-[11px] text-emerald-700 mt-0.5">Attempt history logged</div>
            </div>
            <div className="card-tonal">
              <div className="text-xs text-uzhavan-muted">SMS Notifications</div>
              <div className="text-2xl font-bold text-uzhavan-text mt-1">{metrics.sms_logs_total ?? 0}</div>
              <div className="text-[11px] text-uzhavan-muted-strong mt-0.5">{channelCfg.sms_mode || 'SIMULATOR_MODE'}</div>
            </div>
          </div>

          <div className="card grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
            <div className="space-y-1.5">
              <h2 className="text-sm font-semibold text-uzhavan-text flex items-center gap-1.5">
                <PhoneCall className="h-4 w-4 text-uzhavan-primary" />
                <span>Official Helpline & Missed Call Numbers</span>
              </h2>
              <p className="text-uzhavan-muted-strong">
                Farmers with basic keypad phones call the IVR Helpline or give a Missed Call:
              </p>
              <div className="flex flex-wrap gap-3 pt-1">
                <div className="rounded-lg border border-uzhavan-border bg-uzhavan-surface-low px-3 py-2">
                  <div className="text-[11px] text-uzhavan-muted">Tamil Voice IVR</div>
                  <div className="mono-id font-bold text-uzhavan-primary">{channelCfg.helpline_number || '+91-4362-200360'}</div>
                </div>
                <div className="rounded-lg border border-uzhavan-border bg-uzhavan-surface-low px-3 py-2">
                  <div className="text-[11px] text-uzhavan-muted">Missed Call Callback</div>
                  <div className="mono-id font-bold text-amber-700">{channelCfg.missed_call_number || '+91-4362-200361'}</div>
                </div>
              </div>
            </div>
            <div className="space-y-1.5">
              <h2 className="text-sm font-semibold text-uzhavan-text flex items-center gap-1.5">
                <Clock className="h-4 w-4 text-uzhavan-primary" />
                <span>Provider Integration Status</span>
              </h2>
              <p className="text-uzhavan-muted-strong">{channelCfg.note}</p>
              <div className="text-[11px] text-uzhavan-muted">
                Sender ID: <span className="font-mono font-semibold">{channelCfg.sms_sender_id || 'UZHVAN'}</span> •
                Open Support Cases: <span className="font-semibold">{metrics.open_support_cases ?? 0}</span>
              </div>
            </div>
          </div>
        </div>
      ) : activeTab === 'ivr_calls' ? (
        <section className="card overflow-x-auto">
          <h2 className="text-sm font-semibold text-uzhavan-text mb-3">IVR Call Sessions</h2>
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="border-b border-uzhavan-border text-uzhavan-muted uppercase text-[11px]">
                <th className="py-2 pr-3">Session</th>
                <th className="py-2 pr-3">Caller</th>
                <th className="py-2 pr-3">Channel / Auth</th>
                <th className="py-2 pr-3">Menu & State</th>
                <th className="py-2 pr-3">Last Prompt</th>
                <th className="py-2 pr-3">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-uzhavan-border">
              {sessions.map((s) => (
                <tr key={s.session_code} className="align-top">
                  <td className="py-3 pr-3 whitespace-nowrap">
                    <div className="mono-id font-semibold text-uzhavan-text">{s.session_code}</div>
                    <div className="text-[11px] text-uzhavan-muted">{s.history?.length || 0} turns</div>
                  </td>
                  <td className="py-3 pr-3">
                    <div className="font-semibold text-uzhavan-text">{s.caller_name}</div>
                    <div className="font-mono text-[11px] text-uzhavan-primary">{s.caller_phone_masked}</div>
                  </td>
                  <td className="py-3 pr-3 whitespace-nowrap">
                    <div>{s.channel_mode}</div>
                    <div className="text-[11px] text-uzhavan-muted">
                      PIN: {s.pin_verified ? 'Verified' : 'Unverified'}
                    </div>
                  </td>
                  <td className="py-3 pr-3 whitespace-nowrap font-mono text-[11px]">
                    {s.current_menu}:{s.current_step}
                  </td>
                  <td className="py-3 pr-3 max-w-[260px] text-uzhavan-muted-strong break-words">
                    {s.prompt_ta || s.prompt_en}
                  </td>
                  <td className="py-3 pr-3 whitespace-nowrap">
                    <span className="rounded-full bg-uzhavan-primary-container px-2 py-0.5 text-[11px] font-semibold text-uzhavan-primary">
                      {s.session_status}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      ) : activeTab === 'missed_calls' ? (
        <section className="card space-y-3">
          <h2 className="text-sm font-semibold text-uzhavan-text flex items-center gap-2">
            <PhoneMissed className="h-4 w-4 text-amber-600" />
            <span>Missed Calls Queue (Auto-logged with SMS Ack)</span>
          </h2>
          {renderCallbackRows(missedCalls)}
        </section>
      ) : activeTab === 'callbacks' ? (
        <section className="card space-y-3">
          <h2 className="text-sm font-semibold text-uzhavan-text">Unified Multi-Channel Callback Queue</h2>
          {renderCallbackRows(callbacks)}
        </section>
      ) : activeTab === 'cases' ? (
        <section className="card space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-uzhavan-text">Linked Support Cases</h2>
            <Link to="/fpo/cases" className="text-xs font-semibold text-uzhavan-primary hover:underline">
              Open Full Triage Desk
            </Link>
          </div>
          <div className="divide-y divide-uzhavan-border text-xs">
            {cases.slice(0, 15).map((c) => (
              <div key={c.id} className="py-2.5 flex flex-wrap items-center justify-between gap-2">
                <div>
                  <span className="mono-id font-semibold mr-2">{c.case_code}</span>
                  <span className="font-semibold text-uzhavan-text">{c.problem_title}</span>
                  <div className="text-[11px] text-uzhavan-muted">{c.farmer_name} • {c.crop_name}</div>
                </div>
                <span className="rounded-full bg-uzhavan-surface-low border border-uzhavan-border px-2.5 py-0.5 font-semibold">
                  {c.status}
                </span>
              </div>
            ))}
          </div>
        </section>
      ) : activeTab === 'sms_logs' ? (
        <div className="space-y-4">
          <form onSubmit={handleSendSms} className="card space-y-3">
            <h2 className="text-sm font-semibold text-uzhavan-text flex items-center gap-1.5">
              <MessageSquare className="h-4 w-4 text-uzhavan-primary" />
              <span>Send Templated SMS Notification</span>
            </h2>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-2.5">
              <input
                type="text"
                value={smsPhone}
                onChange={(e) => setSmsPhone(e.target.value)}
                placeholder="Farmer phone (e.g. 9876543210)"
                className="input-field min-h-[40px] text-xs font-mono"
                required
              />
              <select
                value={smsTemplate}
                onChange={(e) => setSmsTemplate(e.target.value)}
                className="input-field min-h-[40px] text-xs"
              >
                <option value="callback_ack">Callback Acknowledgment</option>
                <option value="missed_call_ack">Missed Call Acknowledgment</option>
                <option value="harvest_listing_created">Harvest Listing Confirmation</option>
                <option value="market_price_digest">Agmarknet Price Digest</option>
                <option value="order_status_update">Order Status Alert</option>
              </select>
              <input
                type="text"
                value={smsText}
                onChange={(e) => setSmsText(e.target.value)}
                placeholder="Optional custom Tamil/English SMS body"
                className="input-field min-h-[40px] text-xs"
              />
            </div>
            <div className="flex justify-end">
              <button type="submit" className="btn-primary py-2 px-4 text-xs min-h-[38px]">
                <Send className="h-3.5 w-3.5" />
                <span>Queue SMS</span>
              </button>
            </div>
          </form>

          <section className="card overflow-x-auto">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="border-b border-uzhavan-border text-uzhavan-muted uppercase text-[11px]">
                  <th className="py-2 pr-3">Code</th>
                  <th className="py-2 pr-3">Recipient (Masked)</th>
                  <th className="py-2 pr-3">Template</th>
                  <th className="py-2 pr-3">Message Body</th>
                  <th className="py-2 pr-3">Provider Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-uzhavan-border">
                {smsLogs.map((m) => (
                  <tr key={m.id} className="align-top">
                    <td className="py-2.5 pr-3 mono-id font-semibold whitespace-nowrap">{m.message_code}</td>
                    <td className="py-2.5 pr-3 font-mono whitespace-nowrap">{m.recipient_phone_masked}</td>
                    <td className="py-2.5 pr-3 whitespace-nowrap">{m.template_key}</td>
                    <td className="py-2.5 pr-3 max-w-[320px] break-words">{m.message_body}</td>
                    <td className="py-2.5 pr-3 whitespace-nowrap">
                      <span
                        className={`inline-block rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                          STATUS_BADGES[m.delivery_status] || 'bg-slate-100 text-slate-700'
                        }`}
                      >
                        {m.delivery_status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
        </div>
      ) : (
        <section className="card space-y-3">
          <h2 className="text-sm font-semibold text-uzhavan-text flex items-center gap-2">
            <Users className="h-4 w-4 text-uzhavan-primary" />
            <span>Local Support Network Directory (Verification Management)</span>
          </h2>
          <div className="divide-y divide-uzhavan-border text-xs">
            {(contactsBundle?.local_contacts || []).map((c) => (
              <div key={c.id} className="py-3 flex flex-wrap items-center justify-between gap-2">
                <div>
                  <div className="font-semibold text-uzhavan-text">
                    {c.name} • <span className="text-uzhavan-primary">{c.service_label_en}</span>
                  </div>
                  <div className="text-[11px] text-uzhavan-muted">
                    {c.village}, {c.district} • <span className="font-mono">{c.phone}</span>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <span className="rounded-full bg-uzhavan-surface-low border border-uzhavan-border px-2.5 py-0.5 text-[11px] font-semibold capitalize">
                    {c.verification_status}
                  </span>
                  {c.verification_status !== 'verified' && (
                    <button
                      type="button"
                      onClick={() => handleVerifyLocal(c.id, 'verified')}
                      className="btn-primary py-1 px-2.5 text-[11px] min-h-[30px]"
                    >
                      Verify Contact
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
