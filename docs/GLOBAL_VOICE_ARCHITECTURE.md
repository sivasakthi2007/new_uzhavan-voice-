# UZHAVAN360 — Global Voice Architecture

**Date:** 2026-11-29  
**Reference:** See also [VOICE_ARCHITECTURE.md](file:///c:/Users/sivas/OneDrive/Desktop/uzhavan_upgraded/docs/VOICE_ARCHITECTURE.md)

## Unified Layers
1. **Channel A (Smartphone / Web JARVIS)**: `GlobalVoiceContext.jsx` + `GlobalJarvisWidget.jsx` + `VoiceSettingsPanel.jsx` + `audioPipeline.js` (11 states, WebRTC AEC/NS/AGC track verification, 5 environment profiles, `AbortController` cancellation, low-volume/low-confidence review gate).
2. **Channel B (Button Phone AI IVR)**: `ivr_engine.py` + `identity_service.py` + `telephony/provider.py` + `sms_service.py` + `ButtonPhoneSimulator.jsx`.
3. **Shared AI Intelligence**: `jarvis_service.py` + `tool_registry.py` + `vocabulary_registry.py` + `jarvis_routes.py` (structured error handling, RBAC, Category A/B/C/D safety, idempotency, `AuditLog`).
4. **Shared Business Services & Single Database**: Both channels read/write directly to the same `farms`, `crops`, `harvest_listings`, `buyer_requirements`, `pre_order_bookings`, `orders`, `payments`, `support_cases`, and `callback_requests` tables.
