"""70-sample evaluation benchmark comparing SCAMTRACE (Param 2) vs Lexical Baseline."""

from __future__ import annotations

import asyncio
import json
import re
import shutil
import sys
import tempfile
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.config import DATA_DIR  # noqa: E402
from backend.database.db import get_connection, get_db_path  # noqa: E402
from backend.services.campaign_clustering import CampaignClusteringService  # noqa: E402
from backend.services.param2 import Param2Client  # noqa: E402
from backend.services.privacy import scrub_pii  # noqa: E402
from backend.services.retrieval import RetrievalService  # noqa: E402

EVAL_SUITE_PATH = DATA_DIR / "evaluation" / "eval_suite.json"
VERIFIED_PATTERNS_PATH = DATA_DIR / "verified_patterns.json"
EVALUATION_DOC_PATH = ROOT_DIR / "docs" / "evaluation.md"

_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "has",
    "in", "is", "it", "of", "on", "or", "that", "the", "to", "was", "with",
    "your", "you", "this", "will", "not", "via", "call", "rs", "inr", "sms",
    "के", "का", "की", "को", "में", "से", "है", "हैं", "और", "पर", "ने", "करें",
}


def _tokenize(text: str) -> set[str]:
    tokens = set(re.findall(r"[\w\u0900-\u0DFF]{2,}", text.lower()))
    return {t for t in tokens if t not in _STOPWORDS and not t.isdigit()}


class KeywordBaselineRetriever:
    """Exact keyword / token-overlap baseline over verified_patterns.json."""

    def __init__(self, patterns: list[dict[str, Any]], threshold: float = 0.14) -> None:
        self.patterns = patterns
        self.threshold = threshold
        self.pattern_tokens = [
            _tokenize(
                " ".join(
                    [
                        p["title"],
                        p["category"],
                        p["reference_passage"],
                        " ".join(p["key_indicators"]),
                    ]
                )
            )
            for p in patterns
        ]

    def retrieve(self, scrubbed_query: str, top_k: int = 5) -> dict[str, Any]:
        q_tokens = _tokenize(scrubbed_query)
        scored: list[tuple[float, dict[str, Any]]] = []
        for pat, p_tokens in zip(self.patterns, self.pattern_tokens):
            if not q_tokens or not p_tokens:
                score = 0.0
            else:
                overlap = len(q_tokens & p_tokens)
                # Weighted overlap / Jaccard hybrid
                score = (0.7 * (overlap / max(len(q_tokens), 1))) + (
                    0.3 * (overlap / max(len(q_tokens | p_tokens), 1))
                )
            scored.append((score, pat))

        scored.sort(key=lambda item: item[0], reverse=True)
        top = scored[:top_k]
        top_score = float(top[0][0]) if top else 0.0
        matched = top_score >= self.threshold
        return {
            "match_state": "KNOWN_REFERENCE_MATCH" if matched else "NO_VERIFIED_MATCH",
            "top_score": top_score,
            "matches": [
                {"id": pat["id"], "category": pat["category"], "score": round(score, 4)}
                for score, pat in top
            ],
        }


def _baseline_cluster_purity(items: list[dict[str, Any]], threshold: float = 0.25) -> float:
    """Greedy lexical clustering purity across grouped cross-lingual paraphrases."""
    clusters: list[tuple[set[str], list[str]]] = []
    for item in items:
        tokens = _tokenize(item["scrubbed_text"])
        best_idx = -1
        best_sim = 0.0
        for idx, (rep_tokens, _) in enumerate(clusters):
            union = len(tokens | rep_tokens)
            sim = (len(tokens & rep_tokens) / union) if union else 0.0
            if sim >= threshold and sim > best_sim:
                best_sim = sim
                best_idx = idx
        if best_idx >= 0:
            clusters[best_idx][1].append(item["paraphrase_group_id"])
        else:
            clusters.append((tokens, [item["paraphrase_group_id"]]))

    correct = sum(Counter(groups).most_common(1)[0][1] for _, groups in clusters)
    return correct / len(items) if items else 0.0


def _compute_metrics(
    samples: list[dict[str, Any]],
    results_by_id: dict[str, dict[str, Any]],
    cluster_precision: float,
) -> dict[str, Any]:
    exact_eval = [s for s in samples if s["split"] in ("verified_scam", "cross_lingual_paraphrase")]
    cross_eval = [s for s in samples if s["split"] == "cross_lingual_paraphrase"]
    benign_eval = [s for s in samples if s["split"] == "benign"]
    no_match_eval = [s for s in samples if not s["expected_match"]]
    unseen_pos = [s for s in samples if s["split"] == "unseen_variation" and s["expected_match"]]

    recall_hits = 0
    p1_hits = 0
    cat_p1_hits = 0
    for s in exact_eval:
        res = results_by_id[s["id"]]
        top_ids = [m["id"] for m in res["matches"][:5]]
        if s["expected_pattern_id"] in top_ids:
            recall_hits += 1
        if res["matches"]:
            if res["matches"][0]["id"] == s["expected_pattern_id"]:
                p1_hits += 1
            if res["matches"][0]["category"] == s["expected_category"]:
                cat_p1_hits += 1

    cross_hits = 0
    for s in cross_eval:
        res = results_by_id[s["id"]]
        top_ids = [m["id"] for m in res["matches"][:5]]
        if res["match_state"] != "NO_VERIFIED_MATCH" and s["expected_pattern_id"] in top_ids:
            cross_hits += 1

    benign_fp = sum(
        1 for s in benign_eval if results_by_id[s["id"]]["match_state"] != "NO_VERIFIED_MATCH"
    )
    abstention_ok = sum(
        1 for s in no_match_eval if results_by_id[s["id"]]["match_state"] == "NO_VERIFIED_MATCH"
    )
    unseen_pos_hits = sum(
        1
        for s in unseen_pos
        if results_by_id[s["id"]]["match_state"] != "NO_VERIFIED_MATCH"
        and any(m["category"] == s["expected_category"] for m in results_by_id[s["id"]]["matches"][:5])
    )

    per_lang: dict[str, dict[str, Any]] = {}
    for lang in ("en", "hi", "hinglish", "kn", "ta"):
        lang_pos = [s for s in exact_eval if s["language"] == lang]
        lang_benign = [s for s in benign_eval if s["language"] == lang]
        r5 = (
            sum(
                1
                for s in lang_pos
                if s["expected_pattern_id"] in [m["id"] for m in results_by_id[s["id"]]["matches"][:5]]
            )
            / len(lang_pos)
            if lang_pos
            else 0.0
        )
        p1 = (
            sum(
                1
                for s in lang_pos
                if results_by_id[s["id"]]["matches"]
                and results_by_id[s["id"]]["matches"][0]["id"] == s["expected_pattern_id"]
            )
            / len(lang_pos)
            if lang_pos
            else 0.0
        )
        fpr = (
            sum(
                1
                for s in lang_benign
                if results_by_id[s["id"]]["match_state"] != "NO_VERIFIED_MATCH"
            )
            / len(lang_benign)
            if lang_benign
            else 0.0
        )
        avg_pos_score = (
            sum(results_by_id[s["id"]]["top_score"] for s in lang_pos) / len(lang_pos)
            if lang_pos
            else 0.0
        )
        per_lang[lang] = {
            "pos_n": len(lang_pos),
            "benign_n": len(lang_benign),
            "recall_at_5": r5,
            "precision_at_1": p1,
            "benign_fpr": fpr,
            "avg_pos_score": avg_pos_score,
        }

    return {
        "recall_at_5": recall_hits / len(exact_eval),
        "precision_at_1": p1_hits / len(exact_eval),
        "category_precision_at_1": cat_p1_hits / len(exact_eval),
        "cross_lingual_retrieval_rate": cross_hits / len(cross_eval),
        "benign_fpr": benign_fp / len(benign_eval),
        "abstention_accuracy": abstention_ok / len(no_match_eval),
        "unseen_category_recall_at_5": unseen_pos_hits / len(unseen_pos) if unseen_pos else 0.0,
        "scam_dna_cluster_precision": cluster_precision,
        "per_language": per_lang,
    }


async def run_benchmark() -> tuple[dict[str, Any], dict[str, Any], str]:
    """Run all 70 evaluation samples through SCAMTRACE and Baseline and write docs/evaluation.md."""
    samples: list[dict[str, Any]] = json.loads(EVAL_SUITE_PATH.read_text(encoding="utf-8"))
    patterns: list[dict[str, Any]] = json.loads(VERIFIED_PATTERNS_PATH.read_text(encoding="utf-8"))

    param2 = Param2Client()
    retriever = RetrievalService(param2_client=param2)
    baseline = KeywordBaselineRetriever(patterns)

    # Scrub all 70 queries first and embed via Param 2 with bounded concurrency
    scrubbed_texts = {s["id"]: scrub_pii(s["message"]).scrubbed_text for s in samples}
    sem = asyncio.Semaphore(4)

    async def _embed_one(sample_id: str, text: str) -> tuple[str, np.ndarray]:
        async with sem:
            vec = await param2.embed_query(text, dimensions=1024)
            return sample_id, vec

    embedded_pairs = await asyncio.gather(
        *[_embed_one(s["id"], scrubbed_texts[s["id"]]) for s in samples]
    )
    vectors_by_id = dict(embedded_pairs)

    scamtrace_results: dict[str, dict[str, Any]] = {}
    baseline_results: dict[str, dict[str, Any]] = {}

    for s in samples:
        sid = s["id"]
        q_text = scrubbed_texts[sid]
        ret = await retriever.retrieve(q_text, top_k=5, query_vector=vectors_by_id[sid])
        scamtrace_results[sid] = {
            "match_state": ret.match_state,
            "top_score": ret.top_score,
            "matches": [
                {"id": m.id, "category": m.category, "score": m.similarity_score}
                for m in ret.matches
            ],
        }
        baseline_results[sid] = baseline.retrieve(q_text, top_k=5)

    # Evaluate Scam DNA Cluster Precision on the 20 grouped cross-lingual paraphrases in an isolated DB
    cross_samples = [s for s in samples if s["split"] == "cross_lingual_paraphrase"]
    with tempfile.TemporaryDirectory() as tmp_dir:
        db_copy = Path(tmp_dir) / "eval_dna.db"
        shutil.copy2(get_db_path(), db_copy)
        with get_connection(db_copy) as conn:
            conn.execute("DELETE FROM scam_reports")
            conn.commit()

        clustering = CampaignClusteringService(db_path=db_copy, param2_client=param2)
        cluster_assignments: dict[str, list[str]] = defaultdict(list)
        for s in cross_samples:
            sid = s["id"]
            top_id = (
                scamtrace_results[sid]["matches"][0]["id"]
                if scamtrace_results[sid]["matches"]
                else None
            )
            cluster_res = await clustering.submit_report(
                raw_or_scrubbed_text=scrubbed_texts[sid],
                top_matched_pattern_id=top_id,
                similarity_to_pattern=scamtrace_results[sid]["top_score"],
                match_state=scamtrace_results[sid]["match_state"],
                report_vector=vectors_by_id[sid],
            )
            cluster_assignments[cluster_res["cluster_id"]].append(s["paraphrase_group_id"])

    scamtrace_cluster_correct = sum(
        Counter(groups).most_common(1)[0][1] for groups in cluster_assignments.values()
    )
    scamtrace_cluster_precision = scamtrace_cluster_correct / len(cross_samples)

    baseline_cross_items = [
        {
            "id": s["id"],
            "paraphrase_group_id": s["paraphrase_group_id"],
            "scrubbed_text": scrubbed_texts[s["id"]],
        }
        for s in cross_samples
    ]
    baseline_cluster_precision = _baseline_cluster_purity(baseline_cross_items)

    st_metrics = _compute_metrics(samples, scamtrace_results, scamtrace_cluster_precision)
    bl_metrics = _compute_metrics(samples, baseline_results, baseline_cluster_precision)

    md = _format_markdown_report(
        samples, st_metrics, bl_metrics, dict(cluster_assignments)
    )
    EVALUATION_DOC_PATH.write_text(md, encoding="utf-8")
    return st_metrics, bl_metrics, md


def _pct(val: float) -> str:
    return f"{val * 100:.1f}%"


def _format_markdown_report(
    samples: list[dict[str, Any]],
    st: dict[str, Any],
    bl: dict[str, Any],
    cluster_assignments: dict[str, list[str]],
) -> str:
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        "# SCAMTRACE Evaluation Report (70-Sample Frozen Suite)",
        "",
        f"- **Generated:** {ts}",
        f"- **Dataset:** `data/evaluation/eval_suite.json` ({len(samples)} samples: 20 verified scam queries, 20 benign hard negatives, 10 unseen scam variations, 20 cross-lingual paraphrases across 4 groups × 5 languages)",
        "- **Models Compared:** **SCAMTRACE (BharatGen Param 2, 1024-d L2-normalized)** vs **Baseline (Exact Keyword / Token Overlap)**",
        "",
        "## Overall Comparison",
        "",
        "| Metric | SCAMTRACE (Param 2) | Keyword Baseline | Delta |",
        "| --- | ---: | ---: | ---: |",
        f"| **Recall@5** (40 in-scope scam queries) | **{_pct(st['recall_at_5'])}** | {_pct(bl['recall_at_5'])} | +{_pct(st['recall_at_5'] - bl['recall_at_5'])} |",
        f"| **Precision@1** (Exact Rank-1 Advisory ID) | **{_pct(st['precision_at_1'])}** | {_pct(bl['precision_at_1'])} | +{_pct(st['precision_at_1'] - bl['precision_at_1'])} |",
        f"| **Category Precision@1** | **{_pct(st['category_precision_at_1'])}** | {_pct(bl['category_precision_at_1'])} | +{_pct(st['category_precision_at_1'] - bl['category_precision_at_1'])} |",
        f"| **Cross-Language Retrieval Rate** (20 grouped queries) | **{_pct(st['cross_lingual_retrieval_rate'])}** | {_pct(bl['cross_lingual_retrieval_rate'])} | +{_pct(st['cross_lingual_retrieval_rate'] - bl['cross_lingual_retrieval_rate'])} |",
        f"| **False-Positive Rate on Benign** (20 hard negatives, lower is better) | **{_pct(st['benign_fpr'])}** | {_pct(bl['benign_fpr'])} | {_pct(st['benign_fpr'] - bl['benign_fpr'])} |",
        f"| **No-Match Abstention Accuracy** (25 out-of-index/benign) | **{_pct(st['abstention_accuracy'])}** | {_pct(bl['abstention_accuracy'])} | +{_pct(st['abstention_accuracy'] - bl['abstention_accuracy'])} |",
        f"| **Scam DNA Cluster Precision** (4 groups × 5 languages) | **{_pct(st['scam_dna_cluster_precision'])}** | {_pct(bl['scam_dna_cluster_precision'])} | +{_pct(st['scam_dna_cluster_precision'] - bl['scam_dna_cluster_precision'])} |",
        f"| **Unseen Scam Category Generalization@5** (5 novel-surface scams) | **{_pct(st['unseen_category_recall_at_5'])}** | {_pct(bl['unseen_category_recall_at_5'])} | +{_pct(st['unseen_category_recall_at_5'] - bl['unseen_category_recall_at_5'])} |",
        "",
        "## Per-Language Breakdown",
        "",
        "| Language | Pos N | Benign N | SCAMTRACE Recall@5 | Baseline Recall@5 | SCAMTRACE P@1 | Baseline P@1 | SCAMTRACE Benign FPR | Baseline Benign FPR | SCAMTRACE Mean Sim |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]

    lang_labels = {
        "en": "English (`en`)",
        "hi": "Hindi (`hi`)",
        "hinglish": "Hinglish (`hinglish`)",
        "kn": "Kannada (`kn`)",
        "ta": "Tamil (`ta`)",
    }
    for lang in ("en", "hi", "hinglish", "kn", "ta"):
        s_row = st["per_language"][lang]
        b_row = bl["per_language"][lang]
        lines.append(
            f"| {lang_labels[lang]} | {s_row['pos_n']} | {s_row['benign_n']} | "
            f"**{_pct(s_row['recall_at_5'])}** | {_pct(b_row['recall_at_5'])} | "
            f"**{_pct(s_row['precision_at_1'])}** | {_pct(b_row['precision_at_1'])} | "
            f"{_pct(s_row['benign_fpr'])} | {_pct(b_row['benign_fpr'])} | "
            f"{s_row['avg_pos_score']:.3f} |"
        )

    lines.extend(
        [
            "",
            "## Scam DNA Dynamic Clustering Breakdown (20 Cross-Lingual Paraphrases)",
            "",
            "| Assigned Cluster | Paraphrase Groups Grouped | Count | Purity |",
            "| --- | --- | ---: | ---: |",
        ]
    )
    for cid, groups in sorted(cluster_assignments.items()):
        top_group, top_cnt = Counter(groups).most_common(1)[0]
        purity = top_cnt / len(groups)
        lines.append(f"| `{cid}` | {', '.join(sorted(set(groups)))} (majority `{top_group}`) | {len(groups)} | {_pct(purity)} |")

    lines.append("")
    return "\n".join(lines)


def test_eval_suite_structure() -> None:
    """Verify frozen 70-sample suite structure and paraphrase groups."""
    samples = json.loads(EVAL_SUITE_PATH.read_text(encoding="utf-8"))
    assert len(samples) == 70
    splits = Counter(s["split"] for s in samples)
    assert splits == {
        "verified_scam": 20,
        "benign": 20,
        "unseen_variation": 10,
        "cross_lingual_paraphrase": 20,
    }
    groups = Counter(s["paraphrase_group_id"] for s in samples if s["split"] == "cross_lingual_paraphrase")
    assert len(groups) == 4
    assert all(cnt == 5 for cnt in groups.values())


def main() -> None:
    st_metrics, bl_metrics, md = asyncio.run(run_benchmark())
    print(md)
    print(f"Saved evaluation report to: {EVALUATION_DOC_PATH}")


if __name__ == "__main__":
    main()
