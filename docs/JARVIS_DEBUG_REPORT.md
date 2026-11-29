# UZHAVAN360 — JARVIS HTTP 500 Debug Report

**Date:** 2026-11-29  
**Endpoint Affected:** `POST /api/jarvis/turn`

---

## 1. Root Cause of HTTP 500

- **Observed Symptom**: When the farmer was on `/farmer/voice` with JARVIS enabled, ambient mic input (~6%) produced `"Google"`, and submitting it to `POST /api/jarvis/turn` returned **`Request failed (500)`**.
- **Actual Backend Exception (from `uvicorn` logs)**:
  ```
  File "backend/app/services/jarvis/jarvis_service.py", line 317, in handle_turn
      reply_ta=turn.assistant_message,
  AttributeError: 'ConversationTurnResponse' object has no attribute 'assistant_message'
  ```
- **Why It Happened**:
  1. Unmatched utterances (such as `"Google"` or general crop questions) fell through to Step 11 in `JarvisIntelligenceService.handle_turn()`, which delegates to `ConversationEngine.handle_turn()`.
  2. `ConversationTurnResponse` (`backend/app/schemas/domain.py`) exposes `reply_text`, `reply_text_ta`, and `reply_text_en` — **not** `assistant_message`.
  3. Additionally, `POST /api/jarvis/turn` lacked a structured `try/except` wrapper, so the `AttributeError` surfaced as an unhandled HTTP 500.
  4. On the frontend, `api.js` did not unpack structured `{ error_code, message }` error payloads, and `GlobalVoiceContext.jsx` auto-submitted low-level (~6%) single-word speech without asking the user to review/confirm.

---

## 2. Exact Files Changed

- `backend/app/services/jarvis/jarvis_service.py`: Fixed `turn.reply_text_ta or turn.reply_text` / `turn.reply_text_en or turn.reply_text`, and added `UNKNOWN_INTENT` clarification handling.
- `backend/app/api/jarvis_routes.py`: Added structured exception handling (`403 PERMISSION_DENIED`, `503 DATABASE_UNAVAILABLE`, `500 INTERNAL_VOICE_ERROR`) with server-side `logger.exception` and zero stack-trace/secret exposure.
- `frontend/src/services/api.js`: Added structured error message extraction (`errData.detail.message`) and `AbortController` signal pass-through.
- `frontend/src/context/GlobalVoiceContext.jsx`: Added 11 explicit voice states, `AbortController` request cancellation, `micActive` guard, and low-volume/low-confidence transcript review gate.
- `frontend/src/components/jarvis/GlobalJarvisWidget.jsx`: Upgraded UI to display all 11 states, recognized text preview, last action, Cancel button, and Recover button.
- `backend/tests/test_global_jarvis_ecosystem.py` & `frontend/src/__tests__/workflow.test.jsx`: Added regression tests for `"Google"` @ 6% mic level, empty speech, and API error recovery.
