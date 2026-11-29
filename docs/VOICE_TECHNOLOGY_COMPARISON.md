# UZHAVAN360 — Voice, Audio, AI & Telephony Technology Comparison (Phase 1)

**Document Date:** 2026-11-29  
**Purpose:** Honest evaluation of existing technologies for Tamil-first, noise-resilient, application-wide voice control and button-phone IVR without fabricating capabilities or installing heavy unverified dependencies.

---

## 1. Conversational AI, Tamil ASR & Tamil TTS Comparison

| Technology / Candidate | Tamil ASR / Understanding | Tanglish (Code-Mixed) | Noise Robustness | Tamil TTS Quality | Streaming & Latency | Cost & Licensing | Hardware / Deployment | Offline Support | Integration with UZHAVAN360 |
|---|---|---|---|---|---|---|---|---|---|
| **Browser Web Speech API (`SpeechRecognition`) + `speechSynthesis`** | Supported (`ta-IN`, `en-IN`) in Chromium browsers; recognition quality varies by browser/OS | Moderate; often splits Tanglish words into English/Tamil phonetics | Relies on browser WebRTC NS + Google cloud speech backend | Robotic/OS-dependent (`ta-IN` voice may be missing on some Linux/Windows setups) | Streaming interim results; ~300–900 ms | Free, built into browser | Zero server GPU | No (Chromium Web Speech requires internet) | **Already integrated** as honest fallback |
| **`lemuralabs/tamil-asr-qwen3` (Remote Endpoint)** | Designed for Tamil + Tanglish ASR | Strong on Tamil-English code-mixing when hosted | Depends on upstream audio preprocessing (WebRTC NS / VAD) | N/A (ASR only) | Chunked HTTP/WS (~400–1200 ms depending on GPU) | Open weights (check HF model card license); GPU hosting cost | Requires GPU inference server (e.g. vLLM/HF) | Only if self-hosted on local GPU | **Already wired** via `ASR_BASE_URL` |
| **`sulabhkatiyar/indic-tiny-tts-tamil` (Remote Endpoint)** | N/A (TTS only) | Handles Tamil script best; Tanglish needs transliteration/normalization first | N/A | Natural neural Tamil prosody when hosted | Fast (~200–600 ms) | Open weights; low server cost | CPU or small GPU | Only if self-hosted | **Already wired** via `TTS_BASE_URL` |
| **OpenAI Realtime API (`gpt-4o-realtime-preview`)** | Good multilingual ASR + native speech-to-speech | Good Tanglish & mixed Tamil-English | Built-in `near_field` / `far_field` input noise reduction + semantic VAD | Natural prosody, though Tamil accent varies | True WebRTC/WebSocket streaming (<500 ms) | Paid per audio minute/token; proprietary API | Zero local GPU; requires API key & internet | No | Configurable adapter option when `OPENAI_API_KEY` is provided |
| **Qwen/Qwen3-8B (OpenAI-compatible) + Deterministic Tamil/Tanglish Pipeline** | N/A (NLP/Tool-calling layer) | **Strong** when paired with `TamilTanglishNormalizer` + agricultural vocabulary | N/A (operates on transcript + N-best hypotheses) | N/A | ~250–900 ms for structured JSON/tool selection | Apache 2.0 (Qwen3); self-hosted or API | 16–24 GB VRAM if self-hosted; **0 MB** in deterministic rule fallback | Deterministic rule fallback runs **100% offline locally** | **Primary NLP/Tool-calling engine** |

---

## 2. Audio & Background Noise Processing Comparison

| Layer / Technology | Mechanism | Noise Robustness | Latency | Hardware / Footprint | Risk of Speech Distortion | Recommendation |
|---|---|---|---|---|---|---|
| **Layer A: Browser WebRTC (`echoCancellation`, `noiseSuppression`, `autoGainControl`)** | Native OS/browser DSP via `getUserMedia` constraints | Good baseline for steady pump/fan/room noise | < 10 ms | 0 KB extra bundle; client CPU | Low | **Always enable** and verify via `track.getSettings()` |
| **Layer B: Web Audio API VAD + RMS / Clipping Monitor** | Real-time `AnalyserNode` time-domain RMS, noise-floor calibration, silence threshold | Prevents wind/motor bursts from triggering false turns | < 5 ms | Pure browser JS | None (non-destructive) | **Primary client VAD & quality monitor** |
| **Layer C1: Provider Noise Reduction (`near_field` / `far_field`)** | Server-side denoising inside Realtime/ASR provider | Effective when live provider is configured | 0 extra client latency | Server-side | Low | **Enable when live provider is active** |
| **Layer C2: RNNoise (WASM)** | Recurrent neural noise suppression (~48 kHz frames) | Strong on stationary machinery/wind noise | ~10–20 ms | ~100–200 KB WASM | Moderate if stacked aggressively on top of browser NS | **Optional profile**; do not blindly double-stack with aggressive browser NS |
| **Layer C3: DeepFilterNet** | Deep spectral filtering (Python/Rust/ONNX) | Very strong on non-stationary crowd/tractor noise | ~20–40 ms | Higher CPU / Python server dependency | Can attenuate soft Tamil retroflex/alveolar consonants if over-tuned | **Evaluate offline in Test Lab** before production |

---

## 3. Telephony Provider Comparison (India Button Phone IVR)

| Provider | Indian Numbers | Inbound Voice + DTMF | Audio Streaming / ASR | Call Transfer & Missed Call | SMS (DLT India) | Webhook Security | Status in UZHAVAN360 |
|---|---|---|---|---|---|---|---|
| **Exotel** | Yes (India-native) | Yes (Passthru / Gather) | Stream / Voicebot Applets | Yes (Missed call + Transfer) | Yes (DLT-compliant) | Token / HMAC | Supported via `TELEPHONY_PROVIDER=exotel` |
| **Twilio** | Limited/regulated in India; global virtual numbers | Yes (TwiML `<Gather>`) | `<Connect><Stream>` WebSocket + `<Gather input="speech">` | Yes | Yes (sender ID rules apply) | `X-Twilio-Signature` HMAC-SHA1 | Supported via `TELEPHONY_PROVIDER=twilio` |
| **Local Simulator (`simulator_local`)** | Simulated (`+91-4362-200360/361`) | Full stateful DTMF + text/speech simulation | Simulated turn log | Simulated queue + officer assignment | Logged in `sms_message_logs` (`SIMULATOR_MODE`) | Optional `X-Telephony-Signature` HMAC-SHA256 | **Active default for local dev/testing** |

---

## 4. Final Technology Selection for UZHAVAN360

- **Primary Conversational / Tool-Calling Layer**: UZHAVAN360 Unified `JarvisIntelligenceService` combining deterministic Tamil/Tanglish normalization, agricultural vocabulary registry, confidence-aware extraction, and optional `Qwen/Qwen3-8B` / OpenAI-compatible structured tool calling.
- **Primary ASR**: Configurable remote Tamil ASR (`lemuralabs/tamil-asr-qwen3` or OpenAI-compatible ASR) with **honest Chromium Web Speech API (`ta-IN`/`en-IN`) + typed Tamil/Tanglish fallback** when remote credentials are absent.
- **Primary TTS**: Configurable remote Tamil TTS (`sulabhkatiyar/indic-tiny-tts-tamil`) with **honest browser `speechSynthesis` (`ta-IN`) + visual text fallback** and instant user interruption (`Stop`).
- **Audio Processing Strategy**: Layer A (WebRTC AEC/NS/AGC verified via `track.getSettings()`) + Layer B (Web Audio RMS/Clipping/VAD with 5 user-selectable environment profiles) + Layer C (optional provider-side noise reduction when configured; never double-stacked blindly).
- **Telephony Strategy**: Provider-agnostic `telephony/provider.py` + `IvrEngine` sharing the exact same backend domain services & database as Smartphone JARVIS, defaulting honestly to `SIMULATOR_MODE`.
