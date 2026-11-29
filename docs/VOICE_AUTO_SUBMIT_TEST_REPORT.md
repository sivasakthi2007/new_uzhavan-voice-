# UZHAVAN360 — Voice Auto-Submit Test Report

**Date:** 2026-11-29

---

## 1. Automated Test Results

- **Backend (`pytest`)**: `35 passed` in `38.18s` ([test_global_jarvis_ecosystem.py](file:///c:/Users/sivas/OneDrive/Desktop/uzhavan_upgraded/backend/tests/test_global_jarvis_ecosystem.py), [test_smart_intent_recognition.py](file:///c:/Users/sivas/OneDrive/Desktop/uzhavan_upgraded/backend/tests/test_smart_intent_recognition.py), [test_ivr_multichannel.py](file:///c:/Users/sivas/OneDrive/Desktop/uzhavan_upgraded/backend/tests/test_ivr_multichannel.py), etc.).
- **Frontend (`vitest`)**: `13 passed` in `20.76s` ([workflow.test.jsx](file:///c:/Users/sivas/OneDrive/Desktop/uzhavan_upgraded/frontend/src/__tests__/workflow.test.jsx)).
- **Production Build (`vite build`)**: Built cleanly in `58.17s` (`dist/assets/index-BIbqoniN.js` 570.31 kB).

---

## 2. Auto-Submit & Pause Scenarios Verified

| Scenario | Observed Result |
|---|---|
| Short 300 ms pause between segments (`"My Farm"` → 300 ms → `"open pannu"`) | **PASS** — Did NOT submit prematurely at 300 ms; combined into `"My Farm open pannu"` |
| Silence threshold elapsed (`850 ms` default, tested at `900 ms`) | **PASS** — Automatically called `/api/jarvis/turn` **once** without clicking Send |
| Repeated `onend` speech-end event after auto-submit | **PASS** — Duplicate prevention blocked any second request (`toHaveBeenCalledTimes(1)`) |
| Network / API failure (`api.jarvisTurn` rejects) | **PASS** — Error banner + `Recover` button shown; transcript `"Google"` preserved in input for retry |
| Empty speech (`"   "`) & `"Google"` @ 6% mic level | **PASS** — Backend returned `200` `clarification` (never HTTP 500); low-volume single-word guard pauses for review |
| Category C action (`"Nel listing 50 moottai Dec 15"`) | **PASS** — Auto-submit still requires explicit `Confirm` button / voice confirmation |
