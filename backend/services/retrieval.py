"""Evidence-first cross-lingual retrieval service over verified scam patterns."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Literal

import numpy as np

from backend.config import DATA_DIR, settings
from backend.database.db import get_connection, get_db_path
from backend.services.param2 import Param2Client

MatchState = Literal["KNOWN_REFERENCE_MATCH", "RELATED_PATTERN", "NO_VERIFIED_MATCH"]

KNOWN_MATCH_THRESHOLD = 0.78
RELATED_PATTERN_THRESHOLD = 0.66
NO_VERIFIED_MATCH_NOTICE = "No verified reference found. This is not a safety clearance."

PATTERN_VECTORS_PATH = DATA_DIR / "pattern_vectors.npy"


@dataclass(frozen=True)
class PatternMatch:
    """Single retrieved verified advisory reference."""

    id: str
    title: str
    category: str
    reference_passage: str
    source_id: str
    source_name: str
    source_type: str
    authority_level: str
    publication_date: str
    source_url: str
    key_indicators: list[str]
    safety_steps: list[str]
    similarity_score: float

    def to_dict(self) -> dict[str, Any]:
        """Serialize match for JSON responses."""
        return asdict(self)


@dataclass(frozen=True)
class RetrievalResult:
    """Result of cross-lingual vector retrieval and honest 3-state classification."""

    match_state: MatchState
    state_notice: str
    similarity_metric_note: str
    top_score: float
    matches: list[PatternMatch]
    applied_filters: dict[str, str | None]
    query_vector: np.ndarray
    used_cached_sample: bool = False

    def to_dict(self, include_vector: bool = False) -> dict[str, Any]:
        """Serialize retrieval result for API responses."""
        payload: dict[str, Any] = {
            "match_state": self.match_state,
            "state_notice": self.state_notice,
            "similarity_metric_note": self.similarity_metric_note,
            "top_score": round(self.top_score, 4),
            "matches": [m.to_dict() for m in self.matches],
            "applied_filters": self.applied_filters,
            "used_cached_sample": self.used_cached_sample,
        }
        if include_vector:
            payload["query_vector"] = self.query_vector.tolist()
        return payload


def classify_match_state(top_score: float) -> tuple[MatchState, str]:
    """Classify top cosine/dot-product similarity into an honest 3-state verdict."""
    if top_score >= KNOWN_MATCH_THRESHOLD:
        return (
            "KNOWN_REFERENCE_MATCH",
            "Strong semantic alignment with an indexed official scam advisory.",
        )
    if top_score >= RELATED_PATTERN_THRESHOLD:
        return (
            "RELATED_PATTERN",
            "Moderate semantic overlap with known scam patterns; verify independent details before acting.",
        )
    return ("NO_VERIFIED_MATCH", NO_VERIFIED_MATCH_NOTICE)


class RetrievalService:
    """Cross-lingual semantic retriever backed by Param 2 embeddings, NumPy, and SQLite."""

    def __init__(
        self,
        vectors_path: Path | None = None,
        db_path: Path | None = None,
        param2_client: Param2Client | None = None,
    ) -> None:
        self.vectors_path = vectors_path or PATTERN_VECTORS_PATH
        self.db_path = db_path or get_db_path()
        self.param2_client = param2_client or Param2Client()
        self._vectors: np.ndarray | None = None
        self._patterns: list[dict[str, Any]] | None = None

    def _load_index(self) -> tuple[np.ndarray, list[dict[str, Any]]]:
        if self._vectors is None or self._patterns is None:
            if not self.vectors_path.exists():
                raise FileNotFoundError(f"Pattern vectors not found at {self.vectors_path}")

            vectors = np.load(self.vectors_path).astype(np.float32)
            with get_connection(self.db_path) as conn:
                rows = conn.execute(
                    """
                    SELECT
                        vp.id,
                        vp.vector_index,
                        vp.title,
                        vp.category,
                        vp.reference_passage,
                        vp.source_id,
                        vp.source_name,
                        vp.publication_date,
                        vp.source_url,
                        vp.key_indicators_json,
                        vp.safety_steps_json,
                        COALESCE(sr.source_type, 'official') AS source_type,
                        COALESCE(sr.authority_level, 'primary_official') AS authority_level
                    FROM verified_patterns vp
                    LEFT JOIN source_registry sr ON vp.source_id = sr.source_id
                    ORDER BY vp.vector_index ASC
                    """
                ).fetchall()

            patterns = [
                {
                    "id": row["id"],
                    "vector_index": row["vector_index"],
                    "title": row["title"],
                    "category": row["category"],
                    "reference_passage": row["reference_passage"],
                    "source_id": row["source_id"],
                    "source_name": row["source_name"],
                    "source_type": row["source_type"],
                    "authority_level": row["authority_level"],
                    "publication_date": row["publication_date"],
                    "source_url": row["source_url"],
                    "key_indicators": json.loads(row["key_indicators_json"]),
                    "safety_steps": json.loads(row["safety_steps_json"]),
                }
                for row in rows
            ]

            if len(patterns) != vectors.shape[0]:
                raise RuntimeError(
                    f"Index mismatch: {len(patterns)} SQLite rows vs {vectors.shape[0]} vectors."
                )

            self._vectors = vectors
            self._patterns = patterns

        return self._vectors, self._patterns

    def reload(self) -> None:
        """Force reload of cached vectors and SQLite metadata."""
        self._vectors = None
        self._patterns = None
        self._load_index()

    async def retrieve(
        self,
        scrubbed_query: str,
        category: str | None = None,
        source_id: str | None = None,
        top_k: int = 5,
        query_vector: np.ndarray | None = None,
    ) -> RetrievalResult:
        """Embed scrubbed query via embed_query(), filter metadata, and return Top-K references."""
        vectors, patterns = self._load_index()

        if query_vector is not None:
            q_vec = query_vector
            used_cached_sample = False
        else:
            q_vec, used_cached_sample = await self.param2_client.embed_query_with_meta(
                scrubbed_query, dimensions=settings.param2_dimensions
            )

        cat_filter = category.strip() if category and category.strip() else None
        src_filter = source_id.strip() if source_id and source_id.strip() else None

        candidate_indices = [
            idx
            for idx, pat in enumerate(patterns)
            if (cat_filter is None or pat["category"].lower() == cat_filter.lower())
            and (src_filter is None or pat["source_id"].lower() == src_filter.lower())
        ]

        applied_filters = {"category": cat_filter, "source_id": src_filter}
        metric_note = (
            "Cosine similarity (dot product of L2-normalized 1024-d Param 2 embeddings); "
            "represents semantic overlap, not a fraud probability."
        )

        if not candidate_indices:
            match_state, notice = classify_match_state(0.0)
            return RetrievalResult(
                match_state=match_state,
                state_notice=notice,
                similarity_metric_note=metric_note,
                top_score=0.0,
                matches=[],
                applied_filters=applied_filters,
                query_vector=q_vec,
                used_cached_sample=used_cached_sample,
            )

        sub_vectors = vectors[candidate_indices]
        scores = sub_vectors @ q_vec
        ranked_local = np.argsort(-scores)[:top_k]

        matches: list[PatternMatch] = []
        for local_idx in ranked_local:
            global_idx = candidate_indices[int(local_idx)]
            pat = patterns[global_idx]
            score = float(scores[int(local_idx)])
            matches.append(
                PatternMatch(
                    id=pat["id"],
                    title=pat["title"],
                    category=pat["category"],
                    reference_passage=pat["reference_passage"],
                    source_id=pat["source_id"],
                    source_name=pat["source_name"],
                    source_type=pat["source_type"],
                    authority_level=pat["authority_level"],
                    publication_date=pat["publication_date"],
                    source_url=pat["source_url"],
                    key_indicators=pat["key_indicators"],
                    safety_steps=pat["safety_steps"],
                    similarity_score=round(score, 4),
                )
            )

        top_score = float(scores[int(ranked_local[0])]) if len(ranked_local) > 0 else 0.0
        match_state, notice = classify_match_state(top_score)

        return RetrievalResult(
            match_state=match_state,
            state_notice=notice,
            similarity_metric_note=metric_note,
            top_score=top_score,
            matches=matches,
            applied_filters=applied_filters,
            query_vector=q_vec,
            used_cached_sample=used_cached_sample,
        )
