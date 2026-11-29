# UZHAVAN360 — Kural AI Mistake Correction Architecture

**Date:** 2026-11-29  
**Pipeline:** `Microphone → Audio Capture → ASR → Original Transcript → 5-Layer Mistake Correction → Context Resolution → Intent Recognition → Existing Tool → Response → Tamil TTS`

## 5-Layer Correction Engine ([mistake_corrector.py](file:///c:/Users/sivas/OneDrive/Desktop/uzhavan_upgraded/backend/app/services/jarvis/mistake_corrector.py))
1. **Layer A (Normalization)**: Unicode NFC, punctuation cleanup, disfluency removal (`uh`, `um`, `hmm`, `வந்து`), duplicate-word collapsing. Always preserves `original_transcript` separately.
2. **Layer B (Domain & Dynamic Vocabulary)**: Canonical crops, inputs, equipment, units, UZHAVAN360 feature names, and verified locations.
3. **Layer C (Fuzzy & Phonetic Matching)**: Damerau-Levenshtein edit distance (`<= 1`), `SequenceMatcher` ratio, and phonetic skeletons (`ph→f`, `oo→u`, `ee→i`, `aa→a`).
4. **Layer D (Semantic Understanding)**: Connected to `resolve_smart_intent` (`"Enakku nel vikka venum"`, `"Nel listing podu"` → `CREATE_HARVEST_LISTING`).
5. **Layer E (Context-Aware Safety)**: Context-gated corrections (e.g., `"My form"` → `"My Farm"` only in farm/nav context; `"Spiderman"` remains untouched; numeric quantities, prices, dates, and order selections are never silently mutated; Category C actions always require explicit confirmation).
