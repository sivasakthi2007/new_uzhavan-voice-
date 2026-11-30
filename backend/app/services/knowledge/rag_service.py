"""Verified Agricultural Knowledge Ingestion, Chunking, Embedding, and Retrieval (RAG)."""
import hashlib
import json
import math
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
from sqlalchemy.orm import Session

from app.core.config import BACKEND_DIR, ROOT_DIR
from app.models.entities import KnowledgeChunk, KnowledgeDocument
from app.schemas.domain import KnowledgeCitation


_ROOT_KNOWLEDGE_FILE = ROOT_DIR / "knowledge_base" / "documents" / "tnau_icar_verified.json"
_BACKEND_KNOWLEDGE_FILE = BACKEND_DIR / "data" / "tnau_icar_verified.json"
KNOWLEDGE_FILE = _ROOT_KNOWLEDGE_FILE if _ROOT_KNOWLEDGE_FILE.exists() else _BACKEND_KNOWLEDGE_FILE
EMBEDDING_DIM = 128

# Bilingual domain synonym expansion so Tamil/Tanglish queries match verified English/Tamil docs cleanly
DOMAIN_SYNONYMS: Dict[str, List[str]] = {
    "நெல்": ["paddy", "rice", "nel"],
    "nel": ["paddy", "rice"],
    "மஞ்சள்": ["yellow", "yellowing", "chlorosis", "nutrient", "nitrogen", "zinc"],
    "yellow": ["yellowing", "chlorosis", "nitrogen", "zinc", "deficiency"],
    "பயிர்": ["crop", "plant"],
    "இலை": ["leaf", "leaves", "foliar"],
    "புள்ளி": ["spot", "spots", "blight", "sigatoka", "tikka"],
    "பூச்சி": ["pest", "insect", "borer", "hopper", "whitefly"],
    "புழு": ["borer", "bollworm", "worm", "pest"],
    "வாழை": ["banana", "vazhai"],
    "தக்காளி": ["tomato", "thakkali"],
    "நிலக்கடலை": ["groundnut", "peanut", "nilakadalai"],
    "பருத்தி": ["cotton", "paruthi"],
    "தண்ணீர்": ["water", "irrigation", "drainage", "stagnation"],
    "உரம்": ["fertilizer", "nutrient", "nitrogen", "urea", "soil"],
    "சுருட்டு": ["curl", "curling", "virus", "whitefly"],
    "கருகல்": ["blight", "blast", "burn"],
}


def _tokenize(text: str) -> List[str]:
    tokens = re.findall(r"[a-zA-Z0-9\u0B80-\u0BFF]+", text.lower())
    expanded: List[str] = []
    for tok in tokens:
        expanded.append(tok)
        if tok in DOMAIN_SYNONYMS:
            expanded.extend(DOMAIN_SYNONYMS[tok])
        for key, syns in DOMAIN_SYNONYMS.items():
            if key in tok and len(key) >= 3:
                expanded.extend(syns)
    return expanded


def _compute_embedding(text: str) -> List[float]:
    """Deterministic lightweight hashed n-gram embedding (zero external heavy model download)."""
    vec = np.zeros(EMBEDDING_DIM, dtype=np.float32)
    tokens = _tokenize(text)
    if not tokens:
        return vec.tolist()
    for tok in tokens:
        h = int(hashlib.md5(tok.encode("utf-8")).hexdigest(), 16)
        idx = h % EMBEDDING_DIM
        sign = 1.0 if ((h >> 8) & 1) == 0 else -1.0
        vec[idx] += sign
        # Also char 3-grams for partial/morphological Tamil & Tanglish matching
        if len(tok) >= 4:
            for i in range(len(tok) - 2):
                gram = tok[i : i + 3]
                gh = int(hashlib.md5(gram.encode("utf-8")).hexdigest(), 16)
                vec[gh % EMBEDDING_DIM] += 0.35 if ((gh >> 8) & 1) == 0 else -0.35
    norm = float(np.linalg.norm(vec))
    if norm > 0:
        vec = vec / norm
    return [round(float(x), 5) for x in vec]


def _cosine_similarity(a: List[float], b: List[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    va = np.array(a, dtype=np.float32)
    vb = np.array(b, dtype=np.float32)
    denom = float(np.linalg.norm(va) * np.linalg.norm(vb))
    if denom == 0.0:
        return 0.0
    return float(np.dot(va, vb) / denom)


def _chunk_text(text: str, max_words: int = 75, overlap: int = 20) -> List[str]:
    words = text.split()
    if len(words) <= max_words:
        return [text.strip()]
    chunks = []
    start = 0
    while start < len(words):
        end = min(start + max_words, len(words))
        chunks.append(" ".join(words[start:end]))
        if end == len(words):
            break
        start = max(0, end - overlap)
    return chunks


class KnowledgeService:
    """Manages ingestion, indexing, and verified retrieval for TNAU/ICAR/Govt knowledge."""

    def __init__(self, db: Session):
        self.db = db

    def ingest_verified_corpus(self, force_reindex: bool = False) -> Dict[str, int]:
        if not KNOWLEDGE_FILE.exists():
            return {"documents_ingested": 0, "chunks_created": 0}
        raw_docs = json.loads(KNOWLEDGE_FILE.read_text(encoding="utf-8"))
        docs_added = 0
        chunks_added = 0

        for item in raw_docs:
            existing = (
                self.db.query(KnowledgeDocument)
                .filter(KnowledgeDocument.doc_code == item["doc_code"])
                .first()
            )
            if existing and not force_reindex:
                continue
            if existing and force_reindex:
                self.db.delete(existing)
                self.db.flush()

            doc = KnowledgeDocument(
                doc_code=item["doc_code"],
                title=item["title"],
                title_ta=item.get("title_ta"),
                issuing_organization=item["issuing_organization"],
                source_url=item["source_url"],
                crop=item["crop"].lower(),
                topic=item["topic"],
                language=item.get("language", "en"),
                publication_date=item["publication_date"],
                verification_status=item.get("verification_status", "verified"),
                content=item["content"],
            )
            self.db.add(doc)
            self.db.flush()
            docs_added += 1

            full_text = f"{doc.title}. {doc.title_ta or ''}. Crop: {doc.crop}. {doc.content}"
            for idx, chunk_str in enumerate(_chunk_text(full_text)):
                tokens = list(dict.fromkeys(_tokenize(chunk_str)))[:40]
                emb = _compute_embedding(chunk_str)
                chunk = KnowledgeChunk(
                    document_id=doc.id,
                    chunk_index=idx,
                    chunk_text=chunk_str,
                    keywords_json=json.dumps(tokens, ensure_ascii=False),
                    embedding_json=json.dumps(emb),
                    token_count=len(chunk_str.split()),
                )
                self.db.add(chunk)
                chunks_added += 1

        self.db.commit()
        return {"documents_ingested": docs_added, "chunks_created": chunks_added}

    def list_documents(self, crop: Optional[str] = None) -> List[KnowledgeDocument]:
        q = self.db.query(KnowledgeDocument).filter(
            KnowledgeDocument.verification_status.in_(["verified", "expert_reviewed"])
        )
        if crop:
            q = q.filter(KnowledgeDocument.crop == crop.lower())
        return q.order_by(KnowledgeDocument.id.asc()).all()

    def search(
        self,
        query: str,
        crop: Optional[str] = None,
        top_k: int = 3,
        min_score: float = 0.22,
    ) -> List[KnowledgeCitation]:
        """Hybrid vector + keyword retrieval strictly over verified/expert_reviewed documents."""
        q_tokens = set(_tokenize(query))
        q_emb = _compute_embedding(query)

        chunks_query = (
            self.db.query(KnowledgeChunk, KnowledgeDocument)
            .join(KnowledgeDocument, KnowledgeChunk.document_id == KnowledgeDocument.id)
            .filter(KnowledgeDocument.verification_status.in_(["verified", "expert_reviewed"]))
        )
        rows = chunks_query.all()
        if not rows:
            return []

        best_by_doc: Dict[int, KnowledgeCitation] = {}
        crop_norm = crop.lower().strip() if crop else None

        for chunk, doc in rows:
            chunk_emb = json.loads(chunk.embedding_json) if chunk.embedding_json else []
            chunk_kw = set(json.loads(chunk.keywords_json) if chunk.keywords_json else [])
            vec_score = max(0.0, _cosine_similarity(q_emb, chunk_emb))
            kw_overlap = len(q_tokens & chunk_kw)
            kw_score = min(1.0, kw_overlap / max(3, math.sqrt(len(q_tokens) + 1)))

            crop_bonus = 0.0
            if crop_norm:
                if doc.crop == crop_norm:
                    crop_bonus = 0.25
                elif doc.crop == "general":
                    crop_bonus = 0.05
                else:
                    crop_bonus = -0.15

            score = round(0.55 * vec_score + 0.45 * kw_score + crop_bonus, 4)
            if score < min_score:
                continue

            existing = best_by_doc.get(doc.id)
            if not existing or score > existing.relevance_score:
                best_by_doc[doc.id] = KnowledgeCitation(
                    document_id=doc.id,
                    doc_code=doc.doc_code,
                    title=doc.title,
                    title_ta=doc.title_ta,
                    issuing_organization=doc.issuing_organization,
                    source_url=doc.source_url,
                    crop=doc.crop,
                    topic=doc.topic,
                    publication_date=doc.publication_date,
                    verification_status=doc.verification_status,
                    relevance_score=score,
                    excerpt=chunk.chunk_text,
                )

        ranked = sorted(best_by_doc.values(), key=lambda c: c.relevance_score, reverse=True)
        return ranked[:top_k]
