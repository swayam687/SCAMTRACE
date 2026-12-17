# SCAMTRACE Architecture

SCAMTRACE is an evidence-first cross-lingual scam intelligence network and citizen verification shield powered exclusively by **BharatGen Param 2 Embeddings** (`model: "param2-embedding"`, `dimensions: 1024`).

## 1. End-to-End Request Flow

```text
Citizen / Authority UI (React + Vite + Tailwind + shadcn/ui + Recharts)
   │  POST /api/analyze { message, category_filter, source_filter, save_to_dna }
   ▼
1. Regex PII Scrubber (backend/services/privacy.py)
   │  Redacts phones, 12-digit IDs, OTPs, bank accounts, UPI IDs, emails -> [PHONE], [OTP], [UPI_ID], ...
   ▼
2. Param 2 Query Embedding (backend/services/param2.py -> embed_query)
   │  POST /v1/embeddings {"model": "param2-embedding", "input": [scrubbed_text], "instruction": "Retrieve text based on user query.", "dimensions": 1024}
   │  L2-normalized via NumPy (unit norm = 1.000)
   ▼
3. Evidence Retrieval (backend/services/retrieval.py)
   │  Dot product against data/pattern_vectors.npy (38 x 1024 float32)
   │  Metadata lookup + optional category/source_id filtering in backend/database/scamtrace.db
   │  Honest 3-state verdict:
   │    - top_score >= 0.78          -> KNOWN_REFERENCE_MATCH
   │    - 0.66 <= top_score < 0.78  -> RELATED_PATTERN
   │    - top_score < 0.66           -> NO_VERIFIED_MATCH ("No verified reference found. This is not a safety clearance.")
   ▼
4. Scam DNA Clustering (backend/services/campaign_clustering.py)
   │  Reuses the 1024-d L2-normalized query vector
   │  Dot product against stored report vectors in SQLite (threshold >= 0.75)
   │  - save_to_dna=false -> read-only lookup_cluster()
   │  - save_to_dna=true  -> submit_report() assigns existing DNA-XXX or creates new cluster
   ▼
5. Structured JSON Response
      3-state verdict, Top-5 official advisories (source, date, URL), PII notice, Scam DNA cluster
```

## 2. Single-Model Disclosure (Param 2 Embedding Only)

- **Only AI Model Used:** BharatGen Param 2 Embedding (`param2-embedding`).
- **No LLMs, No Rerankers, No Auxiliary Encoders:** SCAMTRACE uses **zero** generative LLMs, **zero** `/v1/rerank` or `/v1/score` endpoints (explicitly blocked in `Param2Client._resolve_embeddings_url`), and **zero** XLM-R or translation models.
- **Static Multilingual UI:** All 10 citizen UI languages (`en`, `hi`, `kn`, `ta`, `mr`, `bn`, `te`, `gu`, `ml`, `pa`) use deterministic client-side dictionaries in `frontend/src/i18n.js`.

## 3. Complete Param 2 API Call Inventory

| Call Site | Method | Endpoint | Payload Format | Purpose |
| :--- | :--- | :--- | :--- | :--- |
| `backend/scripts/index_patterns.py` | `Param2Client.embed_documents()` | `POST /v1/embeddings` | `{"model": "param2-embedding", "input": [...], "dimensions": 1024}` (**no `instruction`**) | Offline indexing of 38 verified advisory passages into `data/pattern_vectors.npy` |
| `backend/services/retrieval.py` | `Param2Client.embed_query()` | `POST /v1/embeddings` | `{"model": "param2-embedding", "input": [scrubbed_text], "instruction": "Retrieve text based on user query.", "dimensions": 1024}` | Real-time cross-lingual retrieval of scrubbed user messages |
| `backend/services/campaign_clustering.py` | `Param2Client.embed_query()` | `POST /v1/embeddings` | Same `embed_query()` vector (reused from `retrieval.py` during `/api/analyze`; invoked directly when seeding demo reports) | Cross-lingual Scam DNA clustering (`dot_product >= 0.75`) |

## 4. Dual-Surface Frontend Architecture

- **Citizen View (Default, Light-First + Dark Mode):** Clean 2-step flow with an editorial serif header (`Instrument Serif` + `Inter`), 10-language switcher bar, paste/clear controls, one-click regional demo chips, animated `CountUp` match score, 3-step guidance with `Call 1930` & `Report on Chakshu` buttons, collapsible shadcn/ui `Accordion` proof, and a compact Scam DNA status card.
- **Authority Portal:** Accessed via the top-right `Citizen View | Authority Portal` tabs (`Tabs` + `Switch` for Light/Dark persisted in `localStorage`), presenting **Scam DNA Explorer** and **Threat Intelligence Dashboard** (Recharts `BarChart` + `PieChart`) with a clear production-restriction notice for I4C / cybercrime authorities.
