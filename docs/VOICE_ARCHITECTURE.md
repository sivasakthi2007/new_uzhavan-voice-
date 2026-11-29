# UZHAVAN360 — Unified Voice Intelligence Architecture (Phase 2)

**Principle:** `ONE AI INTELLIGENCE LAYER + TWO INTERACTION ADAPTERS + ONE SHARED BACKEND + ONE SOURCE OF TRUTH`

---

## 1. High-Level System Architecture

```mermaid
flowchart TB
    subgraph "Channel A: Smartphone / Web JARVIS"
        MIC["Browser Mic + WebRTC AEC/NS/AGC"] --> VAD["Web Audio VAD & Environment Profiles"]
        VAD --> ASR_A["Remote Tamil ASR / Web Speech Fallback"]
        UI["GlobalJarvisWidget + VoiceSettingsPanel"] --> ROUTER["React Router + Tab + Form Sync"]
        TTS_A["Remote Tamil TTS / speechSynthesis"] --> UI
    end

    subgraph "Channel B: Button Phone IVR"
        PSTN["Keypad Phone / Telephony Webhook / Simulator"] --> DTMF["DTMF & Telephony Speech Adapter"]
        DTMF --> IVR_PROMPT["Tamil Voice Prompt + SMS Adapter"]
    end

    subgraph "Shared AI Intelligence Layer (/api/jarvis/*)"
        NORM["Tamil / Tanglish Normalizer & Vocabulary Registry"]
        CTX["Session Context & Pronoun/Record Resolver"]
        FORM["Multi-Turn Form State Machine"]
        TOOLS["Allowlisted Tool Registry (Category A/B/C/D)"]
        SAFE["RBAC + Confidence Gate + Audit Log"]
    end

    subgraph "Shared Business Services & Single DB"
        BIZ["Farms, Crops, HarvestListings, PreOrders, Orders, Payments, SupportCases, FarmMemory"]
    end

    ASR_A --> NORM
    UI --> NORM
    DTMF --> NORM
    NORM --> CTX --> FORM --> TOOLS --> SAFE --> BIZ
    BIZ --> IVR_PROMPT
    BIZ --> UI
```

---

## 2. Channel Adapters vs. Shared Intelligence

| Layer | Responsibility | Never Does |
|---|---|---|
| **Smartphone Voice Adapter** | Mic capture, WebRTC AEC/NS/AGC verification, RMS/VAD monitoring, environment profiles, floating JARVIS panel, React Router navigation, tab switching, form-field hydration, TTS playback & interruption | Direct DB access, bypassing RBAC, fabricating API success |
| **Button Phone IVR Adapter** | Caller phone lookup, IVR PIN verification, DTMF `1–9, 0, *, #` menus, telephony speech fallback to DTMF, disconnect/retry recovery, missed-call capture, SMS alerts | Creating IVR-only duplicate listings/orders/cases, accepting Caller ID alone for sensitive actions |
| **Shared AI Intelligence Layer (`jarvis_service.py`)** | Intent & entity extraction, agricultural vocabulary normalization, session context (active page, tab, last list results, selected record), multi-turn form slot filling, Category A/B/C/D safety classification, allowlisted tool execution | Arbitrary SQL/JS/shell execution, guessing low-confidence quantities/dates/prices |
| **Shared Business Services & SQLite/Postgres DB** | Single source of truth for `Farmer`, `Farm`, `Crop`, `HarvestListing`, `BuyerRequirement`, `PreOrderRequest`, `Order`, `Payment`, `SupportCase`, `FarmMemory`, `CallbackRequest` | Storing raw voice audio permanently by default |

---

## 3. Action Safety Classification (Phase 9)

- **Category A (Read-Only)**: `navigate_to_page`, `open_tab`, `go_back`, `get_farmer_profile`, `get_farm_details`, `get_crop_records`, `get_expected_harvest`, `search_harvest_listings`, `search_buyer_requirements`, `get_prebookings`, `get_orders`, `get_order_status`, `get_payment_status`, `get_transaction_history`, `retrieve_farm_memory`. Executes immediately after RBAC check.
- **Category B (Reversible Form Actions)**: `start_form_flow`, `update_form_field`, `correct_form_field`, `cancel_form_flow`, `filter_records`. Populates form draft and reads back current state.
- **Category C (Important Business Actions)**: `create_harvest_listing`, `create_buyer_requirement`, `create_prebooking_request`, `create_support_request`, `request_fpo_callback`. **Requires explicit read-back & confirmation** (`"ஆமாம் / Confirm"`) before backend commit, with idempotency key to prevent duplicates.
- **Category D (Sensitive Actions)**: Financial settlements, payment edits, account security changes. Blocked from unauthenticated/voice-only execution; requires authenticated role + additional verification. Never asks for UPI PIN, bank password, or OTP.

---

## 4. Cross-Channel Continuity (Phase 13)

- Every listing created via Button Phone IVR writes directly to `harvest_listings` (`source_channel="ivr"` or notes) and appears immediately in Farmer Dashboard, Smartphone JARVIS (`search_harvest_listings`), and FPO Dashboard.
- Every support case created via Smartphone JARVIS writes to `support_cases` and is immediately retrievable via Button Phone IVR (Menu `8` / `9`) and FPO Multi-Channel Desk (`/fpo/communications`).
- Temporary conversational session context (`VoiceSessionContext` in backend memory/DB) is kept strictly separate from verified permanent `FarmMemory` entries.
