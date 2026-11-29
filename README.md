# UZHAVAN360 (உழவன்360)
### *The farmer speaks. The system remembers. The FPO coordinates. The ecosystem connects.*

**UZHAVAN360** is a Tamil-first, voice-first agricultural intelligence and FPO coordination platform built for small and marginal farmers.

- **Layer 1 — Vivasayi Kural (Voice Intelligence)**: Natural Tamil, colloquial Tamil, and Tanglish understanding, multi-turn clarification, persistent per-farmer Farm Memory, verified TNAU/ICAR Retrieval-Augmented Generation (RAG), and agricultural safety guardrails.
- **Layer 2 — UZHAVAN360 Operations**: Farmer & farm records, persistent support cases, expert coordination, crop aggregation, buyer connect, orders & logistics, payment tracking, and V-LINK offline readiness.

---

## Project Structure

- `frontend/` — React + Vite + Tailwind CSS + React Router + Lucide React (`Inter` & `Noto Sans Tamil`)
- `backend/` — Python + FastAPI + Pydantic + SQLAlchemy + SQLite (PostgreSQL/Supabase ready)
- `backend/migrations/` — SQLite/SQL relational schema migrations (21 tables)
- `knowledge_base/` — Verified TNAU / ICAR / Government of Tamil Nadu agricultural advisories
- `datasets/` — Speech & agricultural dataset/model research catalog
- `evaluation/` — Tamil/Tanglish NLP evaluation test suite and runner
- `docs/` — Architecture, API, and model setup documentation

---

## Quick Start (Local Development — Zero API Keys Required)

### 1. Environment Setup
Copy `.env.example` to `.env` (optional; works out-of-the-box with safe defaults):
```bash
cp .env.example .env
```

### 2. Start Backend (FastAPI + SQLite)
On Windows PowerShell (from `backend/`):
```powershell
cd backend
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m uvicorn app.main:app --reload --port 8000
```
*(If `uv` was used on Windows: `.venv\Scripts\python -m uvicorn app.main:app --reload --port 8000`)*

On macOS / Linux:
```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --reload --port 8000
```

Verify backend health: `http://localhost:8000/api/health` and Swagger docs: `http://localhost:8000/docs`.

### 3. Start Frontend (React + Vite)
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

---

## Running Automated Tests & NLP Evaluation

### Backend End-to-End Test Suite
```powershell
cd backend
.venv\Scripts\python -m pytest -v
```

### Offline NLP Evaluation
```powershell
backend\.venv\Scripts\python evaluation\run_eval.py
```

---

## Deployment Instructions

### GitHub Setup
```bash
git init
git add .
git commit -m "Initial UZHAVAN360 full-stack application"
git branch -M main
git remote add origin https://github.com/<your-org>/uzhavan360.git
git push -u origin main
```

### Frontend Deployment (Vercel)
1. Import the GitHub repository in Vercel and set **Root Directory** to `frontend`.
2. Framework Preset: **Vite** (`npm run build`, output directory `dist`).
3. Add environment variable:
   - `VITE_API_BASE_URL=https://<your-backend-domain>/api`
4. `frontend/vercel.json` handles React Router SPA rewrites automatically.

### Backend Hosting (Render / Railway / Fly.io / Cloud Run)
1. Set root directory to `backend` and start command:
   `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
2. Set production environment variables:
   - `APP_ENV=production`
   - `SECRET_KEY=<strong-random-secret>`
   - `DATABASE_URL=postgresql+psycopg://...` (for PostgreSQL / Supabase)
   - `DEMO_AUTH_ENABLED=false` (recommended for production)
   - `CORS_ORIGINS=https://<your-vercel-app>.vercel.app`
   - `NLP_PROVIDER=openai_compatible`, `NLP_BASE_URL=...`, `NLP_MODEL=Qwen/Qwen3-8B`, `NLP_API_KEY=...`

### Database Backup Guidance
- **SQLite (local dev)**: Back up `backend/data/uzhavan360.db` using `sqlite3 uzhavan360.db ".backup 'backup.db'"` while WAL mode is active.
- **PostgreSQL (production)**: Schedule automated `pg_dump` or managed Supabase daily snapshots.

---

## Known Limitations (Documented Honestly)
1. **Local NLP Rule Fallback**: Without an external `NLP_BASE_URL` serving `Qwen/Qwen3-8B`, the system runs a deterministic + fuzzy Tamil/Tanglish rule engine (`demo_rule_fallback`), which is clearly labelled in both API payloads and the UI.
2. **Browser Speech Fallback**: Without configured `ASR_BASE_URL` (`lemuralabs/tamil-asr-qwen3`) and `TTS_BASE_URL` (`sulabhkatiyar/indic-tiny-tts-tamil`), voice capture and playback depend on browser Web Speech API support (primarily Chromium-based browsers).
3. **V-LINK Local-Only Mode**: When running SQLite without `REMOTE_SYNC_URL`, `sync_records` are persisted locally only; cross-device cloud sync is disabled and not simulated.
4. **Payment Tracking Only**: The payments module records settlement status and transaction references without executing real UPI/NEFT bank transfers.
5. **Demo Authentication**: The Welcome screen includes a development role selector (`DEMO_AUTH_ENABLED=true`) for evaluation alongside password authentication; disable it in production.

## Future Roadmap
- Deploy `Qwen/Qwen3-8B` via vLLM/TGI and benchmark against `evaluation/test_cases/` and `sthanika-ai/Indic-KCC-Agri-Advisory-Benchmark`.
- Connect `lemuralabs/tamil-asr-qwen3` and `sulabhkatiyar/indic-tiny-tts-tamil` inference endpoints for offline-tolerant rural Tamil voice quality.
- Enable PostgreSQL / Supabase sync worker for V-LINK multi-device field agent synchronization.
- Add image upload & expert annotation on support cases.
