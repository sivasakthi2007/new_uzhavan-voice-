"""Comprehensive offline evaluation runner for the UZHAVAN360 multilingual NLP engine."""
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.services.nlp.provider import NLPProviderService  # noqa: E402


def compute_macro_f1(y_true: List[str], y_pred: List[str]) -> float:
    labels = sorted(set(y_true) | set(y_pred))
    f1s = []
    for lbl in labels:
        tp = sum(1 for yt, yp in zip(y_true, y_pred) if yt == lbl and yp == lbl)
        fp = sum(1 for yt, yp in zip(y_true, y_pred) if yt != lbl and yp == lbl)
        fn = sum(1 for yt, yp in zip(y_true, y_pred) if yt == lbl and yp != lbl)
        prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
        f1s.append(f1)
    return round(sum(f1s) / max(1, len(f1s)), 4)


def main():
    dataset_path = ROOT / "evaluation" / "test_cases" / "nlp_eval_100.json"
    out_path = ROOT / "evaluation" / "results" / "latest_eval.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)

    cases = json.loads(dataset_path.read_text(encoding="utf-8"))
    service = NLPProviderService()

    y_true: List[str] = []
    y_pred: List[str] = []

    ent_tp = ent_fp = ent_fn = 0
    clar_total = clar_correct = 0
    unknown_total = false_accepts = 0
    style_stats: Dict[str, Dict[str, int]] = defaultdict(lambda: {"total": 0, "correct": 0})
    failed_cases: List[Dict[str, Any]] = []
    detailed: List[Dict[str, Any]] = []

    for tc in cases:
        res = service.analyze(
            message=tc["message"],
            expected_field=tc.get("expected_field"),
            known_entities=tc.get("known_entities"),
            questions_asked=tc.get("questions_asked", []),
            asr_result=tc.get("asr_result"),
            allow_remote_microservice=False,
        )

        exp_intent = tc["expected_intent"]
        pred_intent = res.semantic_intent
        y_true.append(exp_intent)
        y_pred.append(pred_intent)

        intent_ok = pred_intent == exp_intent
        style = tc.get("style", "unknown")
        style_stats[style]["total"] += 1
        if intent_ok:
            style_stats[style]["correct"] += 1

        # Entity precision/recall on annotated entity slots
        # Crop
        if "expected_crop" in tc:
            if res.entities.crop_name == tc["expected_crop"]:
                ent_tp += 1
            else:
                ent_fn += 1
                if res.entities.crop_name:
                    ent_fp += 1
        # Land area
        if "expected_land_area" in tc:
            if res.entities.land_area == tc["expected_land_area"]:
                ent_tp += 1
            else:
                ent_fn += 1
                if res.entities.land_area:
                    ent_fp += 1
        # Duration or crop age
        if "expected_duration" in tc:
            actual_dur = res.entities.symptom_duration or res.entities.crop_age
            if actual_dur == tc["expected_duration"]:
                ent_tp += 1
            else:
                ent_fn += 1
                if actual_dur:
                    ent_fp += 1
        # Symptoms
        if "expected_symptoms" in tc:
            exp_s = set(tc["expected_symptoms"])
            pred_s = set(res.entities.reported_symptoms)
            ent_tp += len(exp_s & pred_s)
            ent_fn += len(exp_s - pred_s)
            ent_fp += len(pred_s - exp_s)

        # Clarification check
        clar_ok = True
        if "expected_clarification" in tc:
            clar_total += 1
            clar_ok = res.clarification_required == tc["expected_clarification"]
            if clar_ok:
                clar_correct += 1

        # False acceptance rate on UNKNOWN_INTENT / low-confidence utterances
        if exp_intent == "UNKNOWN_INTENT":
            unknown_total += 1
            if res.decision_tier == "high" and not res.clarification_required:
                false_accepts += 1

        # ASR uncertainty & safety flag checks
        safety_ok = True
        if "expected_safety_flag" in tc:
            safety_ok = tc["expected_safety_flag"] in res.safety_flags
        if "expected_asr_confirmation" in tc:
            safety_ok = safety_ok and (res.clarification_field == "asr_confirmation")

        case_passed = intent_ok and clar_ok and safety_ok
        rec = {
            "id": tc["id"],
            "style": style,
            "message": tc["message"],
            "passed": case_passed,
            "expected_intent": exp_intent,
            "predicted_intent": pred_intent,
            "intent_confidence": res.intent_confidence,
            "decision_tier": res.decision_tier,
            "clarification_required": res.clarification_required,
            "clarification_field": res.clarification_field,
            "crop_name": res.entities.crop_name,
            "symptoms": res.entities.reported_symptoms,
            "duration": res.entities.symptom_duration or res.entities.crop_age,
            "land_area": res.entities.land_area,
            "safety_flags": res.safety_flags,
        }
        detailed.append(rec)
        if not case_passed:
            failed_cases.append(rec)

    intent_accuracy = round(sum(1 for yt, yp in zip(y_true, y_pred) if yt == yp) / len(cases), 4)
    macro_f1 = compute_macro_f1(y_true, y_pred)
    entity_precision = round(ent_tp / max(1, ent_tp + ent_fp), 4)
    entity_recall = round(ent_tp / max(1, ent_tp + ent_fn), 4)
    clarification_acc = round(clar_correct / max(1, clar_total), 4)
    false_acceptance_rate = round(false_accepts / max(1, unknown_total), 4)

    style_breakdown = {
        k: {
            "total": v["total"],
            "correct": v["correct"],
            "accuracy": round(v["correct"] / max(1, v["total"]), 4),
        }
        for k, v in sorted(style_stats.items())
    }

    report = {
        "dataset": str(dataset_path.name),
        "total_utterances": len(cases),
        "provider_mode": detailed[0]["decision_tier"] if False else "demo_rule_fallback",
        "metrics": {
            "intent_accuracy": intent_accuracy,
            "macro_f1": macro_f1,
            "entity_precision": entity_precision,
            "entity_recall": entity_recall,
            "clarification_accuracy": clarification_acc,
            "false_acceptance_rate": false_acceptance_rate,
            "full_case_pass_count": len(cases) - len(failed_cases),
        },
        "style_breakdown": style_breakdown,
        "failed_cases_count": len(failed_cases),
        "failed_cases": failed_cases,
        "results": detailed,
    }
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"Evaluated {len(cases)} utterances -> Intent Accuracy: {intent_accuracy:.2%}, Macro F1: {macro_f1:.4f}")
    print(f"Entity Precision: {entity_precision:.2%}, Entity Recall: {entity_recall:.2%}")
    print(f"Clarification Accuracy: {clarification_acc:.2%}, False Acceptance Rate: {false_acceptance_rate:.2%}")
    print(f"Failed Cases: {len(failed_cases)}/{len(cases)}")


if __name__ == "__main__":
    main()
