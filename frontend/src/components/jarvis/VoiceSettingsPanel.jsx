import React from 'react';
import { Shield, Sliders, Mic, Volume2, Trash2 } from 'lucide-react';
import { AUDIO_PROFILES } from '../../utils/audioPipeline';

/**
 * Unified Voice Settings & Processing Transparency Panel (Phase 16).
 * Reports actual browser WebRTC constraint status without fabricating wake-word or noise claims.
 */
export default function VoiceSettingsPanel({
  lang,
  settings,
  onChange,
  devices,
  actualAudioSettings,
  micPermission,
  onClearHistory,
}) {
  const isTa = lang === 'ta';

  return (
    <div className="space-y-3 rounded-xl border border-uzhavan-border bg-uzhavan-surface-low p-3 text-xs">
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-1.5 font-semibold text-uzhavan-text">
          <Sliders className="h-3.5 w-3.5 text-uzhavan-primary" />
          <span>{isTa ? 'குரல் & ஒலி அமைப்புகள்' : 'Voice & Audio Settings'}</span>
        </div>
        <button
          type="button"
          onClick={onClearHistory}
          className="inline-flex items-center gap-1 rounded border border-uzhavan-border bg-white px-2 py-1 text-[11px] text-uzhavan-muted-strong hover:text-uzhavan-danger-text"
        >
          <Trash2 className="h-3 w-3" />
          <span>{isTa ? 'வரலாறு அழி' : 'Clear Session'}</span>
        </button>
      </div>

      {/* Interaction Mode */}
      <div className="grid grid-cols-2 gap-2">
        <button
          type="button"
          onClick={() => onChange({ interactionMode: 'push_to_talk' })}
          className={`rounded-lg border px-2.5 py-2 text-left font-medium min-h-[40px] ${
            settings.interactionMode === 'push_to_talk'
              ? 'border-uzhavan-primary bg-uzhavan-primary-container text-uzhavan-on-primary-container'
              : 'border-uzhavan-border bg-white text-uzhavan-text'
          }`}
        >
          {isTa ? 'அழுத்திப் பேசு (Push-to-Talk)' : 'Push-to-Talk'}
        </button>
        <button
          type="button"
          onClick={() => onChange({ interactionMode: 'continuous' })}
          className={`rounded-lg border px-2.5 py-2 text-left font-medium min-h-[40px] ${
            settings.interactionMode === 'continuous'
              ? 'border-uzhavan-primary bg-uzhavan-primary-container text-uzhavan-on-primary-container'
              : 'border-uzhavan-border bg-white text-uzhavan-text'
          }`}
        >
          {isTa ? 'தொடர் உரையாடல் (Continuous)' : 'Continuous Session'}
        </button>
      </div>

      {/* Environment Audio Profile */}
      <div>
        <label className="block font-medium text-uzhavan-muted-strong mb-1">
          {isTa ? 'சுற்றுப்புற ஒலி நிலை (Audio Profile)' : 'Environment Audio Profile'}
        </label>
        <select
          value={settings.audioProfile}
          onChange={(e) => onChange({ audioProfile: e.target.value })}
          className="w-full rounded-lg border border-uzhavan-border bg-white px-2.5 py-2 text-xs min-h-[40px]"
        >
          {Object.values(AUDIO_PROFILES).map((p) => (
            <option key={p.id} value={p.id}>
              {isTa ? p.labelTa : p.labelEn}
            </option>
          ))}
        </select>
      </div>

      {/* Microphone selection */}
      {devices.length > 0 && (
        <div>
          <label className="block font-medium text-uzhavan-muted-strong mb-1">
            {isTa ? 'மைக்ரோஃபோன் தேர்வு' : 'Microphone Device'}
          </label>
          <select
            value={settings.deviceId}
            onChange={(e) => onChange({ deviceId: e.target.value })}
            className="w-full rounded-lg border border-uzhavan-border bg-white px-2.5 py-2 text-xs min-h-[40px]"
          >
            <option value="">{isTa ? 'இயல்புநிலை மைக்' : 'System Default Mic'}</option>
            {devices.map((d) => (
              <option key={d.deviceId} value={d.deviceId}>
                {d.label}
              </option>
            ))}
          </select>
        </div>
      )}

      {/* Speech Output & Speed */}
      <div className="grid grid-cols-2 gap-2 items-center">
        <label className="flex items-center gap-2 rounded-lg border border-uzhavan-border bg-white px-2.5 py-2 min-h-[40px] cursor-pointer">
          <input
            type="checkbox"
            checked={settings.voiceOutputEnabled}
            onChange={(e) => onChange({ voiceOutputEnabled: e.target.checked })}
          />
          <Volume2 className="h-3.5 w-3.5 text-uzhavan-primary shrink-0" />
          <span>{isTa ? 'குரல் பதில்' : 'Voice Reply'}</span>
        </label>
        <div className="rounded-lg border border-uzhavan-border bg-white px-2.5 py-1.5">
          <div className="flex justify-between text-[11px] text-uzhavan-muted-strong">
            <span>{isTa ? 'வேகம்' : 'Speed'}</span>
            <span>{settings.speechRate}x</span>
          </div>
          <input
            type="range"
            min="0.75"
            max="1.25"
            step="0.05"
            value={settings.speechRate}
            onChange={(e) => onChange({ speechRate: Number(e.target.value) })}
            className="w-full accent-emerald-700"
          />
        </div>
      </div>

      {/* Auto-Submit Silence Threshold */}
      <div className="rounded-lg border border-uzhavan-border bg-white px-2.5 py-2">
        <div className="flex justify-between text-[11px] text-uzhavan-muted-strong mb-1">
          <span>{isTa ? 'தானியங்கி அனுப்பும் இடைவெளி (Silence)' : 'Auto-Submit Silence Threshold'}</span>
          <strong>{settings.silenceThresholdMs} ms</strong>
        </div>
        <input
          type="range"
          min="500"
          max="2000"
          step="100"
          aria-label="Auto-submit silence threshold"
          value={settings.silenceThresholdMs}
          onChange={(e) => onChange({ silenceThresholdMs: Number(e.target.value) })}
          className="w-full accent-emerald-700"
        />
      </div>

      {/* Honest Processing & Wake-Word Status */}
      <div className="rounded-lg border border-uzhavan-border bg-white p-2.5 space-y-1 text-[11px] text-uzhavan-muted-strong">
        <div className="flex items-center gap-1.5 font-semibold text-uzhavan-text">
          <Mic className="h-3 w-3 text-uzhavan-primary" />
          <span>{isTa ? 'உண்மையான ஒலி நிலை' : 'Actual Audio Processing Status'}</span>
        </div>
        <div>
          Mic Permission: <strong className="text-uzhavan-text">{micPermission}</strong> | Wake Word:{' '}
          <strong>Browser unsupported (Push-to-Talk / Explicit Session only)</strong>
        </div>
        <div>
          EC:{' '}
          <strong>
            {actualAudioSettings?.echoCancellation === null
              ? 'Not queried'
              : actualAudioSettings?.echoCancellation
              ? 'Active'
              : 'Off'}
          </strong>{' '}
          • NS:{' '}
          <strong>
            {actualAudioSettings?.noiseSuppression === null
              ? 'Not queried'
              : actualAudioSettings?.noiseSuppression
              ? 'Active'
              : 'Off'}
          </strong>{' '}
          • AGC:{' '}
          <strong>
            {actualAudioSettings?.autoGainControl === null
              ? 'Not queried'
              : actualAudioSettings?.autoGainControl
              ? 'Active'
              : 'Off'}
          </strong>
        </div>
        <div className="flex items-center gap-1 text-[10px] text-uzhavan-muted pt-0.5">
          <Shield className="h-3 w-3 shrink-0" />
          <span>
            {isTa
              ? 'ரகசியமாக ஒலிப்பதிவு செய்யப்படாது. UPI PIN/கடவுச்சொல் கேட்கப்படாது.'
              : 'No silent background listening. Raw voice audio is not stored permanently.'}
          </span>
        </div>
      </div>
    </div>
  );
}
