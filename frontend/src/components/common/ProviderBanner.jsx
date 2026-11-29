import React from 'react';

export default function ProviderBanner({ health, voiceCaps }) {
  if (!health && !voiceCaps) return null;

  const isLiveNlp = health?.live_nlp_configured;
  const isLiveAsr = voiceCaps?.asr?.remote_endpoint_active;
  const isLiveTts = voiceCaps?.tts?.remote_endpoint_active;

  return (
    <div className="rounded-lg border border-uzhavan-border bg-white px-3.5 py-2 text-xs text-uzhavan-muted flex flex-wrap items-center gap-x-4 gap-y-1">
      <span className="font-medium text-uzhavan-text">Runtime configuration:</span>
      <span>
        NLP:{' '}
        <span className="font-medium text-uzhavan-text">
          {isLiveNlp ? `${health.nlp_model} (${health.nlp_provider})` : 'Demo Rule Fallback'}
        </span>
      </span>
      {voiceCaps && (
        <>
          <span>
            ASR:{' '}
            <span className="font-medium text-uzhavan-text">
              {isLiveAsr ? voiceCaps.asr.candidate_model : 'Browser Speech Fallback'}
            </span>
          </span>
          <span>
            TTS:{' '}
            <span className="font-medium text-uzhavan-text">
              {isLiveTts ? voiceCaps.tts.candidate_model : 'Browser SpeechSynthesis'}
            </span>
          </span>
        </>
      )}
    </div>
  );
}
