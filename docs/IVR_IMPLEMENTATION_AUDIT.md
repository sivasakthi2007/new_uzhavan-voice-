# UZHAVAN360 — Unified Voice IVR & Inclusive Multi-Channel Implementation Audit

Generated during **Phase A** of the Unified Voice IVR & Multi-Channel Support integration.
All findings below come from direct inspection of `backend/app/`, `backend/migrations/`, and `frontend/src/`.

---

## 1. Core Architectural Conclusion

- **Single Shared Application + Shared Database**: UZHAVAN360 uses FastAPI + SQLAlchemy + SQLite (`backend/migrations/001` through `009`) serving Farmer Web UI, FPO Web Dashboard, Buyer Portal, and Transporter Portal.
- **No Duplicate Domain Tables Needed**: IVR and Multi-Channel features can read from and write directly into existing core tables (`users`, `farmers`, `farms`, `crops`, `harvest_listings`, `buyer_requirements`, `pre_order_bookings`, `orders`, `payments`, `payment_transactions`, `support_cases`, `fpo_officers`, `local_support_contacts`) while adding dedicated session/telephony/callback/SMS audit tables in migration `010_ivr_and_multichannel.sql`.
- **Zero V-LINK Policy**: No V-LINK navigation items or offline sync modules are added anywhere in new code; existing `/api/vlink` backend remains untouched for backward compatibility only.

---

## 2. Reusable Models, Repositories & Endpoints

| Workflow | Existing Backend Table(s) | Existing API Module | IVR / Multi-Channel Reuse Plan |
|---|---|---|---|
| Caller Identity & RBAC | `users`, `farmers`, `buyers`, `fpo_officers`, `experts` | `auth_routes.py`, `security.py` | Normalize phone numbers (`+91` / 10-digit), resolve role & profile, enforce PIN auth (`users.ivr_pin_hash`) before sensitive finance/mutation actions. |
| My Farm & Crops | `farms`, `crops`, `harvest_records`, `farm_resources` | `farmers_routes.py` | Menu `1`: summarize active farm plots, crops, stages, and harvest records; register new crop entry with `#` confirmation. |
| Buy Produce | `harvest_listings` | `preorder_routes.py` | Menu `2`: browse open listings by crop/district and place pre-order booking request (for verified buyer accounts). |
| Sell Produce / Upcoming Harvest | `harvest_listings`, `audit_logs` | `preorder_routes.py` | Menu `3`: capture crop -> bags/kg -> expected harvest & ask price -> `#` confirm -> create real `HarvestListing` visible immediately in Web Market Connect. |
| Pre-Bookings & Buyer Requests | `buyer_requirements`, `pre_order_bookings`, `negotiation_offers` | `preorder_routes.py`, `ecosystem_routes.py` | Menu `4`: read open buyer requirements, inspect pending bookings, accept/reject/confirm offers with PIN + `#` confirmation. |
| Orders & Delivery Tracking | `orders`, `logistics_updates`, `transport_jobs` | `ecosystem_routes.py`, `transporter_routes.py` | Menu `5`: read order code, quantity, agreed price, current `transport_status` / `order_status`, and latest logistics update. |
| Payments & Transactions | `payments`, `payment_transactions`, `farmer_settlements` | `ecosystem_routes.py`, `finance_ops_routes.py` | Menu `6` (**PIN required**): read paid vs pending balances, settlement breakdown, and tracking-only gateway disclosure. Never collects UPI PIN/bank OTP. |
| Market Reference Information | `harvest_listings`, `buyer_requirements`, seeded Agmarknet reference benchmarks | `preorder_routes.py`, `finance_ops_routes.py` | Menu `7`: clearly distinguish **Agmarknet Reference** vs **Farmer Expected Price** vs **Buyer Offer Price** vs **Confirmed/Agreed Price**. |
| FPO Support & Local Contacts | `fpo_officers`, `local_support_contacts`, `support_cases` | `support_contacts_routes.py`, `cases_experts_routes.py` | Menu `8` + Missed Call: hear assigned FPO officer name/phone, log callback request into unified queue, or list verified nearby tractor/sprayer/worker contacts. |
| Expert Crop Support | `support_cases`, `case_updates`, `experts` | `cases_experts_routes.py` | Menu `9`: report crop symptom category via keypad and create/inspect real `SupportCase` in existing FPO triage queue. |

---

## 3. Identified Gaps Fixed by Phases B–K

| Area | Pre-Audit State | Required Upgrade |
|---|---|---|
| Phone normalization & lookup | Exact string match `phone == payload.phone` in `core_repos.py` | Add shared Indian E.164 phone normalizer (`normalize_phone`) matching `+91XXXXXXXXXX`, `91XXXXXXXXXX`, `0XXXXXXXXXX`, and `XXXXXXXXXX`. |
| Telephony / IVR PIN security | Web passwords only (`users.password_hash`) | Add `users.ivr_pin_hash`, `users.ivr_pin_attempts`, `users.ivr_pin_locked_until`, `users.sms_consent`, `users.voice_consent`. |
| IVR State Machine & Logs | Not present (only Voice Assistant NLP for web exists) | Add `ivr_call_sessions`, `ivr_interaction_logs`, `telephony_webhook_events` + full single-digit DTMF (`0` repeat, `*` back, `#` confirm) engine. |
| Missed Call & Callback Queue | Not present | Add `callback_requests` and `call_attempts` linked to `SupportCase`, `Farmer`, and `FpoOfficer`. |
| SMS Notifications | Not present | Add `sms_message_logs` + provider-independent SMS adapter (`PROVIDER_NOT_CONFIGURED` / `SIMULATOR_MODE` honest reporting). |
| FPO Communications Desk | Only Web Support Cases & Farmers tabs existed | Add dedicated `/fpo/communications` desk with horizontal tabs: Overview, IVR Calls, Missed Calls, Callback Queue, Support Cases, SMS Logs, Local Contacts. |
| Button Phone Web Testing | No telephone UI existed | Add interactive Button Phone IVR Simulator (`/farmer/ivr-simulator`) wired directly to local backend IVR APIs. |

---

## 4. Security & External Provider Boundaries

1. **Webhook Signature & Auth**: All telephony/missed-call/SMS status webhooks check `X-Uzhavan-Signature` / `TELEPHONY_WEBHOOK_SECRET` when configured, reject invalid signatures in live mode, and deduplicate duplicate webhook `event_id`s via `telephony_webhook_events.provider_event_id`.
2. **RBAC Consistency**: `require_roles(...)` in `backend/app/core/security.py` accepts `*allowed_roles` variadic arguments (`require_roles("fpo_staff", "expert", "admin")`).
3. **Sensitive Data & Banking Safety**: IVR never requests UPI PINs, bank passwords, OTPs, or card details. Balance inquiries, pre-order confirmations, and listing cancellations require caller phone match + valid 4-digit IVR PIN (with attempt lockout).
4. **Honest Provider Mode**: Without live Twilio/Exotel/MSG91/Kaleyra keys, backend exposes `SIMULATOR_MODE` / `PROVIDER_NOT_CONFIGURED` and persists genuine database records rather than claiming a real PSTN call or carrier SMS was transmitted.
