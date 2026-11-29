# UZHAVAN360 — Dataset & Model Evaluation Research

This directory documents candidate speech and agricultural datasets and models evaluated for **UZHAVAN360**.

## Governance & Research Rules

1. **Inspect Licenses First**: Verify license compatibility (Apache-2.0, CC-BY-4.0, CC-BY-NC, custom gated terms) before downloading or redistributing any dataset or model weights.
2. **Inspect Size Before Downloading**: Do not download multi-gigabyte audio/text corpora or 8B models onto developer laptops unnecessarily. Inspect Hugging Face dataset cards and streaming metadata first.
3. **Respect Access Restrictions & PII**: Never expose personal farmer phone numbers, names, or audio PII in public repositories or logs.
4. **Separate Training & Evaluation Data**: Keep `evaluation/test_cases/` strictly isolated from any future training/adaptation splits.
5. **Do Not Treat Benchmarks as Authoritative Advice**: Benchmark datasets (e.g., KCC Q&A) must never be served directly as authoritative farmer guidance. Authoritative guidance comes only from verified TNAU/ICAR/Govt extension documents in `knowledge_base/`.
6. **Evaluate Inference Before Fine-Tuning**: Always benchmark `Qwen/Qwen3-8B` zero-shot / prompt-engineered inference with RAG and Farm Memory first, log real failure patterns, and only then consider targeted LoRA/SFT adaptation if needed.

---

## Candidate Models & Datasets

| Asset | Type | Purpose in UZHAVAN360 | Research Status |
|---|---|---|---|
| `Qwen/Qwen3-8B` | LLM (8B) | Primary Tamil/Tanglish NLP intent, entity extraction, clarification | Configured via `NLP_BASE_URL` OpenAI-compatible API; demo rule fallback active when unconfigured |
| `lemuralabs/tamil-asr-qwen3` | ASR | Tamil spoken agriculture transcription | Configured via `ASR_BASE_URL`; browser Web Speech API fallback when unconfigured |
| `sulabhkatiyar/indic-tiny-tts-tamil` | TTS | Tamil voice synthesis | Configured via `TTS_BASE_URL`; browser `speechSynthesis` fallback when unconfigured |
| `SPRINGLab/IndicVoices-R_Tamil` | Speech Corpus | Evaluating Tamil rural/colloquial ASR robustness | Metadata cataloged; inspect HF card & license before streaming eval |
| `ai4bharat/IndicVoices` | Multilingual Speech | Cross-dialect Tamil/Indian acoustic evaluation | Metadata cataloged; gated/terms check required before download |
| `vicharanashala/ajrasakha-dataset-v1` | Agricultural Q&A | Studying real farmer query phrasing & intent patterns | Metadata cataloged; do not use unverified answers as authoritative guidance |
| `sthanika-ai/Indic-KCC-Agri-Advisory-Benchmark` | Agri Benchmark | Offline evaluation of advisory quality & safety | Metadata cataloged; held-out benchmark only, never training data |
