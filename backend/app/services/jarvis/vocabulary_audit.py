"""Live Codebase Vocabulary Discovery & Audit Scanner for UZHAVAN360."""
from pathlib import Path
import re
from typing import Any, Dict, List, Set

from app.services.jarvis.word_intelligence import WORD_INTELLIGENCE_MAP


REPO_ROOT = Path(__file__).resolve().parents[4]


def scan_codebase_vocabulary() -> Dict[str, Any]:
    """
    Scan actual frontend routes, i18n navigation/action labels, and backend ORM entities
    to discover real UZHAVAN360 terms and measure mapping coverage.
    """
    discovered_routes: Set[str] = set()
    discovered_entities: Set[str] = set()
    discovered_labels: Set[str] = set()

    app_jsx = REPO_ROOT / "frontend" / "src" / "App.jsx"
    if app_jsx.exists():
        text = app_jsx.read_text(encoding="utf-8", errors="ignore")
        for m in re.findall(r'path="([^"]+)"', text):
            if m != "*":
                discovered_routes.add(m)

    i18n_js = REPO_ROOT / "frontend" / "src" / "utils" / "i18n.js"
    if i18n_js.exists():
        text = i18n_js.read_text(encoding="utf-8", errors="ignore")
        for m in re.findall(r"([a-zA-Z_]+)\s*:\s*'([^']{2,45})'", text):
            discovered_labels.add(m[1].strip())

    entities_py = REPO_ROOT / "backend" / "app" / "models" / "entities.py"
    if entities_py.exists():
        text = entities_py.read_text(encoding="utf-8", errors="ignore")
        for cls_name in re.findall(r"^class\s+([A-Za-z0-9_]+)\(Base\):", text, flags=re.MULTILINE):
            discovered_entities.add(cls_name)

    # Check coverage against WORD_INTELLIGENCE_MAP
    all_mapped_tokens: Set[str] = set()
    for entry in WORD_INTELLIGENCE_MAP.values():
        all_mapped_tokens.add(entry["canonical_term"].lower())
        for field in ("related_words", "synonyms", "en", "tanglish", "ta", "common_errors", "phonetic_variants"):
            for v in entry.get(field, []):
                all_mapped_tokens.add(v.lower())

    mapped_entities: List[str] = []
    unmapped_entities: List[str] = []
    for ent in sorted(discovered_entities):
        # Split CamelCase ("HarvestListing" -> "harvest listing")
        spaced = re.sub(r"([a-z])([A-Z])", r"\1 \2", ent).lower()
        parts = spaced.split()
        if spaced in all_mapped_tokens or any(p in all_mapped_tokens for p in parts):
            mapped_entities.append(ent)
        else:
            unmapped_entities.append(ent)

    return {
        "discovered_routes_count": len(discovered_routes),
        "discovered_entities_count": len(discovered_entities),
        "discovered_i18n_labels_count": len(discovered_labels),
        "total_discovered_terms": len(discovered_routes) + len(discovered_entities) + len(discovered_labels),
        "canonical_intelligence_entries": len(WORD_INTELLIGENCE_MAP),
        "mapped_entities": mapped_entities,
        "unmapped_entities": unmapped_entities,
        "routes": sorted(discovered_routes),
    }
