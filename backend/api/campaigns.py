"""Scam DNA campaign clusters and dashboard analytics endpoints."""

from __future__ import annotations

from collections import Counter
from typing import Any

from fastapi import APIRouter, Request

from backend.database.db import get_connection
from backend.services.campaign_clustering import CampaignClusteringService

router = APIRouter(tags=["campaigns"])


def _get_clustering(request: Request) -> CampaignClusteringService:
    clustering = getattr(request.app.state, "clustering_service", None)
    if clustering is None:
        clustering = CampaignClusteringService()
        request.app.state.clustering_service = clustering
    return clustering


@router.get("/campaigns")
async def list_campaigns(request: Request) -> dict[str, Any]:
    """Return all active Scam DNA clusters with grouped cross-lingual reports."""
    clustering = _get_clustering(request)
    clusters = clustering.list_clusters()
    return {
        "cluster_count": len(clusters),
        "total_reports": sum(c["related_report_count"] for c in clusters),
        "clusters": clusters,
    }


@router.get("/dashboard")
async def get_dashboard(request: Request) -> dict[str, Any]:
    """Return aggregate intelligence stats for Module 4."""
    clustering = _get_clustering(request)
    clusters = clustering.list_clusters()

    with get_connection(clustering.db_path) as conn:
        total_patterns = int(conn.execute("SELECT COUNT(*) FROM verified_patterns").fetchone()[0])
        cat_rows = conn.execute(
            """
            SELECT category, COUNT(*) AS cnt
            FROM verified_patterns
            GROUP BY category
            ORDER BY cnt DESC, category ASC
            """
        ).fetchall()
        source_rows = conn.execute(
            """
            SELECT
                sr.source_id,
                sr.name,
                sr.short_name,
                sr.source_type,
                sr.authority_level,
                sr.url,
                COUNT(vp.id) AS pattern_count
            FROM source_registry sr
            LEFT JOIN verified_patterns vp ON sr.source_id = vp.source_id
            GROUP BY sr.source_id
            ORDER BY pattern_count DESC, sr.name ASC
            """
        ).fetchall()
        report_rows = conn.execute(
            """
            SELECT r.detected_language, r.is_demo_seed, vp.category
            FROM scam_reports r
            LEFT JOIN verified_patterns vp ON r.top_matched_pattern_id = vp.id
            """
        ).fetchall()

    lang_counts = Counter(row["detected_language"] for row in report_rows)
    report_cat_counts = Counter(row["category"] for row in report_rows if row["category"])
    demo_count = sum(1 for row in report_rows if row["is_demo_seed"] == 1)
    user_count = sum(1 for row in report_rows if row["is_demo_seed"] == 0)

    category_breakdown = [
        {
            "category": row["category"],
            "verified_pattern_count": int(row["cnt"]),
            "dna_report_count": int(report_cat_counts.get(row["category"], 0)),
        }
        for row in cat_rows
    ]

    source_coverage = [
        {
            "source_id": row["source_id"],
            "name": row["name"],
            "short_name": row["short_name"],
            "source_type": row["source_type"],
            "authority_level": row["authority_level"],
            "url": row["url"],
            "pattern_count": int(row["pattern_count"]),
        }
        for row in source_rows
    ]

    language_distribution = [
        {"language": lang, "report_count": count}
        for lang, count in lang_counts.most_common()
    ]

    recent_clusters = [
        {
            "cluster_id": c["cluster_id"],
            "related_report_count": c["related_report_count"],
            "languages_involved": c["languages_involved"],
            "has_demo_seed": c["has_demo_seed"],
            "latest_report_at": max(
                (r["created_at"] for r in c["reports"]), default=None
            ),
            "linked_advisory": c["linked_advisory"],
        }
        for c in clusters
    ]

    return {
        "total_verified_references": total_patterns,
        "total_sources": len(source_coverage),
        "total_dna_clusters": len(clusters),
        "total_dna_reports": len(report_rows),
        "demo_seed_reports": demo_count,
        "user_submitted_reports": user_count,
        "category_breakdown": category_breakdown,
        "language_distribution": language_distribution,
        "source_coverage": source_coverage,
        "recent_clusters": recent_clusters,
        "available_categories": [row["category"] for row in cat_rows],
        "available_sources": [
            {"source_id": s["source_id"], "short_name": s["short_name"], "name": s["name"]}
            for s in source_coverage
        ],
    }
