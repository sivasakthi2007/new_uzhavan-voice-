"""Dataset Ingestion, Validation, Deduplication & Speaker-Split Pipeline for Kural AI."""
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


DATASET_CATALOG: List[Dict[str, Any]] = [
    {
        "id": "ai4bharat/IndicVoices",
        "language": "ta",
        "license": "CC-BY-4.0",
        "gated": True,
        "requires_hf_token": True,
        "intended_usage": "Spontaneous & conversational Tamil ASR evaluation / domain adaptation",
        "status": "cataloged_gated_awaiting_token",
    },
    {
        "id": "ai4bharat/Kathbath",
        "language": "ta",
        "license": "CC-BY-4.0",
        "gated": True,
        "requires_hf_token": True,
        "intended_usage": "Clean read Tamil ASR benchmarking",
        "status": "cataloged_gated_awaiting_token",
    },
    {
        "id": "mozilla-foundation/common_voice_ta",
        "language": "ta",
        "license": "CC0-1.0",
        "gated": False,
        "requires_hf_token": False,
        "intended_usage": "Pronunciation & read Tamil transcription benchmarking",
        "status": "cataloged_open_streaming_supported",
    },
    {
        "id": "google/fleurs",
        "language": "ta_in",
        "license": "CC-BY-4.0",
        "gated": False,
        "requires_hf_token": False,
        "intended_usage": "Multilingual Tamil speech benchmark",
        "status": "cataloged_open_streaming_supported",
    },
    {
        "id": "zhagaramlabs/tamil-conversational-speech",
        "language": "ta-en-mixed",
        "license": "Custom gated research/commercial agreement",
        "gated": True,
        "requires_hf_token": True,
        "intended_usage": "Tamil conversational & Tanglish code-switching evaluation",
        "status": "cataloged_gated_manual_approval_required",
    },
    {
        "id": "uzhavan360/kural_ai_domain_dataset",
        "language": "ta/tanglish/en",
        "license": "Internal project synthetic text dataset",
        "gated": False,
        "requires_hf_token": False,
        "intended_usage": "Mistake-word correction & intent evaluation (synthetic text only)",
        "status": "active_local",
    },
]

DEFAULT_DOMAIN_DATASET_PATH = Path(__file__).resolve().parents[3] / "data" / "kural_ai_domain_dataset.json"


def load_and_validate_domain_dataset(path: Optional[Path] = None) -> Dict[str, Any]:
    """
    Load the local UZHAVAN360 domain dataset, remove corrupted or duplicate rows,
    and verify strict speaker separation between train/validation/test splits.
    """
    target = path or DEFAULT_DOMAIN_DATASET_PATH
    raw_rows = json.loads(target.read_text(encoding="utf-8"))

    seen_keys = set()
    valid_rows: List[Dict[str, Any]] = []
    removed_corrupt = 0
    removed_duplicates = 0

    for row in raw_rows:
        if not isinstance(row, dict):
            removed_corrupt += 1
            continue
        raw_t = str(row.get("raw_transcript") or "").strip()
        corr_t = str(row.get("corrected_transcript") or "").strip()
        intent = str(row.get("intent") or "").strip()
        split = str(row.get("split") or "").strip()
        if not raw_t or not corr_t or not intent or split not in {"train", "validation", "test"}:
            removed_corrupt += 1
            continue

        dedup_key = (raw_t.lower(), intent, split)
        if dedup_key in seen_keys:
            removed_duplicates += 1
            continue
        seen_keys.add(dedup_key)
        valid_rows.append(row)

    splits: Dict[str, List[Dict[str, Any]]] = {"train": [], "validation": [], "test": []}
    speakers_by_split: Dict[str, set] = {"train": set(), "validation": set(), "test": set()}
    for r in valid_rows:
        sp = r["split"]
        splits[sp].append(r)
        if r.get("speaker_id"):
            speakers_by_split[sp].add(r["speaker_id"])

    speaker_leakage = bool(
        (speakers_by_split["train"] & speakers_by_split["test"])
        or (speakers_by_split["train"] & speakers_by_split["validation"])
        or (speakers_by_split["validation"] & speakers_by_split["test"])
    )

    return {
        "total_loaded": len(raw_rows),
        "valid_count": len(valid_rows),
        "removed_corrupt": removed_corrupt,
        "removed_duplicates": removed_duplicates,
        "speaker_leakage_detected": speaker_leakage,
        "splits": splits,
    }


def check_huggingface_streaming_availability() -> Dict[str, Any]:
    """Honest check of whether the Hugging Face `datasets` package is installed locally."""
    try:
        import datasets  # type: ignore

        return {"available": True, "version": getattr(datasets, "__version__", "unknown")}
    except ImportError:
        return {
            "available": False,
            "reason": "Optional `datasets` package not installed; using local domain dataset and catalog metadata.",
        }
