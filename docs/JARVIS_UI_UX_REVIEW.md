# UZHAVAN360 — JARVIS UI/UX Review & Improvements

**Date:** 2026-11-29

## Before vs. After

| Area | Before | After |
|---|---|---|
| **Interaction States** | 6 coarse states (`idle`, `listening`, `processing`, `speaking`, `clarification`, `error`) | **11 distinct states**: `idle`, `requesting_permission`, `listening`, `speech_detected`, `transcribing`, `understanding`, `executing`, `speaking`, `waiting_confirmation`, `error`, `recovering`. |
| **Listening Truthfulness** | Could display `listening` before `getUserMedia` / `SpeechRecognition.onstart` settled | `isListeningState` requires `voice.micActive === true` alongside active speech state. |
| **Low-Volume / Ambiguous Speech** | Auto-submitted `"Google"` at ~6% mic level | Holds in `waiting_confirmation` with recognized text preview so farmer can edit/confirm before sending. |
| **Error & Cancellation** | Generic error string, no in-flight cancel | In-flight `Cancel` (`AbortController`), structured error banner, and `Recover` button. |
| **Controls** | Mic, Stop Speaking, Mute, Repeat, Settings, Text fallback | All retained + `Cancel` during processing and `Recover` on error, mobile-safe `40–48px` touch targets, positioned above mobile bottom nav (`bottom-20`). |
