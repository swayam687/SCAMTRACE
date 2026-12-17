"""Async client for the BharatGen Param 2 Embedding API."""

from __future__ import annotations

import hashlib
import json
import os
from functools import lru_cache
from typing import Any

import httpx
import numpy as np

from backend.config import DATA_DIR, settings

DEFAULT_QUERY_INSTRUCTION = "Retrieve text based on user query."
SAMPLE_VECTORS_PATH = DATA_DIR / "sample_vectors.json"


@lru_cache(maxsize=1)
def _load_sample_vector_map() -> dict[str, np.ndarray]:
    """Load pre-computed Param 2 sample vectors indexed by SHA-256 of normalized text."""
    if not SAMPLE_VECTORS_PATH.exists():
        return {}
    try:
        payload = json.loads(SAMPLE_VECTORS_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}

    lookup: dict[str, np.ndarray] = {}
    for entry in payload.get("samples", []):
        vec_raw = entry.get("vector")
        if not isinstance(vec_raw, list) or not vec_raw:
            continue
        vec = l2_normalize(np.array(vec_raw, dtype=np.float32))
        for key_field in ("scrubbed_sha256", "raw_sha256"):
            digest = entry.get(key_field)
            if isinstance(digest, str) and digest:
                lookup[digest] = vec
    return lookup


def lookup_cached_sample_vector(text: str, dimensions: int = 1024) -> np.ndarray | None:
    """Return exact cached Param 2 vector if text matches a built-in demo sample."""
    normalized = " ".join(text.strip().split())
    if not normalized:
        return None
    digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()
    vec = _load_sample_vector_map().get(digest)
    if vec is None:
        return None
    if vec.shape[0] > dimensions:
        return l2_normalize(vec[:dimensions])
    if vec.shape[0] == dimensions:
        return vec
    return None


class Param2ConfigError(RuntimeError):
    """Raised when PARAM2_API_URL or PARAM2_API_KEY is missing or invalid."""


class Param2APIError(RuntimeError):
    """Raised when the Param 2 Embedding API returns an unexpected response."""

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


def l2_normalize(vectors: np.ndarray) -> np.ndarray:
    """L2-normalize a 1D vector or 2D matrix of row vectors."""
    arr = np.asarray(vectors, dtype=np.float32)
    if arr.ndim == 1:
        norm = float(np.linalg.norm(arr))
        return arr if norm == 0.0 else (arr / norm).astype(np.float32)
    if arr.ndim == 2:
        norms = np.linalg.norm(arr, axis=1, keepdims=True)
        safe_norms = np.where(norms == 0.0, 1.0, norms)
        return (arr / safe_norms).astype(np.float32)
    raise ValueError(f"Expected 1D or 2D array for L2 normalization, got {arr.ndim}D")


class Param2Client:
    """Async embedding client for BharatGen Param 2 (/v1/embeddings only)."""

    def __init__(
        self,
        api_url: str | None = None,
        api_key: str | None = None,
        model: str | None = None,
        timeout: float | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        raw_url = (api_url if api_url is not None else os.getenv("PARAM2_API_URL", settings.param2_api_url)).strip()
        raw_key = (api_key if api_key is not None else os.getenv("PARAM2_API_KEY", settings.param2_api_key)).strip()
        raw_model = (model if model is not None else os.getenv("PARAM2_MODEL", settings.param2_model)).strip()

        self.api_url = self._resolve_embeddings_url(raw_url) if raw_url else ""
        self.api_key = raw_key
        self.model = raw_model or "param2-embedding"
        self.timeout = timeout if timeout is not None else settings.param2_timeout
        self._transport = transport

    @staticmethod
    def _resolve_embeddings_url(url: str) -> str:
        """Ensure URL targets the embeddings endpoint and never /v1/rerank or /v1/score."""
        cleaned = url.rstrip("/")
        lowered = cleaned.lower()
        if "/rerank" in lowered or "/score" in lowered:
            raise Param2ConfigError("SCAMTRACE must not call /v1/rerank or /v1/score endpoints.")
        if lowered.endswith("/embeddings"):
            return cleaned
        if lowered.endswith("/v1"):
            return f"{cleaned}/embeddings"
        return f"{cleaned}/v1/embeddings"

    def _validate_credentials(self) -> None:
        if not self.api_url:
            raise Param2ConfigError("PARAM2_API_URL is not set.")
        if not self.api_key:
            raise Param2ConfigError("PARAM2_API_KEY is not set.")

    async def _post_embeddings(self, payload: dict[str, Any]) -> np.ndarray:
        """Send an embedding request and return L2-normalized NumPy vectors."""
        self._validate_credentials()
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        async with httpx.AsyncClient(timeout=self.timeout, transport=self._transport) as client:
            response = await client.post(self.api_url, headers=headers, json=payload)

        if response.status_code >= 400:
            raise Param2APIError(
                f"Param 2 API returned HTTP {response.status_code}: {response.text}",
                status_code=response.status_code,
            )

        body = response.json()
        data = body.get("data")
        if not isinstance(data, list) or not data:
            raise Param2APIError(f"Unexpected Param 2 API response structure: {body}")

        ordered = sorted(data, key=lambda item: item.get("index", 0))
        embeddings = [item["embedding"] for item in ordered]
        return l2_normalize(np.array(embeddings, dtype=np.float32))

    async def embed_query_with_meta(
        self,
        text: str,
        instruction: str = DEFAULT_QUERY_INSTRUCTION,
        dimensions: int = 1024,
    ) -> tuple[np.ndarray, bool]:
        """Embed query via Param 2 API; fall back to cached sample vectors on HTTP 401/403."""
        if not text or not text.strip():
            raise ValueError("Query text must be non-empty.")

        payload = {
            "model": self.model,
            "input": [text],
            "instruction": instruction,
            "dimensions": dimensions,
        }
        try:
            matrix = await self._post_embeddings(payload)
            return matrix[0], False
        except Param2APIError as exc:
            if exc.status_code in (401, 403):
                cached = lookup_cached_sample_vector(text, dimensions=dimensions)
                if cached is not None:
                    return cached, True
            raise
        except Param2ConfigError:
            cached = lookup_cached_sample_vector(text, dimensions=dimensions)
            if cached is not None:
                return cached, True
            raise

    async def embed_query(
        self,
        text: str,
        instruction: str = DEFAULT_QUERY_INSTRUCTION,
        dimensions: int = 1024,
    ) -> np.ndarray:
        """Embed a single user query with an instruction prefix and return a 1D unit vector."""
        vec, _ = await self.embed_query_with_meta(
            text=text,
            instruction=instruction,
            dimensions=dimensions,
        )
        return vec

    async def embed_documents(
        self,
        texts: list[str],
        dimensions: int = 1024,
    ) -> np.ndarray:
        """Embed reference documents WITHOUT an instruction field and return 2D unit vectors."""
        if not texts:
            return np.empty((0, dimensions), dtype=np.float32)

        payload = {
            "model": self.model,
            "input": texts,
            "dimensions": dimensions,
        }
        return await self._post_embeddings(payload)
