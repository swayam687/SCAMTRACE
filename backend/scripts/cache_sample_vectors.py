"""Pre-compute and cache exact Param 2 query vectors for built-in demo samples (SMP-01..SMP-06)."""

from __future__ import annotations

import asyncio
import hashlib
import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.api.analyze import DEMO_SAMPLES  # noqa: E402
from backend.config import DATA_DIR, settings  # noqa: E402
from backend.services.param2 import Param2Client  # noqa: E402
from backend.services.privacy import scrub_pii  # noqa: E402

SAMPLE_VECTORS_PATH = DATA_DIR / "sample_vectors.json"


def normalize_cache_text(text: str) -> str:
    """Canonical whitespace normalization for matching scrubbed sample text."""
    return " ".join(text.strip().split())


def sha256_text(text: str) -> str:
    """Return SHA-256 hex digest of canonically normalized text."""
    return hashlib.sha256(normalize_cache_text(text).encode("utf-8")).hexdigest()


async def build_sample_cache() -> Path:
    """Embed DEMO_SAMPLES (raw + scrubbed forms) using Param 2 API and save to data/sample_vectors.json."""
    client = Param2Client()
    entries: list[dict[str, object]] = []

    for sample in DEMO_SAMPLES:
        raw_text = sample["message"]
        scrubbed_text = scrub_pii(raw_text).scrubbed_text
        vec = await client.embed_query(scrubbed_text, dimensions=settings.param2_dimensions)
        entries.append(
            {
                "id": sample["id"],
                "label": sample["label"],
                "scrubbed_sha256": sha256_text(scrubbed_text),
                "raw_sha256": sha256_text(raw_text),
                "dimensions": int(vec.shape[0]),
                "vector": [round(float(x), 7) for x in vec.tolist()],
            }
        )

    payload = {
        "model": settings.param2_model,
        "instruction": "Retrieve text based on user query.",
        "dimensions": settings.param2_dimensions,
        "note": "Exact Param 2 query embeddings cached for built-in SMP-01..SMP-06 fallback if event API key expires (HTTP 401/403).",
        "samples": entries,
    }
    SAMPLE_VECTORS_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return SAMPLE_VECTORS_PATH


if __name__ == "__main__":
    out_path = asyncio.run(build_sample_cache())
    print(f"Saved cached sample Param 2 vectors to {out_path}")
