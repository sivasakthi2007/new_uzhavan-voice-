# UZHAVAN360 — System Architecture

UZHAVAN360 connects two operational layers on top of a modular Python + FastAPI + SQLAlchemy backend and a responsive React + Tailwind CSS frontend.

## Architectural Layers

1. **Presentation Layer (`frontend/`)**
   - **Farmer Interface (Mobile-First)**: Welcome, Home, My Farm, Vivasayi Kural (Voice + Multi-turn), My Support, Farm Memory, Profile.
   - **FPO Staff Interface (Desktop-First)**: Overview, Farmers, Support Cases, Expert Coordination, Crop Aggregation, Buyer Connect, Orders & Logistics, Payments, V-LINK, Settings.
   - Bilingual Tamil (`Noto Sans Tamil`) and English (`Inter`) UI.

2. **API & Security Boundary (`backend/app/api/`, `backend/app/core/security.py`)**
   - RBAC enforcement (`farmer`, `fpo_staff`, `expert`, `admin`).
   - Strict farmer ownership verification (`verify_farmer_access`): a farmer can never access or mutate another farmer's records.
   - Request size limits, sliding-window rate limiting, and explicit separation between `demo-login` and password login.

3. **Intelligence & Memory Layer (`backend/app/services/`)**
   - **NLP Engine (`services/nlp/` + optional standalone `app/nlp_server.py`)**: Targets `Qwen/Qwen3-8B` via OpenAI-compatible API (`NLP_BASE_URL`), with structured Pydantic validation and an explicitly labelled Tamil/Tanglish/code-mixed rule fallback when unconfigured.
   - **Conversation Engine (`services/conversation/`)**: Multi-turn state machine that asks one clarification question at a time, avoids repeated questions, preserves prior entities, and resumes seamlessly across refreshes.
   - **Farm Memory (`services/memory/`)**: Isolated per-farmer history across farms, crops, conversations, guidance, expert referrals, and support cases.
   - **Knowledge RAG (`services/knowledge/`)**: Ingests verified TNAU / ICAR / Tamil Nadu Agriculture Dept documents from `knowledge_base/documents/`, builds chunks + hashed dense vectors, and performs hybrid cosine+keyword retrieval with strict source attribution.
   - **Agricultural Safety (`services/safety/`)**: Separates farmer-reported symptoms, possible explanations, verified guidance, and expert-confirmed advice; blocks unverified chemical dosages.
   - **Voice Service (`services/voice/`)**: Modular ASR (`lemuralabs/tamil-asr-qwen3`) and TTS (`sulabhkatiyar/indic-tiny-tts-tamil`) adapters with explicit browser speech fallbacks.

4. **Data & Repository Layer (`backend/app/repositories/`, `backend/app/models/`, `backend/migrations/`)**
   - 21 relational tables persisted in SQLite for local development, abstracted behind SQLAlchemy 2.0 repositories so PostgreSQL or Supabase can be introduced by changing `DATABASE_URL`.
