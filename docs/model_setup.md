# Model & Inference Setup Guide (Qwen3-8B, Tamil ASR, Tamil TTS)

UZHAVAN360 never downloads or runs an 8B parameter model automatically on a developer laptop. Instead, model inference is decoupled and configured via backend environment variables.

## 1. Core NLP Engine: `Qwen/Qwen3-8B`
Model card: https://huggingface.co/Qwen/Qwen3-8B

Run Qwen3-8B on a GPU server (e.g., vLLM, SGLang, Together AI, Fireworks, or Hugging Face Inference Endpoints) exposing an OpenAI-compatible `/v1/chat/completions` endpoint:

```env
NLP_PROVIDER=openai_compatible
NLP_BASE_URL=https://your-inference-endpoint/v1
NLP_MODEL=Qwen/Qwen3-8B
NLP_API_KEY=your_api_key_here
```

### Optional Separate NLP Microservice
To deploy the NLP FastAPI engine on a separate host from the main UZHAVAN360 backend:
```bash
cd backend
uvicorn app.nlp_server:nlp_app --host 0.0.0.0 --port 8001
```
And set `NLP_SERVICE_URL=http://nlp-host:8001` in the main backend `.env`.

When `NLP_BASE_URL` is omitted, UZHAVAN360 starts cleanly using the explicitly labelled `demo_rule_fallback` Tamil/Tanglish analyzer.

## 2. Tamil Speech Recognition (ASR): `lemuralabs/tamil-asr-qwen3`
Model card: https://huggingface.co/lemuralabs/tamil-asr-qwen3

```env
ASR_PROVIDER=huggingface
ASR_MODEL=lemuralabs/tamil-asr-qwen3
ASR_BASE_URL=https://your-asr-endpoint
ASR_API_KEY=your_hf_token
```
When unconfigured, the frontend uses the browser Web Speech API (`ta-IN`) as a fallback if supported, and allows typed Tamil/Tanglish editing without ever fabricating transcripts.

## 3. Tamil Text-to-Speech (TTS): `sulabhkatiyar/indic-tiny-tts-tamil`
Model card: https://huggingface.co/sulabhkatiyar/indic-tiny-tts-tamil

```env
TTS_PROVIDER=huggingface
TTS_MODEL=sulabhkatiyar/indic-tiny-tts-tamil
TTS_BASE_URL=https://your-tts-endpoint
TTS_API_KEY=your_hf_token
```
When unconfigured, browser `speechSynthesis` is used as a clearly labelled fallback.
