# UZHAVAN360 — Kural AI Implementation Report

**Date:** 2026-11-29  
**Display Name:** Kural AI  
**Description:** Your Tamil-first UZHAVAN360 Voice Assistant  

---

## 1. Files Changed

- [GlobalJarvisWidget.jsx](file:///c:/Users/sivas/OneDrive/Desktop/uzhavan_upgraded/frontend/src/components/jarvis/GlobalJarvisWidget.jsx): Updated all user-facing branding, FAB label, panel header, welcome message, listening indicators, aria labels, and input placeholders to **Kural AI**; added farmer-friendly state labels (`Ready to listen`, `Listening... Pesunga...`, `Speech detected...`, `Waiting for you to finish...`, `Sending...`, `Processing your request...`, `Response...`, `Listening again...`, `Error`).
- [GlobalVoiceContext.jsx](file:///c:/Users/sivas/OneDrive/Desktop/uzhavan_upgraded/frontend/src/context/GlobalVoiceContext.jsx): Implemented silence-based automatic speech submission, finalized-segment accumulation, duplicate-submission prevention, transcript preservation on network/API failure, transcript clearing on success, mic capture shutdown before TTS playback, and continuous-mode resume after TTS finishes.
- [VoiceSettingsPanel.jsx](file:///c:/Users/sivas/OneDrive/Desktop/uzhavan_upgraded/frontend/src/components/jarvis/VoiceSettingsPanel.jsx): Added configurable **Auto-Submit Silence Threshold** slider (`500 ms` to `2000 ms`, default `850 ms`).
- [jarvis_service.py](file:///c:/Users/sivas/OneDrive/Desktop/uzhavan_upgraded/backend/app/services/jarvis/jarvis_service.py): Updated user-facing security message to reference **Kural AI** while preserving internal `/api/jarvis/*` routes and modules.
- [workflow.test.jsx](file:///c:/Users/sivas/OneDrive/Desktop/uzhavan_upgraded/frontend/src/__tests__/workflow.test.jsx): Updated Kural AI tests and added fake-timer tests for automatic speech submission, 300 ms pause tolerance, and duplicate prevention.

---

## 2. Silence Detection & Duplicate Prevention Strategy

1. **Finalized Segment Accumulation**: `SpeechRecognition.onresult` appends finalized segments (`event.results[i].isFinal`) to `finalSegmentsRef`, while displaying live `interimTranscript` so the farmer sees what is being heard without premature submission.
2. **Configurable Silence Timer**: When speech pauses after a finalized segment (or `onspeechend`), `scheduleAutoSubmit()` starts a timer for `settings.silenceThresholdMs` (default `850 ms`, configurable `500–2000 ms`). Any new speech cancels the pending timer so short natural pauses (e.g., `300 ms`) never split a sentence.
3. **Duplicate Prevention**: `isSubmittingRef` and `lastSubmittedRef` (`{ text, ts }`, 2500 ms window) guarantee that repeated `onresult` / `onend` events from the browser produce at most **one** backend request per spoken utterance.
4. **Assistant Speech Isolation**: `stopAudioCapture()` runs before `speechSynthesis.speak()`, preventing Kural AI's own voice from triggering user speech recognition. In `continuous` mode, listening resumes (`listening_again`) only after `utter.onend` completes and no Category C confirmation is pending.
5. **Action Safety**: Automatic submission never bypasses Category C confirmation (e.g., `"50 moottai nel listing create pannu"` still collects missing fields and requires explicit confirmation).

---

## 3. Browser Compatibility & Limitations

- **Supported**: Chromium-based desktop/Android browsers supporting `window.SpeechRecognition` / `webkitSpeechRecognition` (`ta-IN`, `en-IN`) and `MediaDevices.getUserMedia`.
- **Fallback**: Browsers without Web Speech API automatically surface the manual Tamil/Tanglish text input and quick-command chips without failing.
- **Limitations**: Continuous listening is active only while the browser tab is open and Voice Mode is enabled; background always-on listening when the browser is closed is not supported in standard web browsers.
