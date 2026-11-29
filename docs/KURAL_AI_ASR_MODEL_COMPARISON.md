# UZHAVAN360 — Kural AI ASR Model Comparison

**Date:** 2026-11-29  
**Adapter Module:** [voice_service.py](file:///c:/Users/sivas/OneDrive/Desktop/uzhavan_upgraded/backend/app/services/voice/voice_service.py) (`transcribe_audio_candidates`)

| Candidate Model / Provider | Tamil Recognition | Tanglish / Mixed | License | Hardware / Deployment | Status in UZHAVAN360 |
|---|---|---|---|---|---|
| **AI4Bharat IndicConformer Tamil (`ai4bharat/indicconformer_stt_ta_hybrid_ctc_rnnt_large`)** | Strong Tamil STT (hybrid CTC+RNNT) | Limited to Tamil script unless paired with multilingual model | **MIT License** (gated HF download) | GPU server (`AI4Bharat NeMo`) | Supported via `ASR_BASE_URL` + `ASR_PROVIDER`; awaits GPU endpoint |
| **`lemuralabs/tamil-asr-qwen3`** | Tamil + Tanglish capable | Designed for Tamil-English code-mixing | Open weights (check HF card) | GPU inference server | Configured candidate (`ASR_MODEL`); awaits `ASR_BASE_URL` |
| **Browser Web Speech API (`ta-IN` / `en-IN`)** | Available in Chromium; varies by OS/network | `en-IN` handles Tanglish better than `ta-IN` | Built-in browser API | 0 server GPU | **Active Fallback** when `ASR_BASE_URL` is unset |

**Architecture:** `Audio Input → WebRTC AEC/NS/AGC → ASR Provider → Transcript Candidates → 5-Layer MistakeCorrectionEngine → JarvisIntelligenceService`
