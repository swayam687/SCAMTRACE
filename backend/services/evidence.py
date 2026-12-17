"""Evidence and safety-guidance formatter for SCAMTRACE responses."""

from __future__ import annotations

from typing import Any

from backend.services.retrieval import RetrievalResult

DEFAULT_PRECAUTION_STEPS = [
    "Do not click unverified links, install .apk files, or share OTPs, UPI PINs, or Aadhaar details.",
    "Verify claims independently using the organization's official website or mobile app.",
    "If you experienced any financial loss, call 1930 immediately or report at cybercrime.gov.in.",
    "Report suspicious calls, SMS, or WhatsApp forwards on Chakshu at sancharsaathi.gov.in.",
]


def build_evidence_summary(retrieval: RetrievalResult) -> dict[str, Any]:
    """Build structured evidence cards and honest guidance from retrieval results."""
    top_match = retrieval.matches[0] if retrieval.matches else None
    if retrieval.match_state == "NO_VERIFIED_MATCH" or top_match is None:
        return {
            "headline": "No Verified Reference Match",
            "guidance": retrieval.state_notice,
            "primary_source": None,
            "safety_steps": DEFAULT_PRECAUTION_STEPS,
            "key_indicators": [],
        }

    return {
        "headline": top_match.title,
        "guidance": retrieval.state_notice,
        "primary_source": {
            "source_id": top_match.source_id,
            "source_name": top_match.source_name,
            "source_type": top_match.source_type,
            "publication_date": top_match.publication_date,
            "source_url": top_match.source_url,
        },
        "safety_steps": top_match.safety_steps,
        "key_indicators": top_match.key_indicators,
    }
