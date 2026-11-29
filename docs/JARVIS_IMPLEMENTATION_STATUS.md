# UZHAVAN360 — Global Voice Architecture & Implementation Status

**Date:** 2026-11-29

## Architecture Summary
- **One Shared AI Intelligence**: `JarvisIntelligenceService` (`backend/app/services/jarvis/jarvis_service.py`) + `TOOL_REGISTRY` (`tool_registry.py`) + `vocabulary_registry.py`.
- **Two Interaction Adapters**:
  1. **Smartphone / Web JARVIS**: `GlobalVoiceContext.jsx` + `GlobalJarvisWidget.jsx` + `audioPipeline.js`.
  2. **Button Phone AI IVR**: `ivr_engine.py` (DTMF `1–9, 0, *, #` + natural Tamil/Tanglish speech bridge) + `ButtonPhoneSimulator.jsx`.
- **One Shared Backend & Single DB**: Both adapters read/write directly to `farms`, `crops`, `harvest_listings`, `buyer_requirements`, `pre_order_bookings`, `orders`, `payments`, `support_cases`, `callback_requests`, `audit_logs`.

## Implementation Status Matrix

| Feature | Classification | Evidence |
|---|---|---|
| HTTP 500 Fix & Structured Error Handling (`/api/jarvis/turn`) | **Fully implemented and tested** | `31/31` backend pytest pass (`test_jarvis_unknown_utterance_google_and_empty_speech_never_500`). |
| 11-State Global JARVIS UI, Cancel, Recover, Form Draft & Confirmation | **Fully implemented and tested** | `12/12` Vitest pass + `vite build` pass. |
| WebRTC AEC/NS/AGC Verification & 5 Environment Profiles | **Fully implemented and tested (browser)** | `audioPipeline.js` + `VoiceSettingsPanel.jsx`. |
| Global Navigation, Multi-Turn Listing Creation & Cross-Channel IVR | **Fully implemented and tested** | Verified in `test_global_jarvis_ecosystem.py`. |
| Remote Neural Tamil ASR (`lemuralabs/tamil-asr-qwen3`) & TTS (`sulabhkatiyar/indic-tiny-tts-tamil`) | **Implemented but awaiting credentials** | Configured via `ASR_BASE_URL`, `TTS_BASE_URL`. |
| Hosted Qwen3-8B / OpenAI-compatible NLP | **Implemented but awaiting credentials** | Configured via `NLP_BASE_URL`, `NLP_API_KEY`. |
| Live PSTN Telephony (Exotel / Twilio) & Carrier SMS | **Requires telephony provider** | Currently running in honest `SIMULATOR_MODE`. |
| Always-on Background Wake-Word (when browser closed) | **Requires native Android/iOS support** | Explicitly disclosed in `VoiceSettingsPanel.jsx`. |
