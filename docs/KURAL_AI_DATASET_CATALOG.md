# UZHAVAN360 — Kural AI Speech Dataset Catalog

**Date:** 2026-11-29  
**Pipeline Module:** [dataset_pipeline.py](file:///c:/Users/sivas/OneDrive/Desktop/uzhavan_upgraded/backend/app/services/jarvis/dataset_pipeline.py)

| Dataset | Source URL / Repo | Language | License | Access Restrictions | Intended Usage | Integration Status |
|---|---|---|---|---|---|---|
| **AI4Bharat IndicVoices** | `ai4bharat/IndicVoices` (Hugging Face) | Tamil (`ta`) + 21 Indic languages | **CC-BY-4.0** | **Gated** — requires HF account, accepting terms & `HF_TOKEN` | Natural/spontaneous Tamil speech & regional variation benchmarking | Cataloged in `DATASET_CATALOG`; awaits `HF_TOKEN` & `datasets` library |
| **AI4Bharat Kathbath** | `ai4bharat/Kathbath` (Hugging Face) | Tamil (`ta`) | **CC-BY-4.0** | **Gated** — requires HF account, accepting terms & `HF_TOKEN` | Clean read Tamil ASR benchmarking | Cataloged in `DATASET_CATALOG`; awaits `HF_TOKEN` & `datasets` library |
| **Mozilla Common Voice Tamil** | `mozilla-foundation/common_voice_ta` | Tamil (`ta`) | **CC0-1.0** (Public Domain) | Open (no gated approval) | Read Tamil pronunciation & transcription evaluation | Cataloged in `DATASET_CATALOG`; streaming supported via `datasets` |
| **Google FLEURS Tamil** | `google/fleurs` (`ta_in`) | Tamil (`ta_in`) | **CC-BY-4.0** | Open | Multilingual Tamil speech benchmark | Cataloged in `DATASET_CATALOG`; streaming supported via `datasets` |
| **Zhagaram Tamil Conversational** | `zhagaramlabs/tamil-conversational-speech` | Tamil / Tanglish code-mixed | **Custom gated agreement** | **Gated** — manual review & approval form on HF | Conversational Tamil & Tanglish code-switching evaluation | Cataloged in `DATASET_CATALOG`; respects gated access |
| **UZHAVAN360 Kural AI Domain Dataset** | [kural_ai_domain_dataset.json](file:///c:/Users/sivas/OneDrive/Desktop/uzhavan_upgraded/backend/data/kural_ai_domain_dataset.json) | Tamil, Tanglish, English (`16` validated rows) | Internal project synthetic text dataset | None (`source="synthetic_text_variation"`) | Reproducible mistake-word correction & intent ablation (`train`/`validation`/`test` speaker-separated) | **Active & Verified** |
