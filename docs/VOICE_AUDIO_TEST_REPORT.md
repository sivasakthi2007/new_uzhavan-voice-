# UZHAVAN360 — Field-Environment Voice & Audio Test Report (Phase 17)

**Date:** 2026-11-29  
**Test Environment:** Local FastAPI + SQLite + Chromium / Vitest / Pytest  
**Provider Mode:** `ASR_PROVIDER=browser_fallback`, `TTS_PROVIDER=browser_fallback`, `NLP_PROVIDER=demo_rule_fallback`, `TELEPHONY_PROVIDER=simulator_local`

---

## 1. Honest Scope & Measurement Policy

- No synthetic or fabricated Word Error Rate (WER) percentages are claimed.
- Live neural Tamil ASR (`lemuralabs/tamil-asr-qwen3`), neural Tamil TTS (`sulabhkatiyar/indic-tiny-tts-tamil`), and hosted `Qwen/Qwen3-8B` are **not configured** in the local environment (`ASR_BASE_URL`, `TTS_BASE_URL`, `NLP_BASE_URL` unset).
- All automated checks below were executed directly against the real backend `JarvisIntelligenceService`, `SpeechRecognitionProcessor`, `IvrEngine`, and React `GlobalJarvisWidget` / `audioPipeline.js`.

---

## 2. Verified Test Scenarios

| # | Scenario | Pipeline / Gate Tested | Observed Result |
|---|---|---|---|
| 1 | Clean Tanglish navigation (`"My Farm open pannu"`) | `JarvisIntelligenceService` + `ROUTE_REGISTRY` | **PASS** — Routed to `/farmer/farm` (`navigate_to_page`, Category A) |
| 2 | Crop record retrieval (`"En crop details kaattu"`) | `JarvisIntelligenceService` + `Crop` ORM | **PASS** — Returned real farmer crop rows (`get_crop_records`) |
| 3 | Multi-turn Harvest Listing (`"Nel listing create pannu"` → `"50 moottai"` → `"December 15"`) | `JarvisIntelligenceService` + `vocabulary_registry.py` | **PASS** — Converted `50 moottai` → `2500 kg`, `December 15` → ISO date, entered Category C confirmation |
| 4 | Field correction before submit (`"quantity change pannu 60 moottai"`) | Active form correction handler | **PASS** — Updated draft to `3000.0 kg`, re-prompted confirmation |
| 5 | Explicit confirmation (`"ஆமாம்"`) | `create_harvest_listing` + `AuditLog` | **PASS** — Created real `HarvestListing` (`HST-*`), visible in Farmer & FPO APIs |
| 6 | Low ASR confidence + high noise (`asr_confidence=0.32`, `is_too_noisy=True`) | Confidence & noise gate | **PASS** — Blocked submission, returned Tamil clarification `"சத்தம் அதிகமாக இருக்கிறது..."` |
| 7 | Pronoun / ordinal follow-up (`"En orders kaattu"` → `"First order open pannu"` → `"Adhoda payment status enna?"`) | Session `last_results` + `selected_record` | **PASS** — Resolved `Order` and returned `Tracking-only` payment status |
| 8 | RBAC & Security guard (`"FPO overview open pannu"` as farmer, `"My UPI pin is 9988"`) | `check_tool_permission` + security guard | **PASS** — Returned `unauthorized` and `blocked_security` (Category D) |
| 9 | Cross-channel Smartphone → Button Phone IVR | `IvrEngine` speech bridge | **PASS** — IVR speech `"En nel listing status sollu"` retrieved the exact `HST-*` listing created via JARVIS |
| 10 | Browser WebRTC constraints (`echoCancellation`, `noiseSuppression`, `autoGainControl`) | `frontend/src/utils/audioPipeline.js` | **Implemented** — Inspects actual `MediaStreamTrack.getSettings()` across 5 environment profiles (`normal`, `outdoor_wind`, `machinery_tractor`, `crowded`, `quiet`) |

---

## 3. Pending Field Evaluations (Requires External Hardware / Credentials)

- **Wind / Tractor / Water-Pump / Market-Crowd Live Acoustic Recordings**: Requires real field recordings with farmer consent and a live Tamil ASR endpoint (`ASR_BASE_URL`) to measure actual WER across Pipeline A (browser native) vs Pipeline B (provider noise reduction) vs Pipeline C (RNNoise/DeepFilterNet).
- **PSTN Cellular Button Phone Audio**: Requires live Exotel/Twilio credentials (`TELEPHONY_ACCOUNT_SID`, `TELEPHONY_AUTH_TOKEN`).
