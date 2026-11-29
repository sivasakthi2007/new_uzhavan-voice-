# UZHAVAN360 — REST API Reference

Base URL: `http://localhost:8000` (OpenAPI interactive docs at `/docs`).

## Authentication
- `POST /api/auth/login` — Password authentication (`username`/`phone` + `password`)
- `POST /api/auth/demo-login` — Development demo role selector (`farmer`, `fpo_staff`, `expert`)
- `POST /api/auth/logout` — Revoke active bearer token
- `GET /api/auth/me` — Current user profile + linked `farmer_id`
- `GET /api/auth/demo-accounts` — List seeded demo accounts

## Farmers, Farms, and Crops
- `GET /api/farmers` — List/search farmers (`?search=&village=&crop=`, FPO staff only; farmers see only self)
- `POST /api/farmers` — Create farmer profile + linked user account
- `GET /api/farmers/{id}` / `PUT /api/farmers/{id}`
- `GET /api/farms` / `POST /api/farms` / `PUT /api/farms/{id}`
- `GET /api/crops` / `POST /api/crops` / `PUT /api/crops/{id}`

## NLP, Conversation, Memory, and Knowledge
- `POST /api/nlp/analyze` — Structured Tamil/Tanglish NLP analysis
- `POST /api/nlp/extract` — Entity extraction
- `POST /api/nlp/next-question` — Clarification planning
- `POST /api/nlp/conversation` — Full multi-turn turn (Memory + NLP + RAG + Safety + DB persistence)
- `GET /api/conversations/{id}` — Retrieve full conversation transcript & entities
- `GET /api/memory/{farmer_id}` — Retrieve isolated Farm Memory & timeline
- `POST /api/memory/retrieve` / `POST /api/memory/save`
- `POST /api/knowledge/search` / `GET /api/knowledge/documents` / `POST /api/knowledge/reindex`

## Support Cases & Experts
- `GET /api/cases` (`?status=&search=&farmer_id=`)
- `POST /api/cases` — Create persistent support case
- `GET /api/cases/{id}` / `PUT /api/cases/{id}`
- `POST /api/cases/{id}/updates` — Add farmer follow-up, internal note, or expert advice
- `POST /api/cases/{id}/assign` — Assign agricultural expert
- `GET /api/experts` / `POST /api/experts` / `PUT /api/experts/{id}`

## Ecosystem, Voice, and Health
- `GET /api/dashboard/overview` — Real DB metrics & charts
- `GET /api/aggregation` / `POST /api/aggregation` / `PUT /api/aggregation/{id}`
- `GET /api/buyers` / `POST /api/buyers`
- `GET /api/buyer-requirements` / `POST /api/buyer-requirements`
- `GET /api/orders` / `POST /api/orders` / `PUT /api/orders/{id}`
- `GET /api/payments` / `PUT /api/payments/{id}`
- `GET /api/vlink` / `POST /api/vlink/sync-retry`
- `GET /api/voice/capabilities` / `POST /api/voice/transcribe` / `POST /api/voice/synthesize`
- `GET /api/health`
