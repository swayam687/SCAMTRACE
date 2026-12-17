# SCAMTRACE Evaluation Report (70-Sample Frozen Suite)

- **Generated:** 2026-12-16 19:04 UTC
- **Dataset:** `data/evaluation/eval_suite.json` (70 samples: 20 verified scam queries, 20 benign hard negatives, 10 unseen scam variations, 20 cross-lingual paraphrases across 4 groups × 5 languages)
- **Models Compared:** **SCAMTRACE (BharatGen Param 2, 1024-d L2-normalized)** vs **Baseline (Exact Keyword / Token Overlap)**

## Overall Comparison

| Metric | SCAMTRACE (Param 2) | Keyword Baseline | Delta |
| --- | ---: | ---: | ---: |
| **Recall@5** (40 in-scope scam queries) | **100.0%** | 87.5% | +12.5% |
| **Precision@1** (Exact Rank-1 Advisory ID) | **97.5%** | 82.5% | +15.0% |
| **Category Precision@1** | **100.0%** | 82.5% | +17.5% |
| **Cross-Language Retrieval Rate** (20 grouped queries) | **100.0%** | 75.0% | +25.0% |
| **False-Positive Rate on Benign** (20 hard negatives, lower is better) | **5.0%** | 15.0% | -10.0% |
| **No-Match Abstention Accuracy** (25 out-of-index/benign) | **96.0%** | 84.0% | +12.0% |
| **Scam DNA Cluster Precision** (4 groups × 5 languages) | **100.0%** | 100.0% | +0.0% |
| **Unseen Scam Category Generalization@5** (5 novel-surface scams) | **40.0%** | 40.0% | +0.0% |

## Per-Language Breakdown

| Language | Pos N | Benign N | SCAMTRACE Recall@5 | Baseline Recall@5 | SCAMTRACE P@1 | Baseline P@1 | SCAMTRACE Benign FPR | Baseline Benign FPR | SCAMTRACE Mean Sim |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| English (`en`) | 9 | 11 | **100.0%** | 100.0% | **88.9%** | 88.9% | 9.1% | 27.3% | 0.818 |
| Hindi (`hi`) | 10 | 3 | **100.0%** | 100.0% | **100.0%** | 90.0% | 0.0% | 0.0% | 0.846 |
| Hinglish (`hinglish`) | 8 | 2 | **100.0%** | 100.0% | **100.0%** | 100.0% | 0.0% | 0.0% | 0.808 |
| Kannada (`kn`) | 6 | 2 | **100.0%** | 66.7% | **100.0%** | 66.7% | 0.0% | 0.0% | 0.805 |
| Tamil (`ta`) | 7 | 2 | **100.0%** | 57.1% | **100.0%** | 57.1% | 0.0% | 0.0% | 0.807 |

## Scam DNA Dynamic Clustering Breakdown (20 Cross-Lingual Paraphrases)

| Assigned Cluster | Paraphrase Groups Grouped | Count | Purity |
| --- | --- | ---: | ---: |
| `DNA-001` | GRP-01 (majority `GRP-01`) | 5 | 100.0% |
| `DNA-002` | GRP-02 (majority `GRP-02`) | 5 | 100.0% |
| `DNA-003` | GRP-03 (majority `GRP-03`) | 5 | 100.0% |
| `DNA-004` | GRP-04 (majority `GRP-04`) | 5 | 100.0% |
