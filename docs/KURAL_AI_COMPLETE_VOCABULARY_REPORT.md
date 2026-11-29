# UZHAVAN360 — Kural AI Complete Vocabulary & Word-to-Action Report

**Date:** 2026-11-29  
**Audit Endpoint:** `GET /api/jarvis/vocabulary/audit` ([vocabulary_audit.py](file:///c:/Users/sivas/OneDrive/Desktop/uzhavan_upgraded/backend/app/services/jarvis/vocabulary_audit.py))  
**Intelligence Engine:** [word_intelligence.py](file:///c:/Users/sivas/OneDrive/Desktop/uzhavan_upgraded/backend/app/services/jarvis/word_intelligence.py)

---

## 1. Live Codebase Vocabulary Discovery Results

- **Discovered Frontend Routes (`App.jsx`)**: `26`
- **Discovered Database ORM Entities (`entities.py`)**: `45` (`33` domain entities mapped to `WORD_INTELLIGENCE_MAP`; `12` internal/system entities reported transparently as unmapped: `AuditLog`, `CallAttempt`, `Conversation`, `ConversationMessage`, `Farmer`, `FarmerAllocation`, `KnowledgeChunk`, `KnowledgeDocument`, `SyncRecord`, `TelephonyWebhookEvent`, `TradeMessage`, `User`)
- **Discovered Navigation / UI Labels (`i18n.js`)**: `32`
- **Total Discovered Terms**: `103`
- **Canonical Intelligence Topic Groups**: `8` (`payment`, `order`, `farm`, `crop`, `harvest_listing`, `buyer_requirement`, `logistics`, `support`)

---

## 2. Single-Word, Multiword & Conversational Validation

| Input Type | Test Example | Observed Behavior | Navigation |
|---|---|---|---|
| **Single-word** | `"Payment"` → follow-up `"Pending"` | Identifies `payment` topic (`word_topic_clarification`), asks Tamil/English question; remembers `active_topic="payment"` on `"Pending"` and queries `Payment` table | `None` (question does not force navigation) |
| **Multiword** | `"Pending payment"` | Directly queries `Payment` table (`filter_mode="pending"`) and returns actual `pending_amount` | `None` |
| **Conversational** | `"Enakku innum payment varala, enna aachu?"` | Explains actual `Tracking-only` payment status (`paid_amount`, `pending_amount`) and explicitly states no delay reason is recorded if `notes` is empty | `None` |
| **Unknown Term** | `"Zyxwvut"` | Returns `clarification` and logs anonymized term to `GET /api/jarvis/unknown-terms` without auto-adding as a permanent alias | `None` |

---

## 3. Full Test Suite Results
- **Backend (`pytest`)**: **42 passed** in `20.80s` (including [test_word_to_action_engine.py](file:///c:/Users/sivas/OneDrive/Desktop/uzhavan_upgraded/backend/tests/test_word_to_action_engine.py)).
- **Frontend (`vitest`)**: **14 passed** in `10.38s` (including mocked `SpeechRecognition` → auto-submit → backend pipeline in [workflow.test.jsx](file:///c:/Users/sivas/OneDrive/Desktop/uzhavan_upgraded/frontend/src/__tests__/workflow.test.jsx)).
- **Known Limitation**: Live microphone speech recognition depends on the user's browser Web Speech API (`ta-IN`/`en-IN`) until remote neural Tamil ASR (`ASR_BASE_URL`) is configured.
