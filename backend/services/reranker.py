"""
Cross-Encoder Reranker & Diversity Filter Service
Reranks hybrid retrieval candidates using a neural Cross-Encoder model
and filters near-duplicate passages for cleaner LLM context.
"""
import math
import re
from typing import List, Dict, Optional
from loguru import logger

from utils.config import settings


def _token_set(text: str) -> set:
    return set(re.findall(r"[a-zA-Z0-9]{2,}", text.lower()))


def deduplicate_chunks(chunks: List[Dict], similarity_threshold: float = 0.85) -> List[Dict]:
    """Remove near-duplicate overlapping chunks while preserving rank order."""
    kept: List[Dict] = []
    kept_tokens: List[set] = []

    for chunk in chunks:
        tokens = _token_set(chunk.get("chunk_text", ""))
        if not tokens:
            continue
        is_duplicate = False
        for existing in kept_tokens:
            union_size = len(tokens | existing)
            if union_size > 0 and (len(tokens & existing) / union_size) >= similarity_threshold:
                is_duplicate = True
                break
        if not is_duplicate:
            kept.append(chunk)
            kept_tokens.append(tokens)

    return kept


class RerankerService:
    _instance: Optional["RerankerService"] = None
    _model = None
    _load_attempted = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if not self._load_attempted and settings.enable_reranker:
            self._load_model()

    def _load_model(self):
        self._load_attempted = True
        try:
            from sentence_transformers import CrossEncoder
            logger.info(f"Loading Cross-Encoder reranker: {settings.reranker_model}")
            try:
                self._model = CrossEncoder(settings.reranker_model, local_files_only=True)
            except Exception:
                self._model = CrossEncoder(settings.reranker_model)
            logger.success(f"Cross-Encoder reranker ready: {settings.reranker_model}")
        except Exception as e:
            logger.warning(f"Cross-Encoder unavailable, falling back to RRF ranking: {e}")
            self._model = None

    def is_ready(self) -> bool:
        return self._model is not None

    def rerank(
        self,
        query: str,
        candidates: List[Dict],
        top_k: int = 5,
    ) -> List[Dict]:
        """Rerank retrieved candidates with Cross-Encoder and filter near-duplicates."""
        if not candidates:
            return []

        unique_candidates = deduplicate_chunks(candidates)
        if not settings.enable_reranker or self._model is None:
            return unique_candidates[:top_k]

        try:
            pairs = [(query, c.get("chunk_text", "")) for c in unique_candidates]
            raw_scores = self._model.predict(pairs)

            reranked = []
            for chunk, raw_score in zip(unique_candidates, raw_scores):
                ce_prob = 1.0 / (1.0 + math.exp(-float(raw_score)))
                prior_score = float(chunk.get("relevance_score", 0.0))
                blended_score = 0.72 * ce_prob + 0.28 * prior_score

                updated = dict(chunk)
                updated["rerank_score"] = round(ce_prob, 4)
                updated["relevance_score"] = round(blended_score, 4)
                reranked.append(updated)

            reranked.sort(key=lambda x: x["relevance_score"], reverse=True)
            filtered = [c for c in reranked if c["relevance_score"] >= settings.min_relevance_score]
            return (filtered or reranked[:1])[:top_k]
        except Exception as e:
            logger.warning(f"Cross-Encoder rerank failed, using prior ranking: {e}")
            return unique_candidates[:top_k]
