# UZHAVAN360 — Kural AI Functional Test Report

**Date:** 2026-11-29  
**Test Environment:** FastAPI + SQLite + React (Vite) + Chromium Playwright + Vitest + Pytest  

---

## 1. Functional Verification Matrix

| Test Area | Status | Evidence |
|---|---|---|
| **UI Open/Close & Reopen** | **Pass** | Verified in Vitest (`workflow.test.jsx`) & Chrome E2E (`verify_kural_ai_chrome.py`): panel is closed by default (`count() == 0`), FAB opens panel, `X` closes ONLY the panel, FAB stays visible, reopening works. |
| **Dashboard Preservation** | **Pass** | Verified in Chrome E2E: dashboard remains visible behind the `400px` bottom-right panel; closing `X` preserves exact route (`/farmer/farm`) without refresh or Home redirect. |
| **Tamil / Tanglish Voice & Auto-Submit** | **Pass (Web Speech + Fake-Timer VAD)** | Verified in Vitest: short `300 ms` pause does not prematurely submit; `850 ms` silence auto-submits combined utterance once; repeated `onend` events do not duplicate requests. Live neural Tamil ASR (`lemuralabs/tamil-asr-qwen3`) awaits external `ASR_BASE_URL` credentials. |
| **Intent Recognition & Navigation** | **Pass** | Verified in `test_smart_intent_recognition.py` (`10/10` My Farm variations in `184.4 ms`, `10/10` semantic/misspelled orders/payments/listings) & Chrome E2E (`"My Farm open pannu."` → `/farmer/farm`, `"Buy Sell page-ku po."` → `/farmer/market`). |
| **Backend Integration & Safety** | **Pass** | Verified in `35/35` pytest tests: real DB records (`HarvestListing`, `SupportCase`, `Order`, `Payment`), Category C explicit confirmation required, `"Google"` @ 6% mic level returns `200` clarification (no HTTP 500). |
| **Authentication & RBAC** | **Pass** | Verified in `test_global_jarvis_ecosystem.py`: farmer role cannot invoke FPO-only routes (`status="unauthorized"`), UPI PIN/password/OTP blocked (`status="blocked_security"`). |
| **Regression Tests** | **Pass** | `35/35` backend `pytest` passed (`44.31s`); `13/13` frontend `vitest` passed (`22.48s`). |
| **Production Build** | **Pass** | `npm.cmd --prefix frontend run build` succeeded in `47.72s` (`dist/assets/index-DmSbZemk.js` 571.44 kB). |
| **Mobile & Desktop Responsiveness** | **Pass** | Chrome E2E verified `1280px` desktop floating card (`16_kural_ai_floating_desktop.png`) and `360px` mobile bottom-sheet (`17_kural_ai_floating_mobile_360.png`) with `0` console errors and `0` horizontal overflow. |

---

## 2. Classification Summary

- **Passed and Verified**: Floating Kural AI UI, open/close/reopen, dashboard/route preservation, quick commands, bottom controls, auto-submit silence timer + duplicate prevention, hybrid intent recognition, backend integration, RBAC, regression suites, production build, and responsive Chrome E2E.
- **Blocked by Missing External Credentials**: Remote neural Tamil ASR (`ASR_BASE_URL`), remote neural Tamil TTS (`TTS_BASE_URL`), hosted Qwen3-8B (`NLP_BASE_URL`), and live PSTN telephony (`TELEPHONY_ACCOUNT_SID`/`AUTH_TOKEN`); all fall back honestly to browser Web Speech API / deterministic rules / `SIMULATOR_MODE`.
