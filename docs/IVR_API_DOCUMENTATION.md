# UZHAVAN360 — Unified Voice IVR & Multi-Channel REST API Documentation

All endpoints are mounted under `/api` in `backend/app/api/ivr_multichannel_routes.py`.

---

## 1. Channel Configuration & Identity

- `GET /api/telephony/config`
  - Returns official helpline numbers (`helpline_number`, `missed_call_number`) and honest mode flags (`telephony_mode`: `SIMULATOR_MODE` | `LIVE_PROVIDER`, `sms_mode`).
- `GET /api/ivr/callers/demo-list`
  - Returns preset demo caller identities for the Web Button Phone Simulator (only when `DEMO_AUTH_ENABLED=true` or caller is FPO staff).
- `POST /api/ivr/lookup-caller` *(Roles: `fpo_staff`, `expert`, `admin`)*
  - Body: `{"phone": "+91 98765 43210"}`
  - Normalizes phone (`+91XXXXXXXXXX`) and resolves registered Farmer/Buyer/FPO/Expert identity + masked display number.
- `POST /api/ivr/pin/set` *(Authenticated user)*
  - Body: `{"pin": "1234"}` (4–6 digits; stored hashed in `users.ivr_pin_hash`).
- `POST /api/ivr/pin/verify`
  - Body: `{"session_code": "IVR-...", "pin": "1234"}` (checks attempt lockout limit `IVR_PIN_MAX_ATTEMPTS`).

---

## 2. Stateful Voice IVR Engine

- `POST /api/ivr/call/start`
  - Body: `{"caller_phone": "9876543210", "channel_mode": "simulator", "language": "ta"}`
  - Validates `X-Uzhavan-Signature` when `channel_mode == "pstn_webhook"`.
  - Returns `session_code`, Tamil greeting + main menu `prompt_ta`, `prompt_en`, `menu_options`, and turn `history`.
- `POST /api/ivr/call/input`
  - Body: `{"session_code": "IVR-...", "digit": "3"}` (or multi-digit bags like `"50"`, PIN `"1234"`, `"#"`, `"*"`, `"0"`).
  - Returns updated `current_menu`, `current_step`, Tamil/English prompt, any linked entity IDs (`harvest_listing`, `support_case`, `callback_request`, `pre_order_booking`), and market snapshots.
- `POST /api/ivr/call/end`
  - Body: `{"session_code": "IVR-...", "reason": "caller_hangup"}`
- `GET /api/ivr/sessions` *(Owner sees own sessions; `fpo_staff`/`expert`/`admin` see all)*
- `GET /api/ivr/sessions/{session_code}`

---

## 3. Missed Calls, Unified Callback Queue & Attempts

- `POST /api/telephony/webhooks/missed-call`
  - Deduplicates `provider_event_id` in `telephony_webhook_events` and prevents duplicate open missed-call tickets within 10 minutes.
  - Creates `CallbackRequest`, assigns regional `FpoOfficer`, links a `SupportCase` (if farmer exists), and queues confirmation SMS.
- `GET /api/callbacks` *(Filterable by `callback_status`, `source_channel`; role-scoped)*
- `POST /api/callbacks`
- `PUT /api/callbacks/{callback_id}/assign` *(FPO/Expert/Admin)*
- `PUT /api/callbacks/{callback_id}/status` *(FPO/Expert/Admin)*
- `POST /api/callbacks/{callback_id}/attempts` *(FPO/Expert/Admin)*
  - Body: `{"call_outcome": "resolved|connected|no_answer|busy|switched_off|wrong_number", "duration_seconds": 95, "summary": "...", "escalate_to_case": false}`

---

## 4. SMS Notifications & FPO Multi-Channel Summary

- `GET /api/sms/logs` *(Role-scoped; phone numbers masked)*
- `POST /api/sms/send` *(FPO/Expert/Admin)*
- `POST /api/telephony/webhooks/sms-status` *(Updates `sms_message_logs.delivery_status`)*
- `GET /api/fpo/communications/summary` *(FPO/Expert/Admin)*
  - Consolidated metrics (`total_ivr_calls`, `pending_callbacks`, `missed_calls_total`, `sms_logs_total`, `open_support_cases`), `channel_config`, and active FPO officers list.
