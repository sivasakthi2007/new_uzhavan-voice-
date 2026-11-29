import React, { useEffect, useState } from 'react';
import {
  PhoneCall,
  PhoneOff,
  PhoneMissed,
  Volume2,
  VolumeX,
  Delete,
  Send,
  ShieldAlert,
  Radio,
  History,
  CheckCircle2,
} from 'lucide-react';
import { api } from '../../services/api';
import { useAuth } from '../../context/AuthContext';

const KEYPAD_ROWS = [
  [
    { key: '1', sub: 'Farm' },
    { key: '2', sub: 'Buy' },
    { key: '3', sub: 'Sell' },
  ],
  [
    { key: '4', sub: 'PreBook' },
    { key: '5', sub: 'Orders' },
    { key: '6', sub: 'Pay' },
  ],
  [
    { key: '7', sub: 'Market' },
    { key: '8', sub: 'FPO' },
    { key: '9', sub: 'Expert' },
  ],
  [
    { key: '*', sub: 'Back' },
    { key: '0', sub: 'Repeat' },
    { key: '#', sub: 'Confirm' },
  ],
];

const MULTI_DIGIT_STEPS = new Set(['enter_pin', 'enter_bags']);

/**
 * Interactive Button Phone Tamil Voice IVR Simulator wired directly to backend IVR state machine.
 */
export default function ButtonPhoneSimulator({ defaultPhone = '' }) {
  const { user, lang } = useAuth();
  const [config, setConfig] = useState(null);
  const [presets, setPresets] = useState([]);
  const [callerPhone, setCallerPhone] = useState(defaultPhone || '9876543210');
  const [session, setSession] = useState(null);
  const [digitBuffer, setDigitBuffer] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [missedCallNotice, setMissedCallNotice] = useState('');
  const [audioEnabled, setAudioEnabled] = useState(false);

  useEffect(() => {
    api.getTelephonyConfig().then(setConfig).catch(() => {});
    api
      .getDemoIvrCallers()
      .then((res) => {
        const list = res?.presets || [];
        setPresets(list);
        if (!defaultPhone && user?.phone) {
          setCallerPhone(user.phone);
        } else if (!defaultPhone && list.length > 0) {
          setCallerPhone(list[0].phone);
        }
      })
      .catch(() => {});
  }, [defaultPhone, user?.phone]);

  const speakPrompt = (text) => {
    if (!audioEnabled || !text || typeof window === 'undefined' || !window.speechSynthesis) return;
    try {
      window.speechSynthesis.cancel();
      const utter = new SpeechSynthesisUtterance(text);
      utter.lang = 'ta-IN';
      utter.rate = 0.95;
      window.speechSynthesis.speak(utter);
    } catch {
      // Browser TTS fallback is optional
    }
  };

  const handleStartCall = async () => {
    setBusy(true);
    setError('');
    setMissedCallNotice('');
    setDigitBuffer('');
    try {
      const res = await api.startIvrCall({
        caller_phone: callerPhone,
        channel_mode: 'simulator',
        language: lang === 'en' ? 'en' : 'ta',
      });
      setSession(res);
      speakPrompt(res.prompt_ta || res.prompt_en);
    } catch (e) {
      setError(e.message || 'Unable to connect simulated IVR call.');
    } finally {
      setBusy(false);
    }
  };

  const handleEndCall = async () => {
    if (!session || session.session_status !== 'active') return;
    setBusy(true);
    setError('');
    try {
      if (typeof window !== 'undefined' && window.speechSynthesis) {
        window.speechSynthesis.cancel();
      }
      const res = await api.endIvrCall({ session_code: session.session_code, reason: 'caller_hangup' });
      setSession(res);
      setDigitBuffer('');
    } catch (e) {
      setError(e.message || 'Failed to disconnect call.');
    } finally {
      setBusy(false);
    }
  };

  const submitDigitInput = async (val) => {
    if (!session || session.session_status !== 'active' || !val) return;
    setBusy(true);
    setError('');
    try {
      const res = await api.sendIvrInput({
        session_code: session.session_code,
        digit: String(val),
      });
      setSession(res);
      setDigitBuffer('');
      speakPrompt(res.prompt_ta || res.prompt_en);
    } catch (e) {
      setError(e.message || 'IVR step failed.');
    } finally {
      setBusy(false);
    }
  };

  const handleKeyPress = (k) => {
    if (!session || session.session_status !== 'active' || busy) return;
    const isMultiDigit = MULTI_DIGIT_STEPS.has(session.current_step);
    if (isMultiDigit && k !== '*' && k !== '#') {
      setDigitBuffer((prev) => (prev.length < 6 ? prev + k : prev));
      return;
    }
    if (k === '#' && digitBuffer) {
      submitDigitInput(digitBuffer);
      return;
    }
    if (k === '*' && digitBuffer) {
      setDigitBuffer('');
      return;
    }
    submitDigitInput(k);
  };

  const handleMissedCall = async () => {
    setBusy(true);
    setError('');
    setMissedCallNotice('');
    try {
      const res = await api.triggerMissedCall({
        caller_phone: callerPhone,
        provider_name: 'simulator_local',
        notes: 'Triggered from Web Button Phone Simulator Missed-Call button.',
      });
      const cb = res?.callback;
      setMissedCallNotice(
        res?.status === 'duplicate_ignored'
          ? lang === 'ta'
            ? `ஏற்கனவே மிஸ்டு கால் வரிசையில் உள்ளது (${cb?.request_code || ''})`
            : `Open missed-call already queued (${cb?.request_code || ''})`
          : lang === 'ta'
          ? `மிஸ்டு கால் பதிவானது (${cb?.request_code || ''})! FPO திரும்ப அழைப்பு வரிசையில் சேர்க்கப்பட்டது.`
          : `Missed call logged (${cb?.request_code || ''})! Queued for FPO callback & SMS ack.`
      );
    } catch (e) {
      setError(e.message || 'Missed-call simulation failed.');
    } finally {
      setBusy(false);
    }
  };

  const isCallActive = session?.session_status === 'active';
  const isMultiDigitStep = MULTI_DIGIT_STEPS.has(session?.current_step);

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
      {/* Left: Feature Phone Handset */}
      <div className="lg:col-span-5 flex flex-col items-center">
        <div className="w-full max-w-[340px] rounded-[28px] border-2 border-slate-700 bg-slate-900 p-4 text-slate-100 shadow-lg space-y-3">
          {/* Handset Speaker & Simulator Badge */}
          <div className="flex items-center justify-between text-[11px] text-slate-300">
            <span className="inline-flex items-center gap-1.5 font-semibold text-emerald-300">
              <Radio className="h-3.5 w-3.5" />
              <span>{config?.telephony_mode || 'SIMULATOR_MODE'}</span>
            </span>
            <button
              type="button"
              onClick={() => setAudioEnabled((a) => !a)}
              className="inline-flex items-center gap-1 rounded-full border border-slate-700 bg-slate-800 px-2.5 py-1 text-[11px] font-medium hover:bg-slate-700"
              title="Optional Browser SpeechSynthesis TTS Fallback"
            >
              {audioEnabled ? <Volume2 className="h-3.5 w-3.5 text-emerald-300" /> : <VolumeX className="h-3.5 w-3.5" />}
              <span>{audioEnabled ? 'TTS On (Browser)' : 'Audio Muted'}</span>
            </button>
          </div>

          {/* Feature Phone LCD Screen */}
          <div className="rounded-xl border border-emerald-900/60 bg-emerald-950/90 p-3 min-h-[195px] flex flex-col justify-between space-y-2">
            <div className="flex items-center justify-between text-[11px] text-emerald-300 border-b border-emerald-800/60 pb-1.5">
              <span className="font-mono font-semibold truncate">
                {config?.helpline_number || '+91-4362-200360'}
              </span>
              <span className="font-semibold">
                {isCallActive ? 'LIVE CALL' : session ? 'ENDED' : 'STANDBY'}
              </span>
            </div>

            {session ? (
              <div className="space-y-2 flex-1">
                <div className="flex flex-wrap items-center justify-between gap-1 text-[11px]">
                  <span className="text-emerald-200 font-semibold truncate">
                    {session.caller_tamil_name || session.caller_name}
                  </span>
                  <span className="rounded bg-emerald-800/80 px-1.5 py-0.5 text-[10px] font-mono text-emerald-100">
                    {session.current_menu}:{session.current_step}
                  </span>
                </div>

                <p
                  className="text-xs leading-relaxed text-white font-medium break-words"
                  data-testid="ivr-prompt-ta"
                >
                  {session.prompt_ta}
                </p>
                {session.prompt_en && (
                  <p className="text-[11px] leading-snug text-emerald-200/90 break-words">
                    {session.prompt_en}
                  </p>
                )}
              </div>
            ) : (
              <div className="flex-1 flex flex-col justify-center items-center text-center px-2 py-4 space-y-1">
                <div className="text-sm font-semibold text-white">UZHAVAN360 Voice IVR</div>
                <div className="text-xs text-emerald-200">
                  {lang === 'ta'
                    ? 'பட்டன் போன் அழைப்பைத் தொடங்க பச்சை அழைப்பு பொத்தானை அழுத்தவும்.'
                    : 'Select caller number below and press the green Call button.'}
                </div>
                <div className="text-[11px] text-emerald-300/90 pt-1">
                  Missed Call: {config?.missed_call_number || '+91-4362-200361'}
                </div>
              </div>
            )}

            {/* Multi-digit buffer bar when entering PIN or bags */}
            {isCallActive && isMultiDigitStep && (
              <div className="flex items-center gap-1.5 bg-slate-900/90 rounded-lg px-2 py-1.5 border border-emerald-700">
                <input
                  type="text"
                  value={digitBuffer}
                  onChange={(e) => setDigitBuffer(e.target.value.replace(/\D/g, '').slice(0, 6))}
                  placeholder={session.current_step === 'enter_pin' ? 'PIN (1234)' : 'Qty (e.g. 50)'}
                  className="bg-transparent text-sm font-mono text-white w-full focus:outline-none"
                  aria-label="Keypad numeric buffer"
                />
                <button
                  type="button"
                  onClick={() => setDigitBuffer((b) => b.slice(0, -1))}
                  className="p-1 text-slate-300 hover:text-white"
                  aria-label="Backspace digit"
                >
                  <Delete className="h-4 w-4" />
                </button>
                <button
                  type="button"
                  onClick={() => submitDigitInput(digitBuffer)}
                  disabled={!digitBuffer || busy}
                  className="inline-flex items-center gap-1 rounded bg-emerald-600 hover:bg-emerald-500 px-2.5 py-1 text-xs font-semibold text-white disabled:opacity-40"
                >
                  <Send className="h-3 w-3" />
                  <span>OK</span>
                </button>
              </div>
            )}
          </div>

          {/* Primary Call / Missed Call / Hangup Row */}
          <div className="grid grid-cols-3 gap-2">
            <button
              type="button"
              onClick={handleStartCall}
              disabled={busy || isCallActive}
              className="flex items-center justify-center gap-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 py-2.5 text-xs font-bold text-white disabled:opacity-40 min-h-[42px]"
            >
              <PhoneCall className="h-4 w-4 shrink-0" />
              <span>{lang === 'ta' ? 'அழை' : 'Call'}</span>
            </button>

            <button
              type="button"
              onClick={handleMissedCall}
              disabled={busy}
              className="flex items-center justify-center gap-1 rounded-xl bg-amber-600 hover:bg-amber-500 py-2.5 text-xs font-bold text-white disabled:opacity-40 min-h-[42px]"
              title="Simulate missed call to UZHAVAN360 missed-call number"
            >
              <PhoneMissed className="h-4 w-4 shrink-0" />
              <span>{lang === 'ta' ? 'மிஸ்டு கால்' : 'Missed'}</span>
            </button>

            <button
              type="button"
              onClick={handleEndCall}
              disabled={busy || !isCallActive}
              className="flex items-center justify-center gap-1.5 rounded-xl bg-rose-600 hover:bg-rose-500 py-2.5 text-xs font-bold text-white disabled:opacity-40 min-h-[42px]"
            >
              <PhoneOff className="h-4 w-4 shrink-0" />
              <span>{lang === 'ta' ? 'துண்டி' : 'End'}</span>
            </button>
          </div>

          {/* Tactile 3x4 DTMF Keypad */}
          <div className="grid grid-cols-3 gap-2 pt-1" role="group" aria-label="Button phone DTMF keypad">
            {KEYPAD_ROWS.flat().map((btn) => (
              <button
                key={btn.key}
                type="button"
                onClick={() => handleKeyPress(btn.key)}
                disabled={!isCallActive || busy}
                data-testid={`dtmf-key-${btn.key}`}
                className="flex flex-col items-center justify-center rounded-xl bg-slate-800 hover:bg-slate-700 active:bg-emerald-700 border border-slate-700 py-2.5 text-white disabled:opacity-45 transition-colors min-h-[50px]"
              >
                <span className="text-base font-bold leading-none">{btn.key}</span>
                <span className="text-[10px] text-slate-300 mt-1 leading-none">{btn.sub}</span>
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Right: Caller Controls, Menu Guide & Real-Time Turn History */}
      <div className="lg:col-span-7 space-y-4 min-w-0">
        {/* Caller Identity & Phone Selector */}
        <section className="card space-y-3">
          <h2 className="text-sm font-semibold text-uzhavan-text">
            {lang === 'ta' ? 'அழைப்பாளர் தொலைபேசி எண் (Caller Identity)' : 'Caller Phone Selection'}
          </h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
            <div>
              <label className="text-xs font-medium text-uzhavan-muted-strong block mb-1">
                {lang === 'ta' ? 'மாதிரி அழைப்பாளர்' : 'Demo Caller Preset'}
              </label>
              <select
                value={presets.some((p) => p.phone === callerPhone) ? callerPhone : '__custom__'}
                onChange={(e) => {
                  if (e.target.value !== '__custom__') setCallerPhone(e.target.value);
                }}
                disabled={isCallActive}
                className="input-field min-h-[42px]"
              >
                {presets.map((p) => (
                  <option key={p.phone} value={p.phone}>
                    {lang === 'ta' ? p.label_ta : p.label} ({p.phone})
                  </option>
                ))}
                <option value="__custom__">{lang === 'ta' ? 'தனிப்பட்ட எண்' : 'Custom Number'}</option>
              </select>
            </div>
            <div>
              <label className="text-xs font-medium text-uzhavan-muted-strong block mb-1">
                {lang === 'ta' ? 'தொலைபேசி எண்' : 'Dialing From Phone'}
              </label>
              <input
                type="text"
                value={callerPhone}
                onChange={(e) => setCallerPhone(e.target.value)}
                disabled={isCallActive}
                placeholder="9876543210"
                className="input-field font-mono min-h-[42px]"
              />
            </div>
          </div>

          <div className="rounded-lg bg-uzhavan-surface-low border border-uzhavan-border px-3 py-2 text-xs text-uzhavan-muted-strong flex flex-wrap items-center justify-between gap-2">
            <span>
              {lang === 'ta'
                ? 'டெமோ IVR பாதுகாப்பு PIN: 1234 (கட்டண/விற்பனை உறுதிப்படுத்தலுக்கு மட்டும்; UPI PIN கேட்கப்படாது).'
                : 'Demo IVR Security PIN: 1234 (required for Payments/Confirmations; never asks UPI PIN or OTP).'}
            </span>
            <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-uzhavan-primary">
              <ShieldAlert className="h-3.5 w-3.5" />
              <span>PIN Protected</span>
            </span>
          </div>

          {error && (
            <div className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700 font-medium">
              {error}
            </div>
          )}

          {missedCallNotice && (
            <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs text-emerald-800 font-medium flex items-center gap-2">
              <CheckCircle2 className="h-4 w-4 text-emerald-600 shrink-0" />
              <span>{missedCallNotice}</span>
            </div>
          )}
        </section>

        {/* Single-Digit Menu Reference */}
        <section className="card space-y-2.5">
          <h3 className="text-sm font-semibold text-uzhavan-text">
            {lang === 'ta' ? 'ஒற்றை-இலக்க IVR மெனு வழிகாட்டி' : 'Single-Digit DTMF Menu Map'}
          </h3>
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-2 text-xs">
            {(session?.menu_options?.length ? session.menu_options : [
              { key: '1', label_ta: 'என் நிலம் & பயிர்', label_en: 'My Farm & Crops' },
              { key: '2', label_ta: 'விளைபொருள் வாங்க', label_en: 'Buy Produce' },
              { key: '3', label_ta: 'விளைபொருள் விற்க', label_en: 'Sell Produce' },
              { key: '4', label_ta: 'முன்பதிவு & தேவை', label_en: 'Pre-Bookings' },
              { key: '5', label_ta: 'ஆர்டர் & போக்குவரத்து', label_en: 'Orders & Delivery' },
              { key: '6', label_ta: 'கட்டண விவரம்', label_en: 'Payments (PIN)' },
              { key: '7', label_ta: 'சந்தை விலை', label_en: 'Market Prices' },
              { key: '8', label_ta: 'FPO உதவி / தொடர்பு', label_en: 'FPO & Callback' },
              { key: '9', label_ta: 'நிபுணர் உதவி', label_en: 'Expert Support' },
              { key: '0', label_ta: 'மீண்டும் கேட்க', label_en: 'Repeat Menu' },
              { key: '*', label_ta: 'பின் செல்ல', label_en: 'Go Back' },
              { key: '#', label_ta: 'உறுதிப்படுத்துக', label_en: 'Confirm' },
            ]).map((opt) => (
              <div
                key={opt.key}
                className="rounded-lg border border-uzhavan-border bg-uzhavan-surface-low px-2.5 py-2 flex items-center gap-2"
              >
                <span className="h-6 w-6 rounded bg-uzhavan-primary-container text-uzhavan-primary font-bold flex items-center justify-center shrink-0">
                  {opt.key}
                </span>
                <span className="truncate font-medium text-uzhavan-text">
                  {lang === 'ta' ? opt.label_ta : opt.label_en}
                </span>
              </div>
            ))}
          </div>
        </section>

        {/* Session Turn Audit Log */}
        <section className="card space-y-2.5">
          <div className="flex items-center justify-between gap-2">
            <h3 className="text-sm font-semibold text-uzhavan-text flex items-center gap-1.5">
              <History className="h-4 w-4 text-uzhavan-primary" />
              <span>{lang === 'ta' ? 'அழைப்பு செயல் பதிவு (Live Session Log)' : 'Live Call Session History'}</span>
            </h3>
            {session && (
              <span className="mono-id text-uzhavan-muted">{session.session_code}</span>
            )}
          </div>

          {!session?.history?.length ? (
            <p className="text-xs text-uzhavan-muted">
              {lang === 'ta'
                ? 'அழைப்பைத் தொடங்கியவுடன் ஒவ்வொரு விசை அழுத்தமும் தரவுத்தளச் செயலும் இங்கு தோன்றும்.'
                : 'Start a call to view real-time DTMF inputs and database actions.'}
            </p>
          ) : (
            <div className="space-y-2 max-h-[260px] overflow-y-auto pr-1">
              {session.history.map((h) => (
                <div
                  key={h.turn_number}
                  className="rounded-lg border border-uzhavan-border bg-uzhavan-surface-low px-3 py-2 text-xs space-y-1"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-semibold text-uzhavan-primary">
                      Turn {h.turn_number} • {h.action_taken}
                    </span>
                    <div className="flex items-center gap-1.5">
                      {h.dtmf_input && (
                        <span className="rounded bg-slate-800 text-white px-1.5 py-0.5 font-mono text-[11px]">
                          Key: {h.dtmf_input}
                        </span>
                      )}
                      {h.linked_entity_type && (
                        <span className="rounded bg-uzhavan-primary-container text-uzhavan-primary px-1.5 py-0.5 font-semibold text-[11px]">
                          {h.linked_entity_type} #{h.linked_entity_id}
                        </span>
                      )}
                    </div>
                  </div>
                  <div className="text-uzhavan-text">{h.prompt_ta}</div>
                </div>
              ))}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
