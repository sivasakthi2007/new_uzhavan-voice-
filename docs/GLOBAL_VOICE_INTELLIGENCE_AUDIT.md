# UZHAVAN360 — Global Voice Intelligence Audit (Phase 0)

**Audit Date:** 2026-11-29  
**Workspace:** `c:\Users\sivas\OneDrive\Desktop\uzhavan_upgraded`  
**Verification Basis:** Direct codebase inspection and automated test execution (`26/26` backend pytest, `10/10` frontend Vitest, `vite build`, Chrome E2E verification).

---

## 1. Executive Summary

UZHAVAN360 already has a working FastAPI + SQLite + React (Vite/Tailwind) multi-role agricultural platform (`farmer`, `fpo_staff`, `expert`, `buyer`, `transporter`, `admin`) plus a **Vivasayi Kural** crop-advisory chatbot and a **Button Phone Tamil Voice IVR & Multi-Channel Desk**.

However, the current smartphone voice experience is **isolated to a single page** (`/farmer/voice`), only handles crop-advisory conversation turns (`ConversationEngine`), has no global application-wide navigation or cross-page state, lacks multi-layer microphone noise-resilience controls/profiles, lacks multi-turn form-filling orchestration, and does not share a unified AI tool-calling layer with the Button Phone IVR.

---

## 2. Component Classification

### 2.1 Fully Implemented & Verified
- **Authentication & RBAC (`backend/app/core/security.py`, `auth_routes.py`)**: JWT bearer tokens, role-based guards (`require_roles`, `verify_farmer_access`), demo login (`/api/auth/demo`), rate limiting, body-size limits.
- **Core Agricultural Domain (`farmers_routes.py`, `preorder_routes.py`, `aggregation_ops_routes.py`, `finance_ops_routes.py`, `buyer_portal_routes.py`, `transporter_routes.py`, `cases_experts_routes.py`)**: Farms, crops, harvest records, farm resources, harvest listings, buyer requirements, pre-orders, offers/counter-offers, orders, transporter jobs, payments/settlements (tracking-only ledger), support cases.
- **Tamil/Tanglish Normalization & Entity Extraction (`backend/app/services/nlp/normalizer.py`, `tanglish_normalizer.py`, `entity_extractor.py`, `semantic_matcher.py`, `confidence_engine.py`)**: Deterministic Tamil/Tanglish rules + optional OpenAI-compatible `Qwen/Qwen3-8B` adapter.
- **Farm Memory & RAG Knowledge (`memory_service.py`, `rag_service.py`)**: Verified agricultural corpus + persistent farmer memory notes.
- **Button Phone IVR & Multi-Channel (`ivr_engine.py`, `identity_service.py`, `telephony/provider.py`, `sms_service.py`, `ivr_multichannel_routes.py`)**: Stateful DTMF menus `1–9, 0, *, #`, IVR PIN with lockout, Sell Produce flow creating real `HarvestListing` rows, missed-call deduplication, callback queue, SMS templates, FPO Multi-Channel Desk (`/fpo/communications`), Button Phone Simulator (`/farmer/ivr-simulator`).
- **Frontend Portals & Horizontal Tabs**: `FarmerLayout` (5 mobile nav items, zero V-LINK), `FpoLayout`, `BuyerLayout`, `TransporterLayout`, `MyFarmPage`, `FarmerMarketPage`, `FarmerOrdersPaymentsPage`, `MySupportPage`, `SupportNetworkPanel`.

### 2.2 Partially Implemented
- **Smartphone Voice Assistant (`frontend/src/hooks/useVoiceAssistant.js`, `VivasayiKuralPage.jsx`)**:
  - Only exists on `/farmer/voice` (not global/persistent across routes).
  - Uses basic `navigator.mediaDevices.getUserMedia({ audio: true })` or Web Speech API without explicit `echoCancellation` / `noiseSuppression` / `autoGainControl` inspection, environment profiles, VAD/input-level monitoring, or continuous session management.
  - No application-wide route/tab navigation, no multi-turn form filling, no pronoun/selected-record resolution across orders/listings/cases.
- **ASR / TTS (`backend/app/services/voice/voice_service.py`)**:
  - Remote adapters for `lemuralabs/tamil-asr-qwen3` and `sulabhkatiyar/indic-tiny-tts-tamil` exist, but default to `browser_fallback` because `ASR_BASE_URL` and `TTS_BASE_URL` are unconfigured.
- **Speech Uncertainty (`backend/app/services/voice/speech_processor.py`)**:
  - N-best & word-confidence scoring implemented, but not yet wired to a global JARVIS confirmation/correction UI or Audio Test Lab.

### 2.3 Missing Components (To Build)
1. **Unified Global AI Tool-Calling & Context Engine** (`jarvis_service.py`, `tool_registry.py`, `vocabulary_registry.py`, `jarvis_routes.py`): Allowlisted Category A/B/C/D tools, RBAC enforcement, cross-page & cross-channel session context, pronoun/ordinal resolution (`"first order"`, `"andha listing"`), multi-turn form-filling state machine, audit logging, idempotency.
2. **Global Persistent JARVIS Frontend Adapter** (`GlobalVoiceContext.jsx`, `GlobalJarvisWidget.jsx`, `VoiceSettingsPanel.jsx`): Floating mic button + expandable panel across all authorized pages (`/farmer/*`, `/fpo/*`, `/buyer/*`, `/transporter/*`), Push-to-Talk & Continuous Session modes, router + tab navigation, form-filling sync, speech interruption.
3. **Noise-Resilient Audio Capture Pipeline** (`audioPipeline.js`): WebRTC constraints (`echoCancellation`, `noiseSuppression`, `autoGainControl`), actual `MediaStreamTrack.getSettings()` verification, Web Audio API RMS/clipping/VAD/silence detection, 5 environment profiles (`normal`, `outdoor_wind`, `machinery_tractor`, `crowded`, `quiet`), Tamil unclear-speech prompt.
4. **Cross-Channel Continuity**: Button phone IVR and Smartphone JARVIS reading/updating the exact same `HarvestListing`, `SupportCase`, `Order`, `Payment`, and `VoiceSessionContext` records.
5. **Field-Environment Voice Test Lab**: Repeatable benchmark runner & report (`VOICE_AUDIO_TEST_REPORT.md`) comparing profiles/pipelines on clean, Tanglish, and noisy scenarios without fabricating metrics.

---

## 3. Existing Routes, Services, Providers & Security Audit

- **Frontend Routes (`frontend/src/App.jsx`)**:
  - `/`, `/farmer/{home,farm,voice,market,more,orders,payments,support,ivr-simulator,memory,profile}`, `/fpo/{overview,farmers,cases,communications,experts,aggregation,buyers,orders,payments,settings}`, `/transporter/jobs`, `/buyer/portal`.
  - **Constraint**: Zero V-LINK navigation items anywhere; `/farmer/more` holds secondary farmer links.
- **Provider Configurations (`backend/app/core/config.py`)**:
  - `NLP_PROVIDER="demo_rule_fallback"` (Live Qwen3-8B inactive without `NLP_BASE_URL`)
  - `ASR_PROVIDER="browser_fallback"` (Remote ASR inactive without `ASR_BASE_URL`)
  - `TTS_PROVIDER="browser_fallback"` (Remote TTS inactive without `TTS_BASE_URL`)
  - `TELEPHONY_PROVIDER="simulator_local"` (Live PSTN inactive without `TELEPHONY_ACCOUNT_SID` / `TELEPHONY_AUTH_TOKEN`)
  - `SMS_PROVIDER="simulator_local"` (Live carrier SMS inactive without `SMS_API_KEY`)
  - `PAYMENT_PROVIDER="tracking_only"` (No live payment gateway)
- **Security Findings**:
  - Demo auth is gated by `DEMO_AUTH_ENABLED` (true only in local dev).
  - Never request UPI PINs, bank passwords, or OTPs via JARVIS or IVR.
  - Caller ID alone must never authorize sensitive actions (Category D / financial changes require authenticated session + PIN/confirmation).
  - Provider secrets remain strictly in backend environment variables.

---

## 4. Recommended Implementation Order (Phase 21)
1. **Audit & Docs** (`GLOBAL_VOICE_INTELLIGENCE_AUDIT.md`, `VOICE_TECHNOLOGY_COMPARISON.md`, `VOICE_ARCHITECTURE.md`)
2. **Shared AI Tool Registry, Vocabulary Registry & Global Voice Session Backend** (`/api/jarvis/*`)
3. **Noise-Resilient Audio Capture & Environment Profiles** (`audioPipeline.js` + `VoiceSettingsPanel.jsx`)
4. **Global Persistent JARVIS UI & Router/Tab/Form Control** (`GlobalVoiceContext.jsx` + `GlobalJarvisWidget.jsx`)
5. **Cross-Channel Continuity** (Smartphone JARVIS <-> Button Phone IVR <-> FPO Desk)
6. **Field-Environment Voice Test Lab** (`voice_test_lab.py` + `VOICE_AUDIO_TEST_REPORT.md`)
7. **End-to-End Acceptance & Chrome Verification**
