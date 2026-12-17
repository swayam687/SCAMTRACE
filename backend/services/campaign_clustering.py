"""Scam DNA cross-lingual campaign clustering service."""

from __future__ import annotations

import json
import re
import uuid
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import numpy as np

from backend.config import settings
from backend.database.db import get_connection, get_db_path, init_db
from backend.services.param2 import Param2Client, l2_normalize
from backend.services.privacy import scrub_pii

CLUSTER_SIMILARITY_THRESHOLD = 0.75

_HINGLISH_MARKERS = {
    "aapka", "aapki", "bijli", "turant", "karein", "karo", "hai", "nahi",
    "baje", "paisa", "paise", "khata", "band", "raat", "bhai", "kal", "aaj",
}
_MARATHI_MARKERS = {
    "आहे", "आहेत", "तुमचा", "तुमची", "तुमचे", "करू नका", "पाठवा",
    "त्वरित", "घोटाळा", "बनावट", "व्हॉट्सॲप", "असल्यास", "त्वरित",
}

DEMO_SEED_REPORTS: list[dict[str, Any]] = [
    # Cluster DNA-001: Digital Arrest Impersonation (PAT-001) — hi, kn, en
    {
        "report_id": "DEMO-001",
        "cluster_id": "DNA-001",
        "top_matched_pattern_id": "PAT-001",
        "similarity_to_pattern": 0.87,
        "match_state": "KNOWN_REFERENCE_MATCH",
        "hours_ago": 18,
        "text": (
            "सीबीआई मुंबई से बोल रहे हैं, आपके आधार कार्ड से जुड़े बैंक खाते में मनी लॉन्ड्रिंग पकड़ी गई है। "
            "तुरंत स्काइप वीडियो कॉल पर आएं, आप डिजिटल अरेस्ट में हैं और वेरिफिकेशन के लिए 50,000 रुपये ट्रांसफर करें।"
        ),
    },
    {
        "report_id": "DEMO-002",
        "cluster_id": "DNA-001",
        "top_matched_pattern_id": "PAT-001",
        "similarity_to_pattern": 0.84,
        "match_state": "KNOWN_REFERENCE_MATCH",
        "hours_ago": 11,
        "text": (
            "ನಾವು ಮುಂಬೈ ಸಿಬಿಐ ಸೈಬರ್ ಸೆಲ್‌ನಿಂದ ಮಾತನಾಡುತ್ತಿದ್ದೇವೆ. ನಿಮ್ಮ ಆಧಾರ್ ಕಾರ್ಡ್‌ಗೆ ಲಿಂಕ್ ಆದ ಖಾತೆಯಲ್ಲಿ "
            "ಹಣ ವರ್ಗಾವಣೆ ಪ್ರಕರಣ ದಾಖಲಾಗಿದೆ. ತಕ್ಷಣ ವೀಡಿಯೊ ಕಾಲ್‌ಗೆ ಬನ್ನಿ, ನೀವು ಡಿಜಿಟಲ್ ಅರೆಸ್ಟ್‌ನಲ್ಲಿದ್ದೀರಿ "
            "ಮತ್ತು ಪರಿಶೀಲನೆಗೆ ಹಣ ವರ್ಗಾಯಿಸಿ."
        ),
    },
    {
        "report_id": "DEMO-003",
        "cluster_id": "DNA-001",
        "top_matched_pattern_id": "PAT-001",
        "similarity_to_pattern": 0.89,
        "match_state": "KNOWN_REFERENCE_MATCH",
        "hours_ago": 5,
        "text": (
            "Urgent call from Mumbai Crime Branch CBI: your Aadhaar is flagged in a money laundering FIR. "
            "Stay on WhatsApp video call under digital arrest and transfer Rs 50,000 to RBI verification account immediately."
        ),
    },
    # Cluster DNA-002: Electricity Disconnection SMS (PAT-016) — ta, hi, en
    {
        "report_id": "DEMO-004",
        "cluster_id": "DNA-002",
        "top_matched_pattern_id": "PAT-016",
        "similarity_to_pattern": 0.86,
        "match_state": "KNOWN_REFERENCE_MATCH",
        "hours_ago": 16,
        "text": (
            "அவசர அறிவிப்பு: கடந்த மாத மின் கட்டணம் புதுப்பிக்கப்படாததால் இன்று இரவு 9:30 மணிக்கு "
            "உங்கள் மின்சாரம் துண்டிக்கப்படும். உடனடியாக மின்வாரிய அதிகாரி 9876543210 என்ற எண்ணை அழைக்கவும்."
        ),
    },
    {
        "report_id": "DEMO-005",
        "cluster_id": "DNA-002",
        "top_matched_pattern_id": "PAT-016",
        "similarity_to_pattern": 0.88,
        "match_state": "KNOWN_REFERENCE_MATCH",
        "hours_ago": 9,
        "text": (
            "बिजली विभाग चेतावनी: पिछले महीने का बिल अपडेट नहीं होने के कारण आज रात 9:30 बजे "
            "आपका बिजली कनेक्शन काट दिया जाएगा। तुरंत बिजली अधिकारी को 9876543210 पर कॉल करें।"
        ),
    },
    {
        "report_id": "DEMO-006",
        "cluster_id": "DNA-002",
        "top_matched_pattern_id": "PAT-016",
        "similarity_to_pattern": 0.90,
        "match_state": "KNOWN_REFERENCE_MATCH",
        "hours_ago": 3,
        "text": (
            "Dear customer, your electricity power will be disconnected tonight at 9:30 PM because your "
            "previous month's bill was not updated. Immediately call electricity officer at 9876543210."
        ),
    },
    # Cluster DNA-003: UPI QR Code Army Buyer Fraud (PAT-026) — kn, ta, hi
    {
        "report_id": "DEMO-007",
        "cluster_id": "DNA-003",
        "top_matched_pattern_id": "PAT-026",
        "similarity_to_pattern": 0.83,
        "match_state": "KNOWN_REFERENCE_MATCH",
        "hours_ago": 14,
        "text": (
            "ನಾನು ಆರ್ಮಿ ಅಧಿಕಾರಿಯಾಗಿದ್ದು ನಿಮ್ಮ ಪೀಠೋಪಕರಣವನ್ನು ಖರೀದಿಸಲು ಬಯಸುತ್ತೇನೆ. ಮುಂಗಡ ಹಣ ₹15,000 ಪಡೆಯಲು "
            "ನಾನು ಕಳುಹಿಸಿದ ಯುಪಿಐ ಕ್ಯೂಆರ್ ಕೋಡ್ ಸ್ಕ್ಯಾನ್ ಮಾಡಿ ನಿಮ್ಮ ಯುಪಿಐ ಪಿನ್ ನಮೂದಿಸಿ."
        ),
    },
    {
        "report_id": "DEMO-008",
        "cluster_id": "DNA-003",
        "top_matched_pattern_id": "PAT-026",
        "similarity_to_pattern": 0.85,
        "match_state": "KNOWN_REFERENCE_MATCH",
        "hours_ago": 8,
        "text": (
            "நான் ராணுவ அதிகாரி, உங்கள் பொருளை வாங்க விரும்புகிறேன். அட்வான்ஸ் ₹15,000 பெற "
            "நான் அனுப்பிய UPI QR கோடை ஸ்கேன் செய்து உங்கள் UPI PIN-ஐ உள்ளிடவும்."
        ),
    },
    {
        "report_id": "DEMO-009",
        "cluster_id": "DNA-003",
        "top_matched_pattern_id": "PAT-026",
        "similarity_to_pattern": 0.87,
        "match_state": "KNOWN_REFERENCE_MATCH",
        "hours_ago": 2,
        "text": (
            "मैं आर्मी ऑफिसर बोल रहा हूं और आपका सामान खरीदना चाहता हूं। एडवांस 15,000 रुपये पाने के लिए "
            "मेरे भेजे क्यूआर कोड को स्कैन करके अपना यूपीआई पिन डालें।"
        ),
    },
]


def detect_script_and_language(text: str) -> tuple[str, str]:
    """Detect dominant Unicode script and language tag for a report."""
    counts = {
        "Devanagari": len(re.findall(r"[\u0900-\u097F]", text)),
        "Kannada": len(re.findall(r"[\u0C80-\u0CFF]", text)),
        "Tamil": len(re.findall(r"[\u0B80-\u0BFF]", text)),
        "Telugu": len(re.findall(r"[\u0C00-\u0C7F]", text)),
        "Bengali": len(re.findall(r"[\u0980-\u09FF]", text)),
        "Malayalam": len(re.findall(r"[\u0D00-\u0D7F]", text)),
        "Gujarati": len(re.findall(r"[\u0A80-\u0AFF]", text)),
        "Gurmukhi": len(re.findall(r"[\u0A00-\u0A7F]", text)),
        "Latin": len(re.findall(r"[A-Za-z]", text)),
    }
    dominant_script, max_count = max(counts.items(), key=lambda kv: kv[1])
    if max_count == 0:
        return "Unknown", "unknown"

    if dominant_script == "Devanagari":
        is_marathi = any(marker in text for marker in _MARATHI_MARKERS)
        return "Devanagari", "mr" if is_marathi else "hi"

    script_to_lang = {
        "Kannada": "kn",
        "Tamil": "ta",
        "Telugu": "te",
        "Bengali": "bn",
        "Malayalam": "ml",
        "Gujarati": "gu",
        "Gurmukhi": "pa",
    }
    if dominant_script in script_to_lang:
        return dominant_script, script_to_lang[dominant_script]

    tokens = set(re.findall(r"[a-zA-Z]+", text.lower()))
    if len(tokens & _HINGLISH_MARKERS) >= 2:
        return "Latin", "hinglish"
    return "Latin", "en"


class CampaignClusteringService:
    """Groups cross-lingual scam reports dynamically into Scam DNA clusters."""

    def __init__(
        self,
        db_path: Path | None = None,
        param2_client: Param2Client | None = None,
        threshold: float = CLUSTER_SIMILARITY_THRESHOLD,
    ) -> None:
        self.db_path = db_path or get_db_path()
        self.param2_client = param2_client or Param2Client()
        self.threshold = threshold
        init_db(self.db_path)

    def _load_reports(self) -> list[dict[str, Any]]:
        with get_connection(self.db_path) as conn:
            rows = conn.execute(
                """
                SELECT
                    report_id, scrubbed_text, detected_language, detected_script,
                    created_at, top_matched_pattern_id, similarity_to_pattern,
                    match_state, cluster_id, is_demo_seed, vector_blob
                FROM scam_reports
                ORDER BY created_at DESC
                """
            ).fetchall()

        reports: list[dict[str, Any]] = []
        for row in rows:
            vec = np.frombuffer(row["vector_blob"], dtype=np.float32).copy()
            reports.append(
                {
                    "report_id": row["report_id"],
                    "scrubbed_text": row["scrubbed_text"],
                    "detected_language": row["detected_language"],
                    "detected_script": row["detected_script"],
                    "created_at": row["created_at"],
                    "top_matched_pattern_id": row["top_matched_pattern_id"],
                    "similarity_to_pattern": float(row["similarity_to_pattern"]),
                    "match_state": row["match_state"],
                    "cluster_id": row["cluster_id"],
                    "is_demo_seed": bool(row["is_demo_seed"]),
                    "vector": vec,
                }
            )
        return reports

    def _next_cluster_id(self, existing_reports: list[dict[str, Any]]) -> str:
        max_num = 0
        for rep in existing_reports:
            m = re.match(r"^DNA-(\d+)$", str(rep["cluster_id"]))
            if m:
                max_num = max(max_num, int(m.group(1)))
        return f"DNA-{max_num + 1:03d}"

    def _fetch_advisory(self, pattern_id: str | None) -> dict[str, Any] | None:
        if not pattern_id:
            return None
        with get_connection(self.db_path) as conn:
            row = conn.execute(
                """
                SELECT id, title, category, source_id, source_name, publication_date, source_url, safety_steps_json
                FROM verified_patterns
                WHERE id = ?
                """,
                (pattern_id,),
            ).fetchone()
        if not row:
            return None
        return {
            "id": row["id"],
            "title": row["title"],
            "category": row["category"],
            "source_id": row["source_id"],
            "source_name": row["source_name"],
            "publication_date": row["publication_date"],
            "source_url": row["source_url"],
            "safety_steps": json.loads(row["safety_steps_json"]),
        }

    def _build_cluster_summary(
        self,
        cluster_id: str,
        reports: list[dict[str, Any]],
        max_report_similarity: float | None = None,
        is_new_cluster: bool = False,
    ) -> dict[str, Any]:
        cluster_reports = [r for r in reports if r["cluster_id"] == cluster_id]
        languages = sorted({r["detected_language"] for r in cluster_reports})
        scripts = sorted({r["detected_script"] for r in cluster_reports})
        pattern_counts = Counter(
            r["top_matched_pattern_id"]
            for r in cluster_reports
            if r["top_matched_pattern_id"]
        )
        top_pattern_id = pattern_counts.most_common(1)[0][0] if pattern_counts else None
        advisory = self._fetch_advisory(top_pattern_id)

        return {
            "cluster_id": cluster_id,
            "is_new_cluster": is_new_cluster,
            "max_report_similarity": (
                round(max_report_similarity, 4) if max_report_similarity is not None else None
            ),
            "related_report_count": len(cluster_reports),
            "languages_involved": languages,
            "scripts_involved": scripts,
            "has_demo_seed": any(r["is_demo_seed"] for r in cluster_reports),
            "linked_advisory": advisory,
            "reports": [
                {
                    "report_id": r["report_id"],
                    "scrubbed_text": r["scrubbed_text"],
                    "detected_language": r["detected_language"],
                    "detected_script": r["detected_script"],
                    "created_at": r["created_at"],
                    "top_matched_pattern_id": r["top_matched_pattern_id"],
                    "similarity_to_pattern": round(r["similarity_to_pattern"], 4),
                    "match_state": r["match_state"],
                    "is_demo_seed": r["is_demo_seed"],
                }
                for r in cluster_reports
            ],
        }

    async def seed_demo_reports(self, force: bool = False) -> int:
        """Seed 9 illustrative cross-lingual demo reports (3 clusters x 3 languages)."""
        with get_connection(self.db_path) as conn:
            existing_demo = conn.execute(
                "SELECT COUNT(*) FROM scam_reports WHERE is_demo_seed = 1"
            ).fetchone()[0]
            if existing_demo >= len(DEMO_SEED_REPORTS) and not force:
                return int(existing_demo)
            if force:
                conn.execute("DELETE FROM scam_reports WHERE is_demo_seed = 1")
                conn.commit()

        now = datetime.now(timezone.utc)
        rows_to_insert: list[tuple[Any, ...]] = []
        for item in DEMO_SEED_REPORTS:
            scrubbed = scrub_pii(item["text"]).scrubbed_text
            script, lang = detect_script_and_language(scrubbed)
            vec = await self.param2_client.embed_query(
                scrubbed, dimensions=settings.param2_dimensions
            )
            vec = l2_normalize(vec).astype(np.float32)
            ts = (now - timedelta(hours=int(item["hours_ago"]))).isoformat()
            rows_to_insert.append(
                (
                    item["report_id"],
                    scrubbed,
                    lang,
                    script,
                    ts,
                    item["top_matched_pattern_id"],
                    float(item["similarity_to_pattern"]),
                    item["match_state"],
                    item["cluster_id"],
                    1,
                    vec.tobytes(),
                )
            )

        with get_connection(self.db_path) as conn:
            conn.executemany(
                """
                INSERT OR REPLACE INTO scam_reports (
                    report_id, scrubbed_text, detected_language, detected_script,
                    created_at, top_matched_pattern_id, similarity_to_pattern,
                    match_state, cluster_id, is_demo_seed, vector_blob
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                rows_to_insert,
            )
            conn.commit()

        return len(rows_to_insert)

    async def lookup_cluster(
        self,
        raw_or_scrubbed_text: str,
        report_vector: np.ndarray | None = None,
    ) -> dict[str, Any] | None:
        """Read-only Scam DNA cluster lookup without persisting the report."""
        scrubbed_text = scrub_pii(raw_or_scrubbed_text).scrubbed_text
        vec = (
            l2_normalize(report_vector).astype(np.float32)
            if report_vector is not None
            else l2_normalize(
                await self.param2_client.embed_query(
                    scrubbed_text, dimensions=settings.param2_dimensions
                )
            ).astype(np.float32)
        )

        existing = self._load_reports()
        if not existing:
            return None

        stored_matrix = np.vstack([r["vector"] for r in existing])
        sims = stored_matrix @ vec
        best_idx = int(np.argmax(sims))
        best_sim = float(sims[best_idx])
        if best_sim < self.threshold:
            return None

        matched_cluster_id = existing[best_idx]["cluster_id"]
        summary = self._build_cluster_summary(
            matched_cluster_id,
            existing,
            max_report_similarity=best_sim,
            is_new_cluster=False,
        )
        summary["saved_to_dna"] = False
        return summary

    async def submit_report(
        self,
        raw_or_scrubbed_text: str,
        top_matched_pattern_id: str | None,
        similarity_to_pattern: float,
        match_state: str,
        report_vector: np.ndarray | None = None,
    ) -> dict[str, Any]:
        """Scrub PII, embed if needed, match against stored reports (>= 0.75), and cluster."""
        scrubbed_text = scrub_pii(raw_or_scrubbed_text).scrubbed_text
        script, lang = detect_script_and_language(scrubbed_text)

        vec = (
            l2_normalize(report_vector).astype(np.float32)
            if report_vector is not None
            else l2_normalize(
                await self.param2_client.embed_query(
                    scrubbed_text, dimensions=settings.param2_dimensions
                )
            ).astype(np.float32)
        )

        existing = self._load_reports()
        best_sim = 0.0
        best_cluster_id: str | None = None

        if existing:
            stored_matrix = np.vstack([r["vector"] for r in existing])
            sims = stored_matrix @ vec
            best_idx = int(np.argmax(sims))
            best_sim = float(sims[best_idx])
            if best_sim >= self.threshold:
                best_cluster_id = existing[best_idx]["cluster_id"]

        is_new_cluster = best_cluster_id is None
        assigned_cluster_id = best_cluster_id or self._next_cluster_id(existing)
        report_id = f"RPT-{uuid.uuid4().hex[:8].upper()}"
        created_at = datetime.now(timezone.utc).isoformat()

        with get_connection(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO scam_reports (
                    report_id, scrubbed_text, detected_language, detected_script,
                    created_at, top_matched_pattern_id, similarity_to_pattern,
                    match_state, cluster_id, is_demo_seed, vector_blob
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?)
                """,
                (
                    report_id,
                    scrubbed_text,
                    lang,
                    script,
                    created_at,
                    top_matched_pattern_id,
                    float(similarity_to_pattern),
                    match_state,
                    assigned_cluster_id,
                    vec.tobytes(),
                ),
            )
            conn.commit()

        updated_reports = self._load_reports()
        cluster_summary = self._build_cluster_summary(
            assigned_cluster_id,
            updated_reports,
            max_report_similarity=best_sim if existing else None,
            is_new_cluster=is_new_cluster,
        )
        cluster_summary["saved_to_dna"] = True
        cluster_summary["submitted_report"] = {
            "report_id": report_id,
            "scrubbed_text": scrubbed_text,
            "detected_language": lang,
            "detected_script": script,
            "created_at": created_at,
            "is_demo_seed": False,
        }
        return cluster_summary

    def list_clusters(self) -> list[dict[str, Any]]:
        """List all Scam DNA clusters ordered by report count and recency."""
        reports = self._load_reports()
        cluster_ids = list(dict.fromkeys(r["cluster_id"] for r in reports))
        clusters = [self._build_cluster_summary(cid, reports) for cid in cluster_ids]
        clusters.sort(key=lambda c: c["related_report_count"], reverse=True)
        return clusters
