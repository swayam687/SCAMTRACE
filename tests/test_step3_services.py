"""Tests for Step 3 core services: PII scrubbing, 3-state retrieval, and Scam DNA clustering."""

from __future__ import annotations

import asyncio
import shutil
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.database.db import get_db_path  # noqa: E402
from backend.services.campaign_clustering import (  # noqa: E402
    CampaignClusteringService,
    detect_script_and_language,
)
from backend.services.privacy import scrub_pii  # noqa: E402
from backend.services.retrieval import (  # noqa: E402
    NO_VERIFIED_MATCH_NOTICE,
    RetrievalService,
    classify_match_state,
)


def test_privacy_scrubber_redacts_all_indian_pii() -> None:
    """Verify phone, 12-digit ID, OTP, bank account, UPI ID, and email redaction."""
    raw = (
        "Call officer +91 98765 43210 or 8800112233 before 9:30 PM. "
        "Send Rs 15,000 to fraud99@ybl or email help.desk@gmail.com. "
        "Aadhaar 1234 5678 9012 linked to A/c 91234567890123. "
        "Share OTP is 482910 and pin 1234. Helpline 1930."
    )
    res = scrub_pii(raw)

    assert "[PHONE]" in res.scrubbed_text
    assert "[UPI_ID]" in res.scrubbed_text
    assert "[EMAIL]" in res.scrubbed_text
    assert "[ID_NUMBER]" in res.scrubbed_text
    assert "[BANK_ACCOUNT]" in res.scrubbed_text
    assert "[OTP]" in res.scrubbed_text

    # Sensitive values must be completely absent
    for secret in ("98765", "8800112233", "fraud99@ybl", "help.desk@gmail.com", "1234 5678 9012", "91234567890123", "482910", "1234"):
        assert secret not in res.scrubbed_text

    # Non-PII semantic context stays intact
    assert "9:30 PM" in res.scrubbed_text
    assert "15,000" in res.scrubbed_text
    assert "1930" in res.scrubbed_text
    assert set(res.redacted_types) == {"EMAIL", "UPI_ID", "BANK_ACCOUNT", "ID_NUMBER", "PHONE", "OTP"}
    assert res.pii_detected is True


def test_match_state_thresholds() -> None:
    """Verify honest 3-state classification boundaries."""
    assert classify_match_state(0.78)[0] == "KNOWN_REFERENCE_MATCH"
    assert classify_match_state(0.84)[0] == "KNOWN_REFERENCE_MATCH"
    assert classify_match_state(0.779)[0] == "RELATED_PATTERN"
    assert classify_match_state(0.66)[0] == "RELATED_PATTERN"
    state, notice = classify_match_state(0.659)
    assert state == "NO_VERIFIED_MATCH"
    assert notice == NO_VERIFIED_MATCH_NOTICE


def test_script_and_language_detection() -> None:
    assert detect_script_and_language("आपका बिजली बिल अपडेट नहीं है")[1] == "hi"
    assert detect_script_and_language("तुमचा वीज बिल भरला नाही आहे")[1] == "mr"
    assert detect_script_and_language("ನಿಮ್ಮ ವಿದ್ಯುತ್ ಸಂಪರ್ಕ ಕಡಿತಗೊಳ್ಳುತ್ತದೆ")[1] == "kn"
    assert detect_script_and_language("உங்கள் மின்சாரம் துண்டிக்கப்படும்")[1] == "ta"
    assert detect_script_and_language("Aapka bijli bill update nahi hai turant call karein")[1] == "hinglish"


def test_live_retrieval_and_scam_dna_clustering(tmp_path: Path) -> None:
    """End-to-end live Param 2 check for retrieval filtering, 3-state logic, and Scam DNA clustering."""
    db_copy = tmp_path / "scamtrace_test.db"
    shutil.copy2(get_db_path(), db_copy)

    async def _run() -> None:
        retriever = RetrievalService(db_path=db_copy)
        clustering = CampaignClusteringService(db_path=db_copy)

        seeded_count = await clustering.seed_demo_reports()
        assert seeded_count == 9

        clusters = clustering.list_clusters()
        assert len(clusters) == 3
        all_langs = {lang for c in clusters for lang in c["languages_involved"]}
        assert {"hi", "kn", "ta", "en"}.issubset(all_langs)
        assert all(c["has_demo_seed"] for c in clusters)
        assert all(r["is_demo_seed"] is True for c in clusters for r in c["reports"])

        # 1. Cross-lingual Hinglish electricity scam with PII -> scrub -> retrieve -> cluster into DNA-002
        raw_msg = (
            "Aapka bijli bill update nahi hua hai, aaj raat 9:30 baje power cut ho jayega. "
            "Turant officer 9811223344 par call karein."
        )
        scrubbed = scrub_pii(raw_msg)
        assert "9811223344" not in scrubbed.scrubbed_text
        assert "[PHONE]" in scrubbed.scrubbed_text

        ret = await retriever.retrieve(scrubbed.scrubbed_text, top_k=5)
        print(
            f"\n[Live Retrieval] top_match={ret.matches[0].id} score={ret.top_score:.4f} state={ret.match_state}"
        )
        assert len(ret.matches) == 5
        assert ret.match_state in ("KNOWN_REFERENCE_MATCH", "RELATED_PATTERN")
        assert ret.matches[0].category == "Electricity Disconnection SMS"

        # Test metadata filters (category + source_id)
        filtered = await retriever.retrieve(
            scrubbed.scrubbed_text,
            category="Electricity Disconnection SMS",
            source_id="i4c_cybercrime",
            top_k=5,
            query_vector=ret.query_vector,
        )
        assert len(filtered.matches) >= 1
        assert all(m.category == "Electricity Disconnection SMS" for m in filtered.matches)
        assert all(m.source_id == "i4c_cybercrime" for m in filtered.matches)

        # Cluster into existing Scam DNA cluster (>= 0.75)
        cluster_res = await clustering.submit_report(
            raw_or_scrubbed_text=scrubbed.scrubbed_text,
            top_matched_pattern_id=ret.matches[0].id,
            similarity_to_pattern=ret.top_score,
            match_state=ret.match_state,
            report_vector=ret.query_vector,
        )
        print(
            f"[Live Scam DNA] cluster_id={cluster_res['cluster_id']} "
            f"sim={cluster_res['max_report_similarity']} count={cluster_res['related_report_count']} "
            f"langs={cluster_res['languages_involved']}"
        )
        assert cluster_res["cluster_id"] == "DNA-002"
        assert cluster_res["is_new_cluster"] is False
        assert cluster_res["max_report_similarity"] >= 0.75
        assert cluster_res["related_report_count"] == 4
        assert "hinglish" in cluster_res["languages_involved"]
        assert cluster_res["linked_advisory"]["id"] == "PAT-016"

        # 2. Benign unrelated query -> NO_VERIFIED_MATCH
        benign = await retriever.retrieve(
            "Let us meet at Indiranagar metro station at 6 PM for filter coffee and masala dosa."
        )
        print(f"[Benign Retrieval] top_score={benign.top_score:.4f} state={benign.match_state}")
        assert benign.match_state == "NO_VERIFIED_MATCH"
        assert benign.state_notice == NO_VERIFIED_MATCH_NOTICE

    asyncio.run(_run())
