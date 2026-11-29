# UZHAVAN360 — Unified Voice IVR & Multi-Channel Support Implementation Status

## 1. Architecture Summary

UZHAVAN360 operates on **One Shared Backend + One Shared SQLite/SQL Database** serving:
1. Smartphone/Web Portal (Farmer, FPO, Buyer, Transporter).
2. Basic Keypad/Button Phone Tamil Voice IVR (`/api/ivr/*` + Web Button Phone Simulator `/farmer/ivr-simulator`).
3. Missed-Call Capture & Callback Queue (`/api/telephony/webhooks/missed-call`, `/api/callbacks/*`).
4. SMS Notifications & Delivery Webhooks (`/api/sms/*`, `/api/telephony/webhooks/sms-status`).
5. FPO Multi-Channel Operations Desk (`/fpo/communications`).

Zero V-LINK UI navigation modules were added anywhere.

---

## 2. Honest Module Verification Matrix

| Module / Capability | Status Classification | Notes |
|---|---|---|
| Phone Normalization & Registered Caller Lookup | **LOCALLY TESTED** | Matches `+91`, `91`, leading `0`, and 10-digit formats against `users`, `farmers`, `buyers`, `fpo_officers`, `experts`. |
| IVR PIN Auth & Lockout (`users.ivr_pin_hash`) | **LOCALLY TESTED** | Enforces 4-digit PIN before protected operations; brute-force lockout after 5 attempts; never requests UPI PIN/bank passwords. |
| Single-Digit DTMF State Machine (`1-9`, `0`, `*`, `#`) | **LOCALLY TESTED & SIMULATOR TESTED** | Full menu hierarchy persisted in `ivr_call_sessions` and `ivr_interaction_logs`. |
| IVR Sell Produce -> Shared `HarvestListing` E2E | **LOCALLY TESTED & SIMULATOR TESTED** | Selling 50 bags of Paddy via IVR persists `2500 kg` `HarvestListing` immediately visible on Market Connect `/api/harvest-listings`. |
| IVR Farm, Buy, Pre-Bookings, Orders, Payments, Market Info, Expert Cases, Local Contacts | **LOCALLY TESTED** | Directly reads/writes shared tables (`crops`, `pre_order_bookings`, `orders`, `payments`, `support_cases`, `fpo_officers`, `local_support_contacts`). |
| Interactive Web Button Phone Simulator (`/farmer/ivr-simulator`) | **LOCALLY TESTED & CHROME VERIFIED** | Connected live to local FastAPI endpoints; Tamil voice text + optional browser `speechSynthesis` fallback. |
| Missed Call Webhook & Callback Queue Lifecycle | **LOCALLY TESTED & SIMULATOR TESTED** | Webhook dedup (`provider_event_id` + 10-min open check), `SupportCase` auto-link, officer assignment, retry scheduling, resolution. |
| SMS Templates, Opt-Out Consent & Delivery Status Webhooks | **LOCALLY TESTED & SIMULATOR TESTED** | Persists honest `simulated_queued` / `provider_not_configured` / `skipped_no_consent` / `delivered` states in `sms_message_logs`. |
| FPO Multi-Channel Operations Desk (`/fpo/communications`) | **LOCALLY TESTED & CHROME VERIFIED** | 7 horizontal tabs (`Overview`, `IVR Calls`, `Missed Calls`, `Callback Queue`, `Support Cases`, `SMS Logs`, `Local Contacts`). |
| Live PSTN / SIP Telephony Trunk (Twilio / Exotel / Ozonetel / Knowlarity) | **AWAITING CREDENTIALS** | Adapter & webhook signature boundary ready (`TELEPHONY_PROVIDER`, `TELEPHONY_WEBHOOK_SECRET`); currently runs honestly in `SIMULATOR_MODE`. |
| Live Carrier DLT / Gateway SMS Dispatch | **AWAITING CREDENTIALS** | Adapter & webhook boundary ready (`SMS_PROVIDER`, `SMS_API_KEY`, `SMS_SENDER_ID`); never fakes real carrier delivery. |
| Real Physical Feature-Phone PSTN Call | **NOT TESTED ON CARRIER PSTN** | Requires external telecom DID/trunk credentials and public webhook URL. |
