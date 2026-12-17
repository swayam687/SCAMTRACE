"""Gate 3 test suite for SCAMTRACE core services."""

from __future__ import annotations

import asyncio
import shutil
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.database.db import get_db_path  # noqa: E402
from backend.services.campaign_clustering import CampaignClusteringService  # noqa: E402
from backend.services.privacy import scrub_pii  # noqa: E402
from backend.services.retrieval import NO_VERIFIED_MATCH_NOTICE, RetrievalService  # noqa: E402


def test_a_pii_scrubber_strips_phones_and_otps() -> None:
    """(a) Verify PII scrubber strips Indian phone numbers, OTPs, UPI IDs, IDs, bank accounts, and emails."""
    raw_message = (
        "Urgent CBI call from +91 98765 43210 and 8800112233. "
        "Verify Aadhaar 1234 5678 9012, A/c 91234567890123, UPI fraud99@ybl, "
        "email alert@gmail.com, and share OTP is 482910 immediately."
    )
    scrubbed = scrub_pii(raw_message)

    assert "+91 98765 43210" not in scrubbed.scrubbed_text
    assert "8800112233" not in scrubbed.scrubbed_text
    assert "482910" not in scrubbed.scrubbed_text
    assert "fraud99@ybl" not in scrubbed.scrubbed_text
    assert "1234 5678 9012" not in scrubbed.scrubbed_text
    assert "91234567890123" not in scrubbed.scrubbed_text
    assert "alert@gmail.com" not in scrubbed.scrubbed_text

    assert "[PHONE]" in scrubbed.scrubbed_text
    assert "[OTP]" in scrubbed.scrubbed_text
    assert "[UPI_ID]" in scrubbed.scrubbed_text
    assert "[ID_NUMBER]" in scrubbed.scrubbed_text
    assert "[BANK_ACCOUNT]" in scrubbed.scrubbed_text
    assert "[EMAIL]" in scrubbed.scrubbed_text
    assert "PHONE" in scrubbed.redacted_types
    assert "OTP" in scrubbed.redacted_types
    print(f"\n[Gate 3a] Redacted types: {scrubbed.redacted_types} | Scrubbed: {scrubbed.scrubbed_text}")


def test_b_hindi_digital_arrest_retrieves_i4c_advisory_rank_1() -> None:
    """(b) Verify a Hindi digital-arrest message retrieves the I4C advisory as Rank 1."""
    hindi_digital_arrest = (
        "मुंबई क्राइम ब्रांच और सीबीआई से बोल रहे हैं। आपका आधार कार्ड मनी लॉन्ड्रिंग मामले से जुड़ा पाया गया है। "
        "तुरंत स्काइप वीडियो कॉल पर जुड़ें, आपको डिजिटल अरेस्ट किया गया है और वेरिफिकेशन के लिए 50,000 रुपये भेजें। "
        "कॉल 9876543210, ओटीपी 482910।"
    )

    async def _run() -> None:
        scrubbed = scrub_pii(hindi_digital_arrest)
        assert "9876543210" not in scrubbed.scrubbed_text
        assert "482910" not in scrubbed.scrubbed_text

        retriever = RetrievalService()
        result = await retriever.retrieve(scrubbed.scrubbed_text, top_k=5)

        assert len(result.matches) == 5
        rank1 = result.matches[0]
        print(
            f"\n[Gate 3b] Rank 1: {rank1.id} | source_id={rank1.source_id} | "
            f"title='{rank1.title}' | score={rank1.similarity_score:.4f} | state={result.match_state}"
        )

        assert rank1.id == "PAT-001"
        assert rank1.source_id == "i4c_cybercrime"
        assert rank1.category == "Digital Arrest Impersonation"
        assert result.match_state in ("KNOWN_REFERENCE_MATCH", "RELATED_PATTERN")
        assert result.top_score >= 0.66

    asyncio.run(_run())


def test_c_scam_dna_groups_hindi_kannada_english_digital_arrest(tmp_path: Path) -> None:
    """(c) Verify Scam DNA dynamically groups Hindi + Kannada + English digital-arrest reports into one cluster."""
    db_copy = tmp_path / "scamtrace_gate3.db"
    shutil.copy2(get_db_path(), db_copy)

    async def _run() -> None:
        retriever = RetrievalService(db_path=db_copy)
        clustering = CampaignClusteringService(db_path=db_copy)

        # Clear scam_reports on the isolated test DB so clustering is proven from scratch
        from backend.database.db import get_connection
        with get_connection(db_copy) as conn:
            conn.execute("DELETE FROM scam_reports")
            conn.commit()

        benign = await retriever.retrieve(
            "HDFC Bank: EMI of Rs. 8,450 for Auto Loan A/c XX4310 is due on 22-Dec-2026."
        )
        print(f"\n[Gate 3c Benign] score={benign.top_score:.4f} state={benign.match_state}")
        assert benign.match_state == "NO_VERIFIED_MATCH"
        assert benign.state_notice == NO_VERIFIED_MATCH_NOTICE

        variants = [
            (
                "hi",
                "सीबीआई मुंबई से बोल रहे हैं, आपके आधार कार्ड से जुड़े बैंक खाते में मनी लॉन्ड्रिंग पकड़ी गई है। "
                "तुरंत स्काइप वीडियो कॉल पर आएं, आप डिजिटल अरेस्ट में हैं और वेरिफिकेशन के लिए 50,000 रुपये ट्रांसफर करें।",
            ),
            (
                "kn",
                "ನಾವು ಮುಂಬೈ ಸಿಬಿಐ ಸೈಬರ್ ಸೆಲ್‌ನಿಂದ ಮಾತನಾಡುತ್ತಿದ್ದೇವೆ. ನಿಮ್ಮ ಆಧಾರ್ ಕಾರ್ಡ್‌ಗೆ ಲಿಂಕ್ ಆದ ಖಾತೆಯಲ್ಲಿ "
                "ಹಣ ವರ್ಗಾವಣೆ ಪ್ರಕರಣ ದಾಖಲಾಗಿದೆ. ತಕ್ಷಣ ವೀಡಿಯೊ ಕಾಲ್‌ಗೆ ಬನ್ನಿ, ನೀವು ಡಿಜಿಟಲ್ ಅರೆಸ್ಟ್‌ನಲ್ಲಿದ್ದೀರಿ "
                "ಮತ್ತು ಪರಿಶೀಲನೆಗೆ ಹಣ ವರ್ಗಾಯಿಸಿ.",
            ),
            (
                "en",
                "Urgent call from Mumbai Crime Branch CBI: your Aadhaar is flagged in a money laundering FIR. "
                "Stay on WhatsApp video call under digital arrest and transfer Rs 50,000 to RBI verification account immediately.",
            ),
        ]

        assigned_clusters: list[str] = []
        final_cluster: dict = {}
        for expected_lang, text in variants:
            ret = await retriever.retrieve(text, top_k=5)
            final_cluster = await clustering.submit_report(
                raw_or_scrubbed_text=text,
                top_matched_pattern_id=ret.matches[0].id,
                similarity_to_pattern=ret.top_score,
                match_state=ret.match_state,
                report_vector=ret.query_vector,
            )
            assigned_clusters.append(final_cluster["cluster_id"])
            assert final_cluster["submitted_report"]["detected_language"] == expected_lang

        print(
            f"[Gate 3c Scam DNA] clusters={assigned_clusters} | final_sim={final_cluster['max_report_similarity']} | "
            f"count={final_cluster['related_report_count']} | langs={final_cluster['languages_involved']}"
        )
        assert len(set(assigned_clusters)) == 1
        assert final_cluster["related_report_count"] == 3
        assert final_cluster["languages_involved"] == ["en", "hi", "kn"]
        assert final_cluster["max_report_similarity"] >= 0.75
        assert final_cluster["linked_advisory"]["id"] == "PAT-001"

    asyncio.run(_run())
