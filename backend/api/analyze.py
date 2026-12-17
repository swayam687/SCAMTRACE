"""Message analysis and one-click sample endpoints for SCAMTRACE."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from backend.config import settings
from backend.services.campaign_clustering import (
    CampaignClusteringService,
    detect_script_and_language,
)
from backend.services.evidence import build_evidence_summary
from backend.services.param2 import Param2APIError, Param2ConfigError
from backend.services.privacy import scrub_pii
from backend.services.rate_limit import InMemoryRateLimiter
from backend.services.retrieval import RetrievalService

logger = logging.getLogger(__name__)
router = APIRouter(tags=["analyze"])

analyze_rate_limiter = InMemoryRateLimiter(
    max_requests=settings.analyze_rate_limit,
    window_seconds=settings.analyze_rate_window_seconds,
)

DEMO_SAMPLES: list[dict[str, Any]] = [
    {
        "id": "SMP-01",
        "label": "Hindi Digital Arrest",
        "language": "Hindi",
        "category_hint": "Digital Arrest Impersonation",
        "is_benign": False,
        "message": (
            "मुंबई क्राइम ब्रांच और सीबीआई से बोल रहे हैं। आपका आधार 1234 5678 9012 मनी लॉन्ड्रिंग मामले से जुड़ा है। "
            "तुरंत स्काइप वीडियो कॉल पर आएं, आप डिजिटल अरेस्ट में हैं और वेरिफिकेशन के लिए 50,000 रुपये भेजें। "
            "कॉल +91 98765 43210।"
        ),
    },
    {
        "id": "SMP-02",
        "label": "Kannada Digital Arrest",
        "language": "Kannada",
        "category_hint": "Digital Arrest Impersonation",
        "is_benign": False,
        "message": (
            "ನಾವು ಮುಂಬೈ ಸಿಬಿಐ ಸೈಬರ್ ಸೆಲ್‌ನಿಂದ ಮಾತನಾಡುತ್ತಿದ್ದೇವೆ. ನಿಮ್ಮ ಆಧಾರ್ ಕಾರ್ಡ್‌ಗೆ ಲಿಂಕ್ ಆದ ಖಾತೆಯಲ್ಲಿ "
            "ಹಣ ವರ್ಗಾವಣೆ ಪ್ರಕರಣ ದಾಖಲಾಗಿದೆ. ತಕ್ಷಣ ವೀಡಿಯೊ ಕಾಲ್‌ಗೆ ಬನ್ನಿ, ನೀವು ಡಿಜಿಟಲ್ ಅರೆಸ್ಟ್‌ನಲ್ಲಿದ್ದೀರಿ "
            "ಮತ್ತು ಪರಿಶೀಲನೆಗೆ ಹಣ ವರ್ಗಾಯಿಸಿ."
        ),
    },
    {
        "id": "SMP-03",
        "label": "Tamil Electricity Cut",
        "language": "Tamil",
        "category_hint": "Electricity Disconnection SMS",
        "is_benign": False,
        "message": (
            "அவசர அறிவிப்பு: கடந்த மாத மின் கட்டணம் புதுப்பிக்கப்படாததால் இன்று இரவு 9:30 மணிக்கு "
            "உங்கள் மின்சாரம் துண்டிக்கப்படும். உடனடியாக மின்வாரிய அதிகாரி 9876543210 என்ற எண்ணை அழைக்கவும்."
        ),
    },
    {
        "id": "SMP-04",
        "label": "Hinglish Bank KYC",
        "language": "Hinglish",
        "category_hint": "Bank KYC & OTP Freeze",
        "is_benign": False,
        "message": (
            "SBI YONO Alert: Aapka PAN aur KYC expire ho gaya hai, aaj raat aapka account block ho jayega. "
            "Turant bit.ly/sbi-kyc-update par apna OTP 482910 aur details update karein ya 9811223344 par call karein."
        ),
    },
    {
        "id": "SMP-05",
        "label": "English Parcel Seizure",
        "language": "English",
        "category_hint": "Courier & Customs Seizure",
        "is_benign": False,
        "message": (
            "FedEx / Mumbai Customs Alert: A parcel sent from Mumbai to Taiwan in your name containing MDMA drugs "
            "and fake passports has been seized. Stay on the line to connect with Mumbai Police Narcotics officer."
        ),
    },
    {
        "id": "SMP-06",
        "label": "Benign Bank EMI SMS",
        "language": "English",
        "category_hint": "Legitimate Bank Alert",
        "is_benign": True,
        "message": (
            "HDFC Bank: Dear Customer, EMI of Rs. 8,450 for Auto Loan A/c XX4310 is due on 22-Dec-2026. "
            "Please maintain sufficient balance for auto-debit. Ignore if already paid."
        ),
    },
]


class AnalyzeRequest(BaseModel):
    """Incoming payload for cross-lingual evidence analysis."""

    message: str = Field(..., min_length=3, max_length=2000)
    category_filter: str | None = Field(default=None, max_length=120)
    source_filter: str | None = Field(default=None, max_length=120)
    save_to_dna: bool = False


def _get_services(request: Request) -> tuple[RetrievalService, CampaignClusteringService]:
    retrieval = getattr(request.app.state, "retrieval_service", None)
    clustering = getattr(request.app.state, "clustering_service", None)
    if retrieval is None:
        retrieval = RetrievalService()
        request.app.state.retrieval_service = retrieval
    if clustering is None:
        clustering = CampaignClusteringService()
        request.app.state.clustering_service = clustering
    return retrieval, clustering


@router.get("/samples")
async def get_demo_samples() -> dict[str, Any]:
    """Return 6 one-click demo inputs (5 cross-lingual scams + 1 benign EMI SMS)."""
    return {
        "count": len(DEMO_SAMPLES),
        "samples": DEMO_SAMPLES,
    }


@router.post("/analyze")
async def analyze_message(payload: AnalyzeRequest, request: Request) -> dict[str, Any]:
    """Scrub PII -> embed via Param 2 -> retrieve Top-5 evidence -> Scam DNA lookup."""
    analyze_rate_limiter.enforce(request)
    retrieval_service, clustering_service = _get_services(request)

    scrub_res = scrub_pii(payload.message)
    if not scrub_res.scrubbed_text.strip():
        raise HTTPException(status_code=400, detail="Message contains no analyzable text after scrubbing.")

    detected_script, detected_language = detect_script_and_language(scrub_res.scrubbed_text)

    try:
        retrieval_res = await retrieval_service.retrieve(
            scrubbed_query=scrub_res.scrubbed_text,
            category=payload.category_filter,
            source_id=payload.source_filter,
            top_k=5,
        )
    except Param2ConfigError as exc:
        logger.warning("Param 2 configuration error during /api/analyze: %s", exc)
        raise HTTPException(status_code=502, detail="Embedding service configuration error.") from exc
    except Param2APIError as exc:
        logger.warning("Param 2 API error during /api/analyze: %s", exc)
        raise HTTPException(
            status_code=502,
            detail="Embedding service temporarily unavailable. Please try again shortly.",
        ) from exc

    top_match_id = retrieval_res.matches[0].id if retrieval_res.matches else None

    if payload.save_to_dna:
        scam_dna = await clustering_service.submit_report(
            raw_or_scrubbed_text=scrub_res.scrubbed_text,
            top_matched_pattern_id=top_match_id,
            similarity_to_pattern=retrieval_res.top_score,
            match_state=retrieval_res.match_state,
            report_vector=retrieval_res.query_vector,
        )
    else:
        scam_dna = await clustering_service.lookup_cluster(
            raw_or_scrubbed_text=scrub_res.scrubbed_text,
            report_vector=retrieval_res.query_vector,
        )

    evidence_summary = build_evidence_summary(retrieval_res)
    redacted_notice = (
        f"PII scrubbed before embedding & storage: {', '.join(scrub_res.redacted_types)}"
        if scrub_res.pii_detected
        else "No sensitive PII patterns detected."
    )

    return {
        "match_state": retrieval_res.match_state,
        "state_notice": retrieval_res.state_notice,
        "similarity_metric_note": retrieval_res.similarity_metric_note,
        "top_score": round(retrieval_res.top_score, 4),
        "detected_language": detected_language,
        "detected_script": detected_script,
        "embedding_source": (
            "cached_sample_fallback" if retrieval_res.used_cached_sample else "live_api"
        ),
        "is_cached_sample_fallback": retrieval_res.used_cached_sample,
        "cache_notice": (
            "Cached Param 2 vector — event API key expired"
            if retrieval_res.used_cached_sample
            else None
        ),
        "privacy": {
            "pii_detected": scrub_res.pii_detected,
            "redacted_types": scrub_res.redacted_types,
            "redaction_counts": scrub_res.redaction_counts,
            "scrubbed_text": scrub_res.scrubbed_text,
            "notice": redacted_notice,
        },
        "evidence_summary": evidence_summary,
        "matches": [m.to_dict() for m in retrieval_res.matches],
        "scam_dna": scam_dna,
        "applied_filters": {
            "category_filter": retrieval_res.applied_filters["category"],
            "source_filter": retrieval_res.applied_filters["source_id"],
        },
    }
