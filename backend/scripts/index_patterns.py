"""Index verified scam patterns with Param 2 embeddings into NumPy + SQLite."""

from __future__ import annotations

import asyncio
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.config import DATA_DIR, settings  # noqa: E402
from backend.database.db import (  # noqa: E402
    get_connection,
    get_db_path,
    init_db,
    upsert_sources,
    upsert_verified_patterns,
)
from backend.services.param2 import Param2Client, l2_normalize  # noqa: E402

SOURCE_REGISTRY_PATH = DATA_DIR / "source_registry.json"
VERIFIED_PATTERNS_PATH = DATA_DIR / "verified_patterns.json"
PATTERN_VECTORS_PATH = DATA_DIR / "pattern_vectors.npy"

REQUIRED_PATTERN_FIELDS = (
    "id",
    "title",
    "category",
    "reference_passage",
    "source_id",
    "source_name",
    "publication_date",
    "source_url",
    "key_indicators",
    "safety_steps",
)


def validate_datasets(sources: list[dict], patterns: list[dict]) -> None:
    """Validate source registry and verified patterns integrity before indexing."""
    source_ids = {s["source_id"] for s in sources}
    if not source_ids:
        raise ValueError("source_registry.json is empty.")

    if not (35 <= len(patterns) <= 45):
        raise ValueError(f"Expected 35–40+ verified patterns, found {len(patterns)}.")

    seen_ids: set[str] = set()
    for idx, pat in enumerate(patterns):
        for field in REQUIRED_PATTERN_FIELDS:
            if field not in pat or not pat[field]:
                raise ValueError(f"Pattern index {idx} ({pat.get('id')}) missing '{field}'.")

        pat_id = pat["id"]
        if pat_id in seen_ids:
            raise ValueError(f"Duplicate pattern id: {pat_id}")
        seen_ids.add(pat_id)

        if pat["source_id"] not in source_ids:
            raise ValueError(f"Pattern {pat_id} references unknown source_id '{pat['source_id']}'.")

        steps_joined = " ".join(pat["safety_steps"]).lower()
        if "1930" not in steps_joined or "cybercrime.gov.in" not in steps_joined:
            raise ValueError(f"Pattern {pat_id} safety_steps must include 1930 and cybercrime.gov.in.")
        if "sancharsaathi.gov.in" not in steps_joined:
            raise ValueError(f"Pattern {pat_id} safety_steps must include Chakshu at sancharsaathi.gov.in.")


async def embed_passages(passages: list[str], batch_size: int = 16) -> np.ndarray:
    """Embed reference passages in batches via embed_documents() with no instruction."""
    client = Param2Client()
    dims = settings.param2_dimensions
    batches: list[np.ndarray] = []

    for start in range(0, len(passages), batch_size):
        chunk = passages[start : start + batch_size]
        vecs = await client.embed_documents(chunk, dimensions=dims)
        batches.append(vecs)

    if not batches:
        return np.empty((0, dims), dtype=np.float32)

    matrix = l2_normalize(np.vstack(batches))
    return matrix.astype(np.float32)


async def run_indexer() -> None:
    """Load JSON datasets, compute embeddings, save .npy, and populate SQLite."""
    sources = json.loads(SOURCE_REGISTRY_PATH.read_text(encoding="utf-8"))
    patterns = json.loads(VERIFIED_PATTERNS_PATH.read_text(encoding="utf-8"))
    validate_datasets(sources, patterns)

    passages = [p["reference_passage"] for p in patterns]
    print(f"Embedding {len(passages)} verified scam reference passages via Param 2 embed_documents()...")
    vectors = await embed_passages(passages)

    if vectors.shape != (len(patterns), settings.param2_dimensions):
        raise RuntimeError(
            f"Unexpected vector matrix shape {vectors.shape}, expected {(len(patterns), settings.param2_dimensions)}"
        )

    norms = np.linalg.norm(vectors, axis=1)
    if not np.allclose(norms, 1.0, atol=1e-4):
        raise RuntimeError(f"Vectors are not L2-normalized (min norm={norms.min()}, max norm={norms.max()})")

    np.save(PATTERN_VECTORS_PATH, vectors)

    indexed_at = datetime.now(timezone.utc).isoformat()
    init_db()
    upsert_sources(sources)
    upsert_verified_patterns(patterns, indexed_at=indexed_at)

    with get_connection() as conn:
        src_count = conn.execute("SELECT COUNT(*) FROM source_registry").fetchone()[0]
        pat_count = conn.execute("SELECT COUNT(*) FROM verified_patterns").fetchone()[0]

    print(f"Saved vectors: {PATTERN_VECTORS_PATH} | shape={vectors.shape} | dtype={vectors.dtype}")
    print(f"L2 norm check: min={norms.min():.6f}, max={norms.max():.6f}")
    print(f"SQLite DB: {get_db_path()} | sources={src_count} | verified_patterns={pat_count}")


def main() -> None:
    asyncio.run(run_indexer())


if __name__ == "__main__":
    main()
