import React from 'react';
import { Mic, MicOff, Send, Volume2, VolumeX, AlertCircle } from 'lucide-react';

const STATE_STYLES = {
  Ready: 'bg-uzhavan-bg text-uzhavan-primary border-uzhavan-border',
  Listening: 'bg-uzhavan-leaf-soft text-uzhavan-primary border-uzhavan-primary/40',
  Processing: 'bg-uzhavan-bg text-uzhavan-text border-uzhavan-border',
  'Clarification required': 'bg-[#FDFBF2] text-uzhavan-text border-[#E7B84B]/60',
  'Response available': 'bg-uzhavan-leaf-soft text-uzhavan-primary border-uzhavan-leaf/40',
  'Offline / unable to connect': 'bg-uzhavan-danger-soft text-uzhavan-danger border-uzhavan-danger/30',
};

export default function VoiceRecorderBar({
  voiceState,
  capabilities,
  transcript,
  setTranscript,
  errorDetail,
  onStartListening,
  onStopListening,
  onStopSpeaking,
  onSubmit,
  submitting,
  lang,
}) {
  const isListening = voiceState === 'Listening';
  const isSpeaking =
    typeof window !== 'undefined' && 'speechSynthesis' in window && window.speechSynthesis.speaking;

  return (
    <div className="card space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <span
            className={`inline-flex items-center gap-2 rounded-md border px-2.5 py-1 text-xs font-medium ${
              STATE_STYLES[voiceState] || STATE_STYLES.Ready
            }`}
          >
            <span
              className={`h-2 w-2 rounded-full ${
                voiceState === 'Offline / unable to connect'
                  ? 'bg-uzhavan-danger'
                  : voiceState === 'Clarification required'
                  ? 'bg-uzhavan-yellow'
                  : 'bg-uzhavan-primary'
              }`}
            />
            {voiceState}
          </span>
          <span className="text-xs text-uzhavan-muted">
            {capabilities?.asr?.remote_endpoint_active
              ? capabilities.asr.candidate_model
              : 'Browser Speech Fallback'}
          </span>
        </div>

        {isSpeaking && (
          <button type="button" onClick={onStopSpeaking} className="btn-secondary py-1.5 px-3 text-xs min-h-[36px]">
            <VolumeX className="h-4 w-4" />
            Stop Voice
          </button>
        )}
      </div>

      {errorDetail && (
        <div className="flex items-start gap-2 rounded-lg border border-uzhavan-danger/30 bg-uzhavan-danger-soft p-3 text-xs text-uzhavan-danger">
          <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
          <span>{errorDetail}</span>
        </div>
      )}

      {/* Primary Mic Interaction + Editable Transcript */}
      <div className="flex flex-col sm:flex-row gap-3 items-stretch sm:items-end">
        <button
          type="button"
          onClick={isListening ? onStopListening : onStartListening}
          disabled={submitting}
          aria-label={isListening ? 'Stop voice recording' : 'Start Tamil voice input'}
          className={`flex items-center justify-center gap-2.5 rounded-lg px-5 py-3 text-sm font-medium transition-colors min-h-[48px] shrink-0 ${
            isListening
              ? 'bg-uzhavan-danger text-white hover:opacity-95'
              : 'bg-uzhavan-primary text-white hover:bg-uzhavan-primary-hover'
          }`}
        >
          {isListening ? <MicOff className="h-5 w-5" /> : <Mic className="h-5 w-5" />}
          <span>
            {isListening
              ? lang === 'ta'
                ? 'நிறுத்து'
                : 'Stop Mic'
              : lang === 'ta'
              ? 'தமிழில் பேசு'
              : 'Speak Tamil'}
          </span>
        </button>

        <div className="flex-1 min-w-0">
          <label className="block text-xs font-medium text-uzhavan-muted mb-1">
            {lang === 'ta'
              ? 'தமிழ் / Tanglish கேள்வி (தேவைப்பட்டால் திருத்தி அனுப்பலாம்)'
              : 'Tamil or Tanglish Query (review or edit before sending)'}
          </label>
          <textarea
            rows={2}
            value={transcript}
            onChange={(e) => setTranscript(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                if (transcript.trim() && !submitting) onSubmit();
              }
            }}
            placeholder={
              lang === 'ta'
                ? 'எ.கா: என் நெல் பயிர் மஞ்சளாக மாறுகிறது / En nel payir yellow ah maaruthu'
                : 'e.g., En nel payir yellow ah maaruthu.'
            }
            className="input-field resize-none"
          />
        </div>

        <button
          type="button"
          onClick={onSubmit}
          disabled={!transcript.trim() || submitting}
          className="btn-primary min-h-[48px] px-5 shrink-0"
        >
          <Send className="h-4 w-4" />
          <span>{submitting ? (lang === 'ta' ? 'அனுப்புகிறது...' : 'Sending...') : lang === 'ta' ? 'அனுப்பு' : 'Send'}</span>
        </button>
      </div>

      <p className="text-xs text-uzhavan-muted flex items-center gap-1.5">
        <Volume2 className="h-3.5 w-3.5 text-uzhavan-primary shrink-0" />
        <span>
          {capabilities?.tts?.remote_endpoint_active
            ? `Tamil voice output via ${capabilities.tts.candidate_model}`
            : 'Audio playback uses browser speech synthesis when available.'}
        </span>
      </p>
    </div>
  );
}
