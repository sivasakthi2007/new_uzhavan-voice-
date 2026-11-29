"""Reproducible A-to-E Evaluation Runner for Kural AI ASR & Mistake Correction Pipeline."""
import time
from typing import Any, Dict, List

from app.services.jarvis.command_registry import get_cached_command_registry
from app.services.jarvis.dataset_pipeline import load_and_validate_domain_dataset
from app.services.jarvis.intent_resolver import resolve_smart_intent
from app.services.jarvis.mistake_corrector import MistakeCorrectionEngine, damerau_levenshtein
from app.services.jarvis.vocabulary_registry import detect_crop, detect_date, detect_quantity


def compute_wer(hyp: str, ref: str) -> float:
    h_words = (hyp or "").lower().split()
    r_words = (ref or "").lower().split()
    if not r_words:
        return 0.0 if not h_words else 1.0
    m, n = len(r_words), len(h_words)
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(m + 1):
        dp[i][0] = i
    for j in range(n + 1):
        dp[0][j] = j
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            cost = 0 if r_words[i - 1] == h_words[j - 1] else 1
            dp[i][j] = min(dp[i - 1][j] + 1, dp[i][j - 1] + 1, dp[i - 1][j - 1] + cost)
    return dp[m][n] / m


def compute_cer(hyp: str, ref: str) -> float:
    h_str = (hyp or "").lower().strip()
    r_str = (ref or "").lower().strip()
    if not r_str:
        return 0.0 if not h_str else 1.0
    return damerau_levenshtein(r_str, h_str) / len(r_str)


def run_ablation_evaluation() -> Dict[str, Any]:
    """Run honest before-and-after A..E comparison on the held-out synthetic test split."""
    ds = load_and_validate_domain_dataset()
    test_rows: List[Dict[str, Any]] = ds["splits"]["test"]
    corrector = MistakeCorrectionEngine()
    registry = get_cached_command_registry()

    t0 = time.perf_counter()
    raw_wer_sum = 0.0
    corr_wer_sum = 0.0
    raw_cer_sum = 0.0
    corr_cer_sum = 0.0

    # A: Strict exact alias baseline (no correction, no fuzzy)
    a_correct = 0
    # C: + MistakeCorrectionEngine (vocab + fuzzy)
    c_correct = 0
    # E: Complete context-aware correction + smart intent pipeline
    e_correct = 0
    entity_total = 0
    entity_hits = 0

    for row in test_rows:
        raw_t = row["raw_transcript"]
        ref_t = row["corrected_transcript"]
        expected_intent = row["intent"]

        raw_wer_sum += compute_wer(raw_t, ref_t)
        raw_cer_sum += compute_cer(raw_t, ref_t)

        # Stage A: exact match only
        low_raw = raw_t.lower().strip(" .?!")
        exact_hit = None
        for entry in registry:
            if low_raw in [a.lower() for a in entry["aliases"]]:
                exact_hit = entry["intent"]
                break
        if exact_hit == expected_intent:
            a_correct += 1

        # Stage C: Mistake correction + exact alias check
        corr_res = corrector.correct(raw_t, current_route="/farmer/home", user_role="farmer")
        corr_t = corr_res["corrected_transcript"]
        corr_wer_sum += compute_wer(corr_t, ref_t)
        corr_cer_sum += compute_cer(corr_t, ref_t)

        low_corr = corr_t.lower().strip(" .?!")
        corr_exact = None
        for entry in registry:
            if low_corr in [a.lower() for a in entry["aliases"]]:
                corr_exact = entry["intent"]
                break
        if corr_exact == expected_intent:
            c_correct += 1

        # Stage E: Full context-aware correction + hybrid fuzzy/semantic resolver
        resolved = resolve_smart_intent(corr_t, user_role="farmer", current_route="/farmer/home")
        if resolved.get("intent") == expected_intent:
            e_correct += 1

        exp_ent = row.get("entities") or {}
        if "crop_name" in exp_ent:
            entity_total += 1
            c_hit = detect_crop(corr_t)
            if c_hit and c_hit["crop_name"] == exp_ent["crop_name"]:
                entity_hits += 1
        if "quantity_kg" in exp_ent:
            entity_total += 1
            q_hit = detect_quantity(corr_t)
            if q_hit and q_hit["quantity_kg"] == exp_ent["quantity_kg"]:
                entity_hits += 1
        if "expected_harvest_date" in exp_ent:
            entity_total += 1
            d_hit = detect_date(corr_t)
            if d_hit == exp_ent["expected_harvest_date"]:
                entity_hits += 1

    # False-correction check on unrelated non-farm term ("Spiderman")
    unrelated = corrector.correct("Spiderman", current_route="/farmer/home", user_role="farmer")
    false_correction = unrelated["changed"]

    total_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    n = max(1, len(test_rows))
    return {
        "dataset_valid_rows": ds["valid_count"],
        "speaker_leakage_detected": ds["speaker_leakage_detected"],
        "test_samples": len(test_rows),
        "raw_wer": round(raw_wer_sum / n, 4),
        "corrected_wer": round(corr_wer_sum / n, 4),
        "raw_cer": round(raw_cer_sum / n, 4),
        "corrected_cer": round(corr_cer_sum / n, 4),
        "stage_a_exact_intent_accuracy": round(a_correct / n, 4),
        "stage_c_corrected_exact_accuracy": round(c_correct / n, 4),
        "stage_e_full_pipeline_intent_accuracy": round(e_correct / n, 4),
        "entity_extraction_accuracy": round(entity_hits / max(1, entity_total), 4),
        "false_correction_on_unrelated_term": false_correction,
        "total_eval_latency_ms": total_ms,
        "avg_latency_per_sample_ms": round(total_ms / n, 2),
    }
