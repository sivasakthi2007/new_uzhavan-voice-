import React, { useState } from 'react';
import {
  Mic,
  MicOff,
  Volume2,
  VolumeX,
  Send,
  X,
  Sliders,
  RotateCcw,
  CheckCircle2,
  XCircle,
  AlertTriangle,
  RefreshCw,
  History,
  Globe,
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { useGlobalVoice } from '../../context/GlobalVoiceContext';
import BrandLogo from '../common/BrandLogo';
import VoiceSettingsPanel from './VoiceSettingsPanel';

const QUICK_COMMANDS = [
  { ta: 'My Farm', en: 'My Farm', cmd: 'My Farm open pannu' },
  { ta: 'Buy / Sell', en: 'Buy / Sell', cmd: 'Buy Sell page-ku po' },
  { ta: 'Orders', en: 'Orders', cmd: 'En order status enna?' },
  { ta: 'Payments', en: 'Payments', cmd: 'Payment details kaattu' },
  { ta: 'Market Info', en: 'Market Info', cmd: 'Market price enna?' },
  { ta: 'FPO Support', en: 'FPO Support', cmd: 'FPO support open pannu' },
  { ta: 'Expert Support', en: 'Expert Support', cmd: 'Expert support open pannu' },
];

export default function GlobalJarvisWidget() {
  const { user, lang } = useAuth();
  const voice = useGlobalVoice();
  const [showSettings, setShowSettings] = useState(false);
  const [showHistory, setShowHistory] = useState(true);

  if (!user || !voice) return null;

  const isTa = lang === 'ta';
  const speechLangMode = voice.settings.speechLangMode || (isTa ? 'ta' : 'en');
  const isListening =
    voice.micActive &&
    ['listening', 'speech_detected', 'waiting_finish', 'listening_again'].includes(voice.status);
  const isProcessing = ['auto_sending', 'understanding', 'executing', 'requesting_permission'].includes(
    voice.status
  );
  const isSpeaking = voice.status === 'speaking';
  const isMuted = !voice.settings.voiceOutputEnabled;
  const isError = voice.status === 'error';

  const statusText = (() => {
    if (isListening) return isTa ? 'Listening... (பேசுங்கள்...)' : 'Listening... (Pesunga...)';
    if (voice.status === 'understanding')
      return isTa ? 'உங்கள் குரலைப் புரிந்துகொள்கிறேன்...' : 'Understanding your request...';
    if (isProcessing)
      return isTa ? 'உங்கள் கோரிக்கையைச் சரிபார்க்கிறேன்...' : 'Processing your request...';
    if (isSpeaking) return isTa ? 'பதில் கூறுகிறது...' : 'Speaking response...';
    if (voice.status === 'waiting_confirmation')
      return isTa ? 'உறுதிப்படுத்தவும்...' : 'Waiting for confirmation...';
    if (isError) return isTa ? 'சிக்கல் — மீண்டும் முயற்சிக்கவும்' : 'Error — Tap to retry';
    if (isMuted) return isTa ? 'ஒலி முடக்கம் (Muted)' : 'Muted (Voice Reply Off)';
    return isTa ? 'பேசத் தட்டவும் (Tap to Speak)' : 'Tap to Speak';
  })();

  // Real audio-driven waveform heights (12 bars) when listening/speaking; calm flat bars when idle
  const level = Math.max(8, voice.audioMetrics?.inputLevel || 0);
  const barMultipliers = [0.35, 0.55, 0.8, 1.0, 0.7, 0.9, 0.65, 0.95, 0.75, 0.5, 0.85, 0.4];

  const handleLanguageCycle = () => {
    const order = ['ta', 'tanglish', 'en'];
    const next = order[(order.indexOf(speechLangMode) + 1) % order.length];
    voice.updateSettings({ speechLangMode: next });
  };

  return (
    <>
      {/* Floating Kural AI Microphone Button (Bottom-Right) */}
      <div className="fixed bottom-20 right-4 md:bottom-6 md:right-6 z-40">
        <button
          type="button"
          data-testid="global-jarvis-fab"
          onClick={() => voice.setPanelOpen((v) => !v)}
          aria-label="Kural AI Voice Assistant"
          className={`group inline-flex items-center gap-2 rounded-full px-4 py-3 text-sm font-semibold shadow-lg border transition-all min-h-[50px] ${
            isListening
              ? 'bg-emerald-600 text-white border-emerald-400 ring-4 ring-emerald-200'
              : isError
              ? 'bg-rose-600 text-white border-rose-400'
              : 'bg-gradient-to-r from-emerald-700 to-emerald-600 text-white border-emerald-500 hover:from-emerald-800 hover:to-emerald-700'
          }`}
        >
          <span className="flex h-7 w-7 items-center justify-center rounded-full bg-white/20">
            <Mic className="h-4 w-4 shrink-0" />
          </span>
          <span className="hidden sm:inline">Kural AI</span>
        </button>
      </div>

      {/* Compact Floating Kural AI Panel (Desktop 360-410px bottom-right, Mobile bottom-sheet) */}
      {voice.panelOpen && (
        <aside
          data-testid="global-jarvis-panel"
          aria-label="Kural AI Assistant Panel"
          className="fixed bottom-0 left-0 right-0 sm:bottom-20 sm:left-auto sm:right-6 sm:w-[400px] z-50 rounded-t-3xl sm:rounded-2xl border border-emerald-200 bg-white shadow-2xl flex flex-col max-h-[82vh] sm:max-h-[78vh] overflow-hidden"
        >
          {/* Header */}
          <div className="flex items-center justify-between gap-2 border-b border-emerald-100 px-3.5 py-2.5 bg-gradient-to-r from-white via-emerald-50/70 to-emerald-50">
            <div className="flex items-center gap-2 min-w-0">
              <BrandLogo size={26} />
              <div className="min-w-0">
                <div className="flex items-center gap-1.5">
                  <span className="text-sm font-bold text-uzhavan-text">Kural AI</span>
                  <button
                    type="button"
                    onClick={voice.toggleVoiceMode}
                    className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                      voice.voiceModeEnabled
                        ? 'bg-emerald-100 text-emerald-800 border border-emerald-300'
                        : 'bg-slate-100 text-slate-600 border border-slate-200'
                    }`}
                  >
                    <span
                      className={`h-1.5 w-1.5 rounded-full ${
                        voice.voiceModeEnabled ? 'bg-emerald-600' : 'bg-slate-400'
                      }`}
                    />
                    <span>{voice.voiceModeEnabled ? 'Voice Mode ON' : 'Standby'}</span>
                  </button>
                </div>
                <div className="text-[10px] text-uzhavan-muted truncate">
                  {isTa ? 'உங்கள் தமிழ் குரல் உதவியாளர்' : 'Your Tamil-first Voice Assistant'}
                </div>
              </div>
            </div>

            <div className="flex items-center gap-1 shrink-0">
              <button
                type="button"
                onClick={() => setShowSettings((s) => !s)}
                aria-label="Voice Settings"
                className="rounded-lg p-1.5 text-uzhavan-muted-strong hover:bg-emerald-100/60 min-h-[34px] min-w-[34px] flex items-center justify-center"
              >
                <Sliders className="h-4 w-4" />
              </button>
              <button
                type="button"
                data-testid="kural-ai-close"
                onClick={() => voice.setPanelOpen(false)}
                aria-label="Close Kural AI"
                className="rounded-lg p-1.5 text-uzhavan-muted-strong hover:bg-emerald-100/60 min-h-[34px] min-w-[34px] flex items-center justify-center"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
          </div>

          {/* Main Voice Orb & Waveform Area */}
          <div className="bg-gradient-to-b from-emerald-50/70 to-white px-4 py-3 border-b border-emerald-100 flex flex-col items-center gap-2">
            <div className="flex items-center gap-4 w-full justify-center">
              <button
                type="button"
                data-testid="kural-ai-mic-orb"
                onClick={() => (isListening ? voice.stopListening() : voice.startListening())}
                aria-label={isListening ? 'Stop Listening' : 'Tap to Speak'}
                className={`relative flex h-16 w-16 items-center justify-center rounded-full shadow-lg transition-all ${
                  isListening
                    ? 'bg-emerald-500 text-white ring-8 ring-emerald-200 scale-105'
                    : isProcessing
                    ? 'bg-sky-600 text-white ring-4 ring-sky-200'
                    : isSpeaking
                    ? 'bg-indigo-600 text-white ring-4 ring-indigo-200'
                    : isError
                    ? 'bg-rose-600 text-white ring-4 ring-rose-200'
                    : isMuted
                    ? 'bg-slate-500 text-white'
                    : 'bg-gradient-to-br from-emerald-600 to-emerald-700 text-white hover:scale-105'
                }`}
              >
                {isMuted && !isListening ? (
                  <MicOff className="h-7 w-7" />
                ) : (
                  <Mic className="h-7 w-7" />
                )}
              </button>

              {/* Dynamic Audio Waveform */}
              <div className="flex items-center gap-1 h-12" aria-hidden="true">
                {barMultipliers.map((mult, idx) => {
                  const activeHeight = isListening
                    ? Math.max(18, Math.min(100, Math.round(level * mult * 1.4)))
                    : isSpeaking
                    ? Math.round(35 + mult * 45)
                    : 16;
                  return (
                    <span
                      key={idx}
                      className={`w-1 rounded-full transition-all duration-150 ${
                        isListening
                          ? 'bg-emerald-500'
                          : isSpeaking
                          ? 'bg-indigo-500 animate-pulse'
                          : isProcessing
                          ? 'bg-sky-500 animate-pulse'
                          : 'bg-emerald-200'
                      }`}
                      style={{ height: `${activeHeight}%` }}
                    />
                  );
                })}
              </div>
            </div>

            <div
              data-testid="jarvis-status-label"
              className="text-xs font-semibold text-emerald-900 text-center"
            >
              {statusText}
            </div>

            {(voice.interimTranscript || voice.recognizedText) && (
              <div className="w-full rounded-xl border border-emerald-200 bg-white px-3 py-1.5 text-xs text-uzhavan-text text-center shadow-sm">
                {voice.interimTranscript ? (
                  <em>{voice.interimTranscript}...</em>
                ) : (
                  <span>&ldquo;{voice.recognizedText}&rdquo;</span>
                )}
              </div>
            )}
          </div>

          {/* Scrollable Body */}
          <div className="flex-1 overflow-y-auto px-3.5 py-2.5 space-y-2.5 text-xs">
            {showSettings && (
              <VoiceSettingsPanel
                lang={lang}
                settings={voice.settings}
                onChange={voice.updateSettings}
                devices={voice.devices}
                actualAudioSettings={voice.actualAudioSettings}
                micPermission={voice.micPermission}
                onClearHistory={voice.clearHistory}
              />
            )}

            {/* Quick Commands */}
            <div className="flex flex-wrap gap-1.5">
              {QUICK_COMMANDS.map((q) => (
                <button
                  key={q.cmd}
                  type="button"
                  onClick={() => voice.sendCommand(q.cmd)}
                  className="rounded-full border border-emerald-200 bg-emerald-50/70 px-2.5 py-1 text-[11px] font-medium text-emerald-900 hover:bg-emerald-100 transition-colors"
                >
                  {isTa ? q.ta : q.en}
                </button>
              ))}
            </div>

            {/* Active Multi-Turn Form Draft Preview */}
            {voice.activeFormDraft && (
              <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-2.5 space-y-1">
                <div className="font-semibold text-emerald-900">
                  {isTa ? 'படிவ விவரங்கள் (Form Draft)' : 'Active Listing Form Draft'}
                </div>
                <div className="grid grid-cols-2 gap-1 text-[11px] text-emerald-800">
                  <div>Crop: <strong>{voice.activeFormDraft.crop_name || '—'}</strong></div>
                  <div>Qty: <strong>{voice.activeFormDraft.quantity_kg ? `${voice.activeFormDraft.quantity_kg} kg` : '—'}</strong></div>
                  <div>Date: <strong>{voice.activeFormDraft.expected_harvest_date || '—'}</strong></div>
                  <div>Location: <strong>{voice.activeFormDraft.harvest_location || '—'}</strong></div>
                </div>
              </div>
            )}

            {/* Category C Explicit Confirmation Controls */}
            {voice.pendingConfirmation && (
              <div className="flex items-center gap-2 rounded-xl border border-amber-200 bg-amber-50 p-2">
                <button
                  type="button"
                  onClick={() => voice.confirmPending(true)}
                  className="flex-1 inline-flex items-center justify-center gap-1 rounded-lg bg-emerald-700 text-white px-3 py-2 text-xs font-semibold min-h-[38px]"
                >
                  <CheckCircle2 className="h-4 w-4" />
                  <span>{isTa ? 'உறுதிப்படுத்து' : 'Confirm'}</span>
                </button>
                <button
                  type="button"
                  onClick={() => voice.confirmPending(false)}
                  className="inline-flex items-center justify-center gap-1 rounded-lg border border-slate-300 bg-white text-slate-700 px-3 py-2 text-xs font-semibold min-h-[38px]"
                >
                  <XCircle className="h-4 w-4" />
                  <span>{isTa ? 'ரத்து' : 'Cancel'}</span>
                </button>
              </div>
            )}

            {/* Conversation Bubbles */}
            {showHistory && voice.messages.length > 0 && (
              <div className="space-y-1.5">
                {voice.messages.slice(-6).map((m, i) => (
                  <div
                    key={i}
                    className={`rounded-2xl px-3 py-2 text-xs ${
                      m.role === 'user'
                        ? 'ml-8 bg-emerald-600 text-white'
                        : 'mr-4 border border-emerald-100 bg-emerald-50/60 text-uzhavan-text'
                    }`}
                  >
                    {m.text}
                  </div>
                ))}
              </div>
            )}

            {/* Error & Retry */}
            {voice.errorMsg && (
              <div className="rounded-xl bg-rose-50 border border-rose-200 px-3 py-2 text-[11px] text-rose-800 flex items-center justify-between gap-2">
                <span className="flex items-center gap-1.5">
                  <AlertTriangle className="h-3.5 w-3.5 shrink-0" />
                  <span>{voice.errorMsg}</span>
                </span>
                <button
                  type="button"
                  onClick={voice.cancelRequest}
                  className="inline-flex items-center gap-1 rounded-lg bg-white px-2 py-1 text-[10px] font-semibold text-rose-700 border border-rose-200 shrink-0"
                >
                  <RefreshCw className="h-3 w-3" />
                  <span>{isTa ? 'மீண்டும்' : 'Recover'}</span>
                </button>
              </div>
            )}
          </div>

          {/* Bottom Controls + Text Input */}
          <div className="border-t border-emerald-100 bg-emerald-50/40 px-3 py-2 space-y-2">
            <form
              onSubmit={(e) => {
                e.preventDefault();
                voice.sendCommand(voice.transcript);
              }}
              className="flex items-center gap-1.5"
            >
              <input
                type="text"
                value={voice.transcript}
                onChange={(e) => voice.setTranscript(e.target.value)}
                placeholder={isTa ? 'தமிழ் / Tanglish-ல் பேசவும் அல்லது தட்டச்சு செய்யவும்...' : 'Speak or type Tamil / Tanglish...'}
                aria-label="Kural AI command input"
                className="flex-1 rounded-xl border border-emerald-200 bg-white px-3 py-1.5 text-xs min-h-[38px]"
              />
              <button
                type="submit"
                aria-label="Send Kural AI command"
                className="inline-flex items-center justify-center rounded-xl bg-emerald-700 text-white px-3 py-1.5 min-h-[38px] hover:bg-emerald-800"
              >
                <Send className="h-4 w-4" />
              </button>
            </form>

            <div className="flex flex-wrap items-center justify-between gap-1 text-[11px]">
              <div className="flex items-center gap-1">
                <button
                  type="button"
                  onClick={handleLanguageCycle}
                  className="inline-flex items-center gap-1 rounded-lg border border-emerald-200 bg-white px-2 py-1 font-medium text-uzhavan-text min-h-[30px]"
                >
                  <Globe className="h-3 w-3 text-emerald-700" />
                  <span>{speechLangMode === 'ta' ? 'தமிழ்' : speechLangMode === 'tanglish' ? 'Tanglish' : 'English'}</span>
                </button>

                <button
                  type="button"
                  onClick={() =>
                    voice.updateSettings({
                      interactionMode:
                        voice.settings.interactionMode === 'continuous' ? 'push_to_talk' : 'continuous',
                    })
                  }
                  className={`rounded-lg border px-2 py-1 font-medium min-h-[30px] ${
                    voice.settings.interactionMode === 'continuous'
                      ? 'border-emerald-500 bg-emerald-100 text-emerald-900'
                      : 'border-emerald-200 bg-white text-uzhavan-text'
                  }`}
                >
                  {voice.settings.interactionMode === 'continuous' ? 'Continuous' : 'Push-to-Talk'}
                </button>
              </div>

              <div className="flex items-center gap-1">
                <button
                  type="button"
                  onClick={voice.stopSpeaking}
                  aria-label="Stop speaking"
                  className="rounded-lg border border-emerald-200 bg-white px-2 py-1 font-medium text-uzhavan-text min-h-[30px]"
                >
                  Stop
                </button>
                <button
                  type="button"
                  onClick={voice.cancelRequest}
                  aria-label="Cancel request"
                  className="rounded-lg border border-emerald-200 bg-white px-2 py-1 font-medium text-uzhavan-text min-h-[30px]"
                >
                  Cancel
                </button>
                <button
                  type="button"
                  onClick={voice.repeatLastResponse}
                  aria-label="Repeat response"
                  className="inline-flex items-center gap-1 rounded-lg border border-emerald-200 bg-white px-2 py-1 font-medium text-uzhavan-text min-h-[30px]"
                >
                  <RotateCcw className="h-3 w-3" />
                </button>
                <button
                  type="button"
                  onClick={() =>
                    voice.updateSettings({ voiceOutputEnabled: !voice.settings.voiceOutputEnabled })
                  }
                  aria-label="Toggle Mute"
                  className="inline-flex items-center justify-center rounded-lg border border-emerald-200 bg-white px-2 py-1 min-h-[30px]"
                >
                  {voice.settings.voiceOutputEnabled ? (
                    <Volume2 className="h-3.5 w-3.5 text-emerald-700" />
                  ) : (
                    <VolumeX className="h-3.5 w-3.5 text-slate-400" />
                  )}
                </button>
                <button
                  type="button"
                  onClick={() => setShowHistory((h) => !h)}
                  aria-label="Toggle History"
                  className="inline-flex items-center justify-center rounded-lg border border-emerald-200 bg-white px-2 py-1 min-h-[30px]"
                >
                  <History className="h-3.5 w-3.5 text-emerald-700" />
                </button>
              </div>
            </div>
          </div>
        </aside>
      )}
    </>
  );
}
