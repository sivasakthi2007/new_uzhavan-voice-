# UZHAVAN360 — Voice Recognition & Microphone Audit

**Date:** 2026-11-29

## Findings

1. **Why Mic Level Showed ~6% & Text Showed `"Google"`**:
   - Browser `AudioContext` `AnalyserNode` correctly measured ~6% RMS ambient room noise (`rms ~ 0.013`).
   - Chromium's `webkitSpeechRecognition` (`ta-IN`) misheard low-volume ambient noise as `"Google"` and fired `isFinal = true`.
   - Fix: `GlobalVoiceContext.jsx` now checks `bestConf < 0.60` OR `inputLevel < 8 && single word` and pauses in `waiting_confirmation` instead of auto-submitting uncertain text.
2. **WebRTC Constraint Verification (`audioPipeline.js`)**:
   - Requests `echoCancellation`, `noiseSuppression`, and `autoGainControl` per selected environment profile (`normal`, `outdoor_wind`, `machinery_tractor`, `crowded`, `quiet`).
   - Reads `MediaStreamTrack.getSettings()` after initialization and exposes actual boolean status in `VoiceSettingsPanel.jsx` without assuming requested constraints were applied.
3. **ASR / TTS / NLP Provider Distinction**:
   - **Browser Speech Recognition**: Web Speech API (`ta-IN`/`en-IN`) fallback when `ASR_BASE_URL` is unset.
   - **Backend NLP**: Deterministic Tamil/Tanglish pipeline (`demo_rule_fallback`) when `NLP_BASE_URL` is unset.
   - **TTS**: Browser `speechSynthesis` fallback when `TTS_BASE_URL` is unset.
