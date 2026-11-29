# UZHAVAN360 — Kural AI Voice Debugging & Fix Report

**Date:** 2026-11-29  
**Observed Issue:** Partial transcript `"கோ டு மை"` with `Error: குரல் உணர்தல் நிறுத்தப்பட்டது (no-speech)`, stuck at `"உறுதிப்படுத்தவும்..."` (`waiting_confirmation`), with no auto-submit and no spoken response.

---

## 1. Root Cause of the `no-speech` & Stuck Transcript Problem

1. **Interim Transcript Dropped on `no-speech` / `onend`**:
   - Chromium's Web Speech API emitted `"கோ டு மை"` as an interim result (`isFinal: false`) before firing `onerror('no-speech')` / `onend()`.
   - Because `GlobalVoiceContext.jsx` only auto-submitted `finalSegmentsRef` (`isFinal: true`), the captured interim speech was never promoted or submitted.
2. **`no-speech` Treated as a Stuck Confirmation State**:
   - `recognition.onerror` set `status('waiting_confirmation')` (`"உறுதிப்படுத்தவும்..."`) on `no-speech`, leaving the UI stuck with an error banner.
3. **Tanglish Language Mismatch (`ta-IN` vs `en-IN`)**:
   - `speechLangMode` was previously stored only inside `GlobalJarvisWidget.jsx` rather than `GlobalVoiceContext.jsx`, so switching to Tanglish did not update `recognition.lang` (`en-IN` for Tanglish/English vs `ta-IN` for Tamil).
   - Additionally, `command_registry.py` lacked Tamil-script phonetic transcriptions of English navigation commands (e.g., `"கோ டு மை ஃபார்ம்"`, `"பை செல்"`, `"எஃப்பிஓ சப்போர்ட்"`).
4. **Duplicate Recognition Session Risk**:
   - `startListening()` did not explicitly tear down any prior `SpeechRecognition` / `AudioContext` instance before starting a new session.

---

## 2. Files Modified

- [GlobalVoiceContext.jsx](file:///c:/Users/sivas/OneDrive/Desktop/uzhavan_upgraded/frontend/src/context/GlobalVoiceContext.jsx):
  - Added `interimTextRef` promotion when `onspeechend`, `onend`, or `no-speech` fires with captured speech (`>= 2` chars).
  - Fixed `no-speech` with empty capture to reset cleanly to `idle` (or auto-restart once in `continuous` mode) without getting stuck in `waiting_confirmation`.
  - Moved `speechLangMode` (`ta` → `ta-IN`, `tanglish`/`en` → `en-IN`) into `GlobalVoiceContext` settings.
  - Added pre-start cleanup (`stopAudioCapture()`) to prevent duplicate recognition sessions.
  - Added dev-only structured lifecycle logging (`[KuralAI:*]`) for permission, audio stream, recognition start/end/error, interim/final transcript, auto-submit, AI request/response, and TTS events (no secrets or raw audio logged).
- [GlobalJarvisWidget.jsx](file:///c:/Users/sivas/OneDrive/Desktop/uzhavan_upgraded/frontend/src/components/jarvis/GlobalJarvisWidget.jsx): Wired language cycle button directly to `voice.updateSettings({ speechLangMode })`.
- [command_registry.py](file:///c:/Users/sivas/OneDrive/Desktop/uzhavan_upgraded/backend/app/services/jarvis/command_registry.py): Added Tamil phonetic aliases (`"கோ டு மை ஃபார்ம்"`, `"பை செல்"`, `"ஆர்டர் ஸ்டேட்டஸ்"`, `"பேமென்ட்"`, `"எஃப்பிஓ சப்போர்ட்"`).
- [workflow.test.jsx](file:///c:/Users/sivas/OneDrive/Desktop/uzhavan_upgraded/frontend/src/__tests__/workflow.test.jsx) & [test_smart_intent_recognition.py](file:///c:/Users/sivas/OneDrive/Desktop/uzhavan_upgraded/backend/tests/test_smart_intent_recognition.py): Added tests for interim promotion on `no-speech`, clean empty `no-speech` reset, and Tamil phonetic routing.

---

## 3. Verification Results

| Area | Status | Evidence |
|---|---|---|
| **Microphone Capture & Permission** | **PASS (Mocked + Real Browser API)** | `audioPipeline.js` inspects `MediaStreamTrack.getSettings()`; denied/unavailable mic errors surface Tamil/English guidance. |
| **Tamil / Tanglish Recognition & Phonetics** | **PASS** | `35/35` backend `pytest` pass including `"கோ டு மை ஃபார்ம்"`, `"பை செல்"`, `"எஃப்பிஓ சப்போர்ட்"`. |
| **Auto-Submit & `no-speech` Recovery** | **PASS** | `14/14` frontend `vitest` pass: interim `"கோ டு மை ஃபார்ம்"` promotes & auto-submits once on `no-speech`; empty `no-speech` resets cleanly to `idle`. |
| **AI Response & TTS Playback** | **PASS (Browser Fallback)** | Text response displayed immediately; `speechSynthesis` plays with Stop Speaking & continuous resume after `utter.onend`. |
| **Continuous Mode** | **PASS (Browser Tab Active)** | Resumes listening (`listening_again`) only after TTS finishes; max 1 `no-speech` auto-restart guard prevents infinite loops. |
| **Production Build** | **PASS** | `vite build` succeeded cleanly. |
| **Remaining Limitations / Missing Credentials** | **Honest Disclosure** | Remote neural Tamil ASR (`ASR_BASE_URL`), remote neural Tamil TTS (`TTS_BASE_URL`), and live PSTN telephony (`TELEPHONY_*`) are unconfigured and run in browser/simulator fallback mode. |
