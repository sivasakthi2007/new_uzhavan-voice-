# UZHAVAN360 — Kural AI ASR & Correction Evaluation Report

**Date:** 2026-11-29  
**Evaluator:** [evaluation_runner.py](file:///c:/Users/sivas/OneDrive/Desktop/uzhavan_upgraded/backend/app/services/jarvis/evaluation_runner.py) (`test_ablation_evaluation_metrics` in [test_kural_ai_correction_eval.py](file:///c:/Users/sivas/OneDrive/Desktop/uzhavan_upgraded/backend/tests/test_kural_ai_correction_eval.py))

## Measured Results on Held-Out Synthetic Test Split (`10` samples, `0` speaker leakage)

| Metric | Measured Value | Notes |
|---|---|---|
| **Raw WER (Baseline)** | `0.5000` | Uncorrected noisy/misspelled test utterances vs target |
| **Corrected WER (After 5-Layer Engine)** | `0.2917` | **41.7% relative WER reduction** |
| **Raw CER / Corrected CER** | `0.2497` / `0.2520` | Phrase-level canonical expansions (`Nel list` → `Paddy Listing`) |
| **Stage A: Exact Alias Baseline Intent Accuracy** | `0.30` (3/10) | Fails on `"Mai farm open pannu."`, `"Buy sal open pannu."`, `"Ordor status"`, etc. |
| **Stage C: Corrected Exact Alias Accuracy** | `0.20` (2/10) | Exact alias without semantic/fuzzy intent matching |
| **Stage E: Full Context-Aware Correction + Smart Intent Accuracy** | `0.90` (9/10) | **+60 percentage points** over exact baseline |
| **Entity Extraction Accuracy** | `1.00` | Verified on synthetic crop/quantity/date test entities |
| **False Correction Rate on Unrelated Term (`"Spiderman"`)** | `0.00` (`False`) | Unrelated terms are never forced into agricultural words |
| **Evaluation Latency** | `1045.5 ms` total (`104.55 ms/sample`) | Local deterministic pipeline, zero external GPU required |

**Honest Disclosure:** These metrics are measured on the local synthetic text test split (`source="synthetic_text_variation"`), not live recorded audio from IndicVoices/Kathbath/Common Voice (which await `HF_TOKEN` / `datasets` / remote ASR endpoint).
