"""API integration tests for SCAMTRACE FastAPI endpoints using TestClient."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

import httpx
from fastapi.testclient import TestClient

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.api.analyze import analyze_rate_limiter  # noqa: E402
from backend.database.db import get_db_path  # noqa: E402
from backend.main import app  # noqa: E402
from backend.services.campaign_clustering import CampaignClusteringService  # noqa: E402
from backend.services.param2 import Param2Client  # noqa: E402
from backend.services.retrieval import NO_VERIFIED_MATCH_NOTICE, RetrievalService  # noqa: E402


def _make_isolated_client(tmp_path: Path) -> TestClient:
    analyze_rate_limiter.reset()
    db_copy = tmp_path / "scamtrace_api_test.db"
    shutil.copy2(get_db_path(), db_copy)
    app.state.retrieval_service = RetrievalService(db_path=db_copy)
    app.state.clustering_service = CampaignClusteringService(db_path=db_copy)
    return TestClient(app)


def test_health_samples_campaigns_and_dashboard(tmp_path: Path) -> None:
    """Verify /health, /api/samples, /api/campaigns, and /api/dashboard endpoints."""
    with _make_isolated_client(tmp_path) as client:
        health = client.get("/health")
        assert health.status_code == 200
        assert health.json()["status"] == "ok"

        samples_res = client.get("/api/samples")
        assert samples_res.status_code == 200
        samples_data = samples_res.json()
        assert samples_data["count"] == 6
        labels = [s["label"] for s in samples_data["samples"]]
        assert labels == [
            "Hindi Digital Arrest",
            "Kannada Digital Arrest",
            "Tamil Electricity Cut",
            "Hinglish Bank KYC",
            "English Parcel Seizure",
            "Benign Bank EMI SMS",
        ]

        campaigns_res = client.get("/api/campaigns")
        assert campaigns_res.status_code == 200
        campaigns_data = campaigns_res.json()
        assert campaigns_data["cluster_count"] == 3
        assert campaigns_data["total_reports"] == 9
        assert all(c["has_demo_seed"] for c in campaigns_data["clusters"])

        dash_res = client.get("/api/dashboard")
        assert dash_res.status_code == 200
        dash = dash_res.json()
        assert dash["total_verified_references"] == 38
        assert dash["total_sources"] == 7
        assert dash["total_dna_clusters"] == 3
        assert dash["total_dna_reports"] == 9
        assert len(dash["category_breakdown"]) >= 10
        assert len(dash["language_distribution"]) >= 4
        assert len(dash["source_coverage"]) == 7
        assert len(dash["recent_clusters"]) == 3


def test_analyze_pipeline_scam_dna_filters_and_benign(tmp_path: Path) -> None:
    """Verify POST /api/analyze end-to-end with live Param 2 retrieval, PII scrubbing, filters, and Scam DNA."""
    with _make_isolated_client(tmp_path) as client:
        samples = client.get("/api/samples").json()["samples"]
        hindi_digital = samples[0]["message"]
        tamil_electricity = samples[2]["message"]
        benign_emi = samples[5]["message"]

        # 1. Hindi Digital Arrest (read-only lookup: save_to_dna=False)
        res1 = client.post(
            "/api/analyze",
            json={"message": hindi_digital, "save_to_dna": False},
        )
        assert res1.status_code == 200
        body1 = res1.json()
        print(
            f"\n[API /analyze Hindi] state={body1['match_state']} top={body1['matches'][0]['id']} "
            f"score={body1['top_score']} pii={body1['privacy']['redacted_types']} "
            f"dna={body1['scam_dna']['cluster_id']}"
        )
        assert body1["privacy"]["pii_detected"] is True
        assert "PHONE" in body1["privacy"]["redacted_types"]
        assert "ID_NUMBER" in body1["privacy"]["redacted_types"]
        assert "98765" not in body1["privacy"]["scrubbed_text"]
        assert "1234 5678 9012" not in body1["privacy"]["scrubbed_text"]
        assert body1["match_state"] == "KNOWN_REFERENCE_MATCH"
        assert len(body1["matches"]) == 5
        assert body1["matches"][0]["id"] == "PAT-001"
        assert body1["matches"][0]["publication_date"]
        assert body1["matches"][0]["source_url"].startswith("https://")
        assert body1["scam_dna"]["cluster_id"] == "DNA-001"
        assert body1["scam_dna"]["saved_to_dna"] is False
        assert body1["scam_dna"]["related_report_count"] == 3

        # 2. Tamil Electricity Cut with filters + save_to_dna=True
        res2 = client.post(
            "/api/analyze",
            json={
                "message": tamil_electricity,
                "category_filter": "Electricity Disconnection SMS",
                "source_filter": "i4c_cybercrime",
                "save_to_dna": True,
            },
        )
        assert res2.status_code == 200
        body2 = res2.json()
        print(
            f"[API /analyze Tamil Filtered] state={body2['match_state']} score={body2['top_score']} "
            f"dna={body2['scam_dna']['cluster_id']} count={body2['scam_dna']['related_report_count']}"
        )
        assert body2["privacy"]["pii_detected"] is True
        assert "PHONE" in body2["privacy"]["redacted_types"]
        assert all(m["category"] == "Electricity Disconnection SMS" for m in body2["matches"])
        assert all(m["source_id"] == "i4c_cybercrime" for m in body2["matches"])
        assert body2["scam_dna"]["cluster_id"] == "DNA-002"
        assert body2["scam_dna"]["saved_to_dna"] is True
        assert body2["scam_dna"]["related_report_count"] == 4

        # Dashboard reflects newly saved user report (9 demo + 1 user = 10)
        dash_after = client.get("/api/dashboard").json()
        assert dash_after["total_dna_reports"] == 10
        assert dash_after["user_submitted_reports"] == 1

        # 3. Benign Bank EMI SMS
        res3 = client.post(
            "/api/analyze",
            json={"message": benign_emi, "save_to_dna": False},
        )
        assert res3.status_code == 200
        body3 = res3.json()
        print(f"[API /analyze Benign] state={body3['match_state']} score={body3['top_score']}")
        assert body3["match_state"] == "NO_VERIFIED_MATCH"
        assert body3["state_notice"] == NO_VERIFIED_MATCH_NOTICE
        assert body3["scam_dna"] is None


def test_security_hardening_max_length_cors_headers_and_rate_limit(tmp_path: Path) -> None:
    """Verify max_length=2000 enforcement, strict CORS, security headers, and 20 req/min rate limit."""
    with _make_isolated_client(tmp_path) as client:
        # 1. Security headers + strict CORS (blocks untrusted origin, allows configured local origin)
        allowed_res = client.get("/health", headers={"Origin": "http://localhost:5173"})
        assert allowed_res.status_code == 200
        assert allowed_res.headers.get("access-control-allow-origin") == "http://localhost:5173"
        assert allowed_res.headers.get("x-content-type-options") == "nosniff"
        assert allowed_res.headers.get("x-frame-options") == "DENY"

        blocked_res = client.get("/health", headers={"Origin": "https://evil.example"})
        assert blocked_res.status_code == 200
        assert blocked_res.headers.get("access-control-allow-origin") is None

        # 2. Strict max_length=2000 validation on /api/analyze
        oversized = client.post(
            "/api/analyze",
            json={"message": "A" * 2001, "save_to_dna": False},
        )
        assert oversized.status_code == 422

        # 3. IP rate limiting (20 requests/minute -> 21st request returns HTTP 429)
        for _ in range(20):
            allowed, retry_after = analyze_rate_limiter.check("203.0.113.99")
            assert allowed is True
            assert retry_after == 0

        limited_res = client.post(
            "/api/analyze",
            headers={"X-Forwarded-For": "203.0.113.99"},
            json={"message": "Test rate limit block", "save_to_dna": False},
        )
        assert limited_res.status_code == 429
        assert "Retry-After" in limited_res.headers
        analyze_rate_limiter.reset()


def test_expired_api_key_falls_back_for_built_in_samples_only(tmp_path: Path) -> None:
    """Verify HTTP 401 falls back to cached Param 2 vector for built-in samples, never arbitrary text."""
    def _expired_handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"error": "Event API key expired"})

    expired_client = Param2Client(
        api_url="https://api-3cf4b59f.bharatgen.com/v1/embeddings",
        api_key="expired-key",
        transport=httpx.MockTransport(_expired_handler),
    )

    with _make_isolated_client(tmp_path) as client:
        app.state.retrieval_service = RetrievalService(
            db_path=tmp_path / "scamtrace_api_test.db",
            param2_client=expired_client,
        )
        app.state.clustering_service = CampaignClusteringService(
            db_path=tmp_path / "scamtrace_api_test.db",
            param2_client=expired_client,
        )

        samples = client.get("/api/samples").json()["samples"]
        fallback_res = client.post(
            "/api/analyze",
            json={"message": samples[0]["message"], "save_to_dna": False},
        )
        assert fallback_res.status_code == 200
        fb_body = fallback_res.json()
        assert fb_body["is_cached_sample_fallback"] is True
        assert fb_body["embedding_source"] == "cached_sample_fallback"
        assert fb_body["cache_notice"] == "Cached Param 2 vector — event API key expired"
        assert fb_body["matches"][0]["id"] == "PAT-001"
        assert fb_body["match_state"] == "KNOWN_REFERENCE_MATCH"

        custom_res = client.post(
            "/api/analyze",
            json={"message": "Brand new unknown message that is not in cache", "save_to_dna": False},
        )
        assert custom_res.status_code == 502
        assert "Event API key expired" not in custom_res.json()["detail"]
