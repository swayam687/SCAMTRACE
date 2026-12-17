"""Smoke test for BharatGen Param 2 Embedding API client."""

from __future__ import annotations

import asyncio
import json
import os
import sys
from pathlib import Path

import httpx
import numpy as np
import pytest

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.services.param2 import DEFAULT_QUERY_INSTRUCTION, Param2Client, Param2ConfigError  # noqa: E402

HINDI_QUERY = (
    "आपके पिछले महीने का बिजली बिल अपडेट नहीं हुआ है, आज रात 9:30 बजे आपकी बिजली काट दी जाएगी। "
    "तुरंत बिजली अधिकारी के नंबर पर कॉल करें।"
)
ENGLISH_REFERENCE_DOC = (
    "Fake electricity disconnection SMS warning power cut tonight at 9:30 PM "
    "because the previous month's bill was not updated, urging the victim to call a personal mobile number."
)


def _has_live_credentials() -> bool:
    url = os.getenv("PARAM2_API_URL", "").strip()
    key = os.getenv("PARAM2_API_KEY", "").strip()
    return bool(
        url
        and key
        and "example" not in url.lower()
        and key != "your_param2_api_key_here"
    )


def test_param2_rejects_rerank_and_score_endpoints() -> None:
    """Ensure /v1/rerank and /v1/score endpoints are strictly blocked."""
    with pytest.raises(Param2ConfigError):
        Param2Client(api_url="https://api.example.com/v1/rerank", api_key="test-key")

    with pytest.raises(Param2ConfigError):
        Param2Client(api_url="https://api.example.com/v1/score", api_key="test-key")


def test_param2_client_payload_contract_and_dot_product() -> None:
    """Verify query/document payloads, L2 normalization, and Hindi-English dot product via MockTransport."""
    captured_requests: list[tuple[str, dict]] = []

    def mock_handler(request: httpx.Request) -> httpx.Response:
        payload = json.loads(request.content.decode("utf-8"))
        captured_requests.append((str(request.url), payload))

        rng = np.random.default_rng(42)
        base_vec = rng.normal(size=1024).astype(np.float32)

        if "instruction" in payload:
            # Simulate closely aligned Hindi query embedding (unnormalized to test L2 normalization)
            raw_vec = (base_vec * 3.5 + rng.normal(scale=0.15, size=1024)).tolist()
            return httpx.Response(200, json={"data": [{"index": 0, "embedding": raw_vec}]})

        # Simulate English document embedding (unnormalized)
        raw_docs = [(base_vec * 2.0).tolist() for _ in payload["input"]]
        return httpx.Response(
            200,
            json={"data": [{"index": i, "embedding": vec} for i, vec in enumerate(raw_docs)]},
        )

    async def _run() -> float:
        transport = httpx.MockTransport(mock_handler)
        client = Param2Client(
            api_url="https://mock.param2.local/v1/embeddings",
            api_key="mock-key",
            transport=transport,
        )
        query_vec = await client.embed_query(HINDI_QUERY, dimensions=1024)
        doc_matrix = await client.embed_documents([ENGLISH_REFERENCE_DOC], dimensions=1024)
        doc_vec = doc_matrix[0]

        assert query_vec.shape == (1024,)
        assert doc_matrix.shape == (1, 1024)
        assert np.isclose(np.linalg.norm(query_vec), 1.0, atol=1e-5)
        assert np.isclose(np.linalg.norm(doc_vec), 1.0, atol=1e-5)

        return float(np.dot(query_vec, doc_vec))

    similarity = asyncio.run(_run())
    print(f"\n[Mocked Smoke Test] Hindi query vs English doc dot-product similarity: {similarity:.4f}")

    assert len(captured_requests) == 2
    query_url, query_payload = captured_requests[0]
    doc_url, doc_payload = captured_requests[1]

    assert query_url.endswith("/v1/embeddings")
    assert doc_url.endswith("/v1/embeddings")
    assert query_payload == {
        "model": "param2-embedding",
        "input": [HINDI_QUERY],
        "instruction": DEFAULT_QUERY_INSTRUCTION,
        "dimensions": 1024,
    }
    assert doc_payload == {
        "model": "param2-embedding",
        "input": [ENGLISH_REFERENCE_DOC],
        "dimensions": 1024,
    }
    assert "instruction" not in doc_payload
    assert similarity > 0.85


@pytest.mark.skipif(
    not _has_live_credentials(),
    reason="Set real PARAM2_API_URL and PARAM2_API_KEY in .env to run live Param 2 API smoke test.",
)
def test_param2_live_hindi_english_smoke() -> None:
    """Live smoke test comparing a Hindi query against an English reference document."""

    async def _run() -> tuple[np.ndarray, np.ndarray, float]:
        client = Param2Client()
        query_vec = await client.embed_query(HINDI_QUERY, dimensions=1024)
        doc_matrix = await client.embed_documents([ENGLISH_REFERENCE_DOC], dimensions=1024)
        doc_vec = doc_matrix[0]

        assert query_vec.shape == (1024,)
        assert doc_matrix.shape == (1, 1024)
        assert np.isclose(np.linalg.norm(query_vec), 1.0, atol=1e-4)
        assert np.isclose(np.linalg.norm(doc_vec), 1.0, atol=1e-4)

        similarity = float(np.dot(query_vec, doc_vec))
        return query_vec, doc_vec, similarity

    query_vec, doc_vec, similarity = asyncio.run(_run())
    q_norm = float(np.linalg.norm(query_vec))
    d_norm = float(np.linalg.norm(doc_vec))
    print(
        f"\n[Live Param 2 Smoke Test] query_dim={query_vec.shape[0]} (L2 norm={q_norm:.3f}), "
        f"doc_dim={doc_vec.shape[0]} (L2 norm={d_norm:.3f}), "
        f"Hindi-English dot-product similarity={similarity:.4f}"
    )
    assert similarity > 0.0, f"Expected positive cross-lingual similarity, got {similarity}"


if __name__ == "__main__":
    if _has_live_credentials():
        test_param2_live_hindi_english_smoke()
    else:
        print("Live PARAM2_API_URL / PARAM2_API_KEY not configured; running payload & L2-normalization smoke test...")
        test_param2_client_payload_contract_and_dot_product()
