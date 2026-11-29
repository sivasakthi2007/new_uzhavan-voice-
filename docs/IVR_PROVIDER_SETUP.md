# UZHAVAN360 — Telephony, Missed Call & SMS Provider Setup Guide

UZHAVAN360 ships with a working local **`SIMULATOR_MODE`** so all Voice IVR menus, missed-call callbacks, and SMS template logs can be tested end-to-end without external telecom spend.

When ready to connect real Indian telecom/PSTN providers (Exotel, Ozonetel, Knowlarity, Twilio) or DLT SMS gateways (MSG91, Kaleyra, Gupshup, Textlocal, Twilio), configure the environment variables below in `.env` or `backend/.env`.

---

## 1. Environment Variables (`backend/app/core/config.py`)

```env
# Telephony / Voice IVR & Missed Call
TELEPHONY_PROVIDER=exotel            # simulator_local | twilio | exotel | ozonetel | knowlarity
TELEPHONY_ACCOUNT_SID=your_sid
TELEPHONY_AUTH_TOKEN=your_auth_token
TELEPHONY_WEBHOOK_SECRET=replace-with-strong-hmac-secret
TELEPHONY_HELPLINE_NUMBER=+91-4362-200360
TELEPHONY_MISSED_CALL_NUMBER=+91-4362-200361
IVR_SESSION_TIMEOUT_SECONDS=1800
IVR_PIN_MAX_ATTEMPTS=5

# SMS Gateway
SMS_PROVIDER=msg91                   # simulator_local | twilio | msg91 | kaleyra | gupshup | textlocal
SMS_API_KEY=your_sms_api_key
SMS_SENDER_ID=UZHVAN
```

---

## 2. Webhook Endpoints to Point Your Carrier At

Expose your UZHAVAN360 backend over HTTPS and configure your telephony/SMS provider to sign webhook payloads using `HMAC-SHA256(TELEPHONY_WEBHOOK_SECRET, raw_body)` in the `X-Uzhavan-Signature` header:

1. **Incoming IVR Call Start**:
   `POST /api/ivr/call/start` (`channel_mode="pstn_webhook"`)
2. **DTMF Keypad Input Turn**:
   `POST /api/ivr/call/input`
3. **Call Hangup / Disconnect**:
   `POST /api/ivr/call/end`
4. **Missed Call Webhook**:
   `POST /api/telephony/webhooks/missed-call`
5. **SMS Delivery Receipt Webhook**:
   `POST /api/telephony/webhooks/sms-status`

---

## 3. Compliance Notes for India (TRAI DLT & Privacy)

- Register SMS Sender ID (`UZHVAN`) and Tamil/English DLT templates before switching `SMS_PROVIDER` to live delivery.
- Users can opt out via `users.sms_consent = 0` or `users.voice_consent = 0`; the backend skips outbound SMS cleanly with status `skipped_no_consent`.
- Never enable bank account numbers, UPI PINs, or OTP collection inside IVR prompts.
