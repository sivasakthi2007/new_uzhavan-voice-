# UZHAVAN360 JARVIS — Smart Intent Recognition & Context-Aware Navigation Report

**Date:** 2026-11-29  
**Backend Suite:** `35/35` pytest tests passing (`21.29s`)

---

## 1. Architecture & Implementation

1. **Centralized, Cached Command Registry** ([command_registry.py](file:///c:/Users/sivas/OneDrive/Desktop/uzhavan_upgraded/backend/app/services/jarvis/command_registry.py))
   - `@lru_cache(maxsize=1)` cached registry covering all real authorized routes: Home, My Farm, Crop Details, Buy/Sell, Create Produce Listing, Buyer Requirements, Pre-Bookings, Orders, Payments, Market Information, FPO Support, Expert Support, Profile, Settings, Button Phone IVR Simulator, FPO Overview, FPO Communications, Buyer Portal, and Transporter Portal.
   - Exposed via `GET /api/jarvis/commands` (role-filtered).
2. **Hybrid 5-Stage Intent Resolver** ([intent_resolver.py](file:///c:/Users/sivas/OneDrive/Desktop/uzhavan_upgraded/backend/app/services/jarvis/intent_resolver.py))
   - **Tamil + Tanglish + STT Normalization**: Deduplicates repeated words (`"farm farm"` → `"farm"`), strips filler suffixes, and maps common STT/transliteration variations (`mai`→`my`, `ordar`→`order`, `paymant`→`payment`, `vikka`→`sell`, `podu`→`create`).
   - **Stage 1 (Exact / Alias Substring)** → **Stage 2 (Fuzzy `SequenceMatcher` gated by semantic keywords)** → **Stage 3 (Weighted Semantic Keyword Overlap)** → **Stage 4 (Role & Route Context Adjustment)** → **Stage 5 (Heuristic Confidence-Based Decision Gate)**.
   - Heuristic confidence scores are treated as routing thresholds (not calibrated model probabilities): `>= 0.90` direct safe execution, `0.75–0.89` unambiguous low-risk execution, `0.50–0.74` targeted clarification, `< 0.50` repeat request. Category C actions always require explicit confirmation.
3. **Context-Aware Follow-ups & Correction Learning** ([jarvis_service.py](file:///c:/Users/sivas/OneDrive/Desktop/uzhavan_upgraded/backend/app/services/jarvis/jarvis_service.py))
   - `"My orders open pannu"` → `"First one details kaattu"` → `"Adha cancel pannu"` (requests explicit Category C confirmation).
   - Pending clarification (`"vivasaya"` → `"Did you mean My Farm?"`): `"Yes"` executes My Farm navigation; `"No, Buy Sell"` discards the pending intent and resolves Buy & Sell immediately.

---

## 2. Observed Test & Latency Results

| Test Case (`test_smart_intent_recognition.py`) | Variations Tested | Observed Result |
|---|---|---|
| **10 My Farm Variations** (`"My Farm open pannu"`, `"Open my farm"`, `"My farms"`, `"Farm details kaattu"`, `"En farm details"`, `"Enoda vivasaya nilam"`, `"Mai farm open"`, `"My form"`, `"என் நிலம்"`, `"farm farm open pannu"`) | 10 | **10/10 passed** — `0` incorrect navigations, `184.4 ms` total (**`18.4 ms/req`**) |
| **Semantic & Misspelled Orders/Payments/Listings** (`"En order enga irukku?"`, `"Order status enna?"`, `"En order vandhucha?"`, `"Check my order"`, `"Ordar status"`, `"Paymant details"`, `"Enakku nel sell pannanum"`, `"Create a paddy listing"`, `"Nel listing podu"`, `"Nel vikka listing create pannu"`) | 10 | **10/10 passed** — `0` false executions |
| **Context Follow-up & Safe Cancel** (`"My orders open pannu"` → `"First one details kaattu"` → `"Adha cancel pannu"`) | 3-turn flow | **Passed** — Category C explicit confirmation required |
| **Low-Confidence & Correction Learning** (`"my farm"` @ `asr_confidence=0.48`, `"vivasaya"` → `"Yes"`, `"vivasaya"` → `"No, Buy Sell"`) | 3 flows | **Passed** — Clarifies cleanly and resolves corrected destination |

---

## 3. Limitations & Remaining Work
- External LLM (`Qwen/Qwen3-8B`) and neural Tamil ASR/TTS remain in deterministic/browser fallback mode until `NLP_BASE_URL`, `ASR_BASE_URL`, and `TTS_BASE_URL` are configured.
- Heuristic similarity scores are not calibrated probabilities and should be re-tuned once live field audio transcripts are collected.
