# SCAMTRACE — India's Cross-Lingual Scam Intelligence Network

**SCAMTRACE** is an evidence-first cross-lingual scam shield that directly matches suspicious SMS and WhatsApp forwards written in any of 22 Indian languages to official English/Hindi cybercrime advisories and dynamically clusters regional scam campaigns—powered **exclusively by BharatGen Param 2 Embedding** with zero LLMs, zero translators, and zero rerankers.

---

## Live Demo & 5-Stage Judge Walkthrough

- **Live Web App (Vercel):** `https://<your-vercel-app>.vercel.app` *(placeholder — deploy from `frontend/` using [frontend/vercel.json](frontend/vercel.json))*
- **Backend API Health (Render):** `https://<your-render-api>.onrender.com/health` *(placeholder — deploy from repo root using [render.yaml](render.yaml))*

### 5-Step Judge Walkthrough
1. **Pick a Regional Sample in Citizen View:** Keep the default light-first **Citizen View** (or toggle Light/Dark mode and switch between 10 static Indian UI languages at the top) and click a **Hindi**, **Kannada**, or **Tamil** scam example.
2. **See Direct Cross-Lingual Match Without Translation:** Observe **HIGH RISK — Likely a Scam** (`KNOWN_REFERENCE_MATCH`, `>= 0.78`), tap **Call 1930** / **Report on Chakshu** safety actions, and expand **View Official Proof** to verify that the regional-language message matched an **English I4C / RBI / PIB advisory** directly in Param 2 vector space without translating a word.
3. **Test Honest Abstention on the Benign Sample:** Click **Real Bank EMI Alert** (`SMP-06`) and confirm SCAMTRACE returns **No Known Scam Found** (`NO_VERIFIED_MATCH`, `< 0.66`) with the explicit disclaimer: *"This does not guarantee it is safe. Never share OTPs or money."*
4. **Inspect Scam DNA in Authority Portal:** Switch the top-right toggle to **Authority Portal → Scam DNA Explorer** to inspect cross-lingual clusters (`DNA-001`–`DNA-003`) grouping Hindi, Kannada, Tamil, and English variants onto one canonical advisory (with **`Illustrative demo`** tags on seeded records).
5. **View the Threat Intelligence Dashboard:** Open the **Threat Intelligence Dashboard** tab inside **Authority Portal** to explore Recharts breakdowns by scam category, language distribution, verified source coverage, and active clusters.

---

## Why Citizen View vs. Authority Portal (Security & Anti-Abuse Design)

- **Preventing Threshold Reverse-Engineering & Script Harvesting:** Raw cosine similarity thresholds, full multi-language campaign feeds, and cross-lingual cluster variants are isolated inside the **Authority Portal** (intended in production for I4C / cybercrime law-enforcement access) so fraudsters cannot probe **Citizen View** to tune evasion scripts or harvest regional attack templates.
- **Zero-Storage PII Scrubbing Before Embedding (`backend/services/privacy.py`):** Before any message touches the Param 2 Embedding API or SQLite, deterministic regex rules redact 10-digit Indian phone numbers (`[PHONE]`), 4–6 digit OTPs (`[OTP]`), UPI IDs (`[UPI_ID]`), 12-digit ID numbers (`[ID_NUMBER]`), bank account numbers (`[BANK_ACCOUNT]`), PAN numbers (`[PAN_NUMBER]`), and emails (`[EMAIL]`).
- **API & Abuse Hardening:** `POST /api/analyze` enforces a strict `2,000`-character limit, an in-memory per-IP rate limit (`20` requests/minute), parameterized SQLite queries, locked-down CORS (`ALLOWED_ORIGINS`), and `rel="noopener noreferrer"` + `https:`/`http:` URL scheme sanitization on external proof links.

---

## System Architecture

```text
User Input (SMS / WhatsApp forward in any of 22 Indian languages)
   │
   ▼
PII Scrubber (backend/services/privacy.py)
   │  Redacts phone numbers, OTPs, UPI IDs, bank accounts, 12-digit IDs, PANs, emails
   ▼
BharatGen Param 2 Embedding API (POST /v1/embeddings, dimensions=1024, L2-normalized)
   │
   ├──────────────────────────────────────────┬──────────────────────────────────────────┐
   ▼                                          ▼                                          │
NumPy Dot-Product Retrieval               Scam DNA Clustering                            │
(Official Advisories: 38 x 1024 float32)  (Stored Reports: dot_product >= 0.75)          │
   │                                          │                                          │
   ▼                                          ▼                                          │
3-State Evidence Verdict                  Cross-Lingual Campaign Cluster (DNA-XXX)       │
 • >= 0.78      : KNOWN_REFERENCE_MATCH     Groups regional variants onto canonical      │
 • 0.66 - 0.779 : RELATED_PATTERN           advisory + displays "Illustrative demo" tags │
 • < 0.66       : NO_VERIFIED_MATCH                                                      │
   ("No verified reference found. This is not a safety clearance.")                      │
```

---

## Mandatory Param 2 Embedding API Disclosure

> **Single AI Model Guarantee:** **BharatGen Param 2 Embedding (`param2-embedding`)** is the **only AI model** used anywhere in SCAMTRACE. There are **zero LLMs**, **zero translation APIs**, **zero `/v1/rerank` or `/v1/score` calls** (explicitly rejected by `Param2Client._resolve_embeddings_url`), and **zero auxiliary encoders (no XLM-R)**. The 10-language UI switcher in `frontend/src/i18n.js` uses a static client-side dictionary.

| Stage & Code Location | Method | Endpoint | Payload Format (`dimensions=1024`) | Purpose |
| :--- | :--- | :--- | :--- | :--- |
| **Offline Indexing**<br>`backend/scripts/index_patterns.py` | `Param2Client.embed_documents()` | `POST /v1/embeddings` | `{"model": "param2-embedding", "input": texts, "dimensions": 1024}` *(**NO `instruction` field**)* | Embeds 38 official cybercrime advisory passages into `data/pattern_vectors.npy` |
| **Online Query & Scam DNA**<br>`backend/services/retrieval.py` &<br>`backend/services/campaign_clustering.py` | `Param2Client.embed_query()` | `POST /v1/embeddings` | `{"model": "param2-embedding", "input": [scrubbed_text], "instruction": "Retrieve text based on user query.", "dimensions": 1024}` | Embeds scrubbed user queries for Top-5 official advisory retrieval and reuses the L2-normalized vector (`dot_product >= 0.75`) for Scam DNA clustering |

---

## Evaluation & Benchmark Results

All benchmarks below were measured on our frozen **70-sample evaluation suite** (`data/evaluation/eval_suite.json`: 20 verified scam queries, 20 benign hard negatives, 10 unseen scam variations, and 20 cross-lingual paraphrases across English, Hindi, Hinglish, Kannada, and Tamil). Full breakdown in [docs/evaluation.md](docs/evaluation.md).

### Param 2 Embedding vs. Exact Keyword Search Baseline (`1024d`)

| Metric | SCAMTRACE (Param 2) | Keyword Baseline | Delta |
| :--- | ---: | ---: | ---: |
| **Recall@5** (40 in-scope scam queries) | **100.0%** | 87.5% | +12.5% |
| **Precision@1** (Exact Rank-1 Advisory ID) | **97.5%** | 82.5% | +15.0% |
| **Category Precision@1** | **100.0%** | 82.5% | +17.5% |
| **Cross-Language Retrieval Rate** (20 grouped queries) | **100.0%** | 75.0% | +25.0% |
| **False-Positive Rate on Benign** (20 hard negatives, lower is better) | **5.0%** | 15.0% | -10.0% |
| **No-Match Abstention Accuracy** (25 out-of-index / benign) | **96.0%** | 84.0% | +12.0% |
| **Scam DNA Cluster Precision** (4 groups × 5 languages) | **100.0%** | 100.0% | +0.0% |
| **Unseen Scam Category Generalization@5** (5 novel-surface scams) | **40.0%** | 40.0% | +0.0% |

*Per-language highlights (`1024d` Param 2 vs. Keyword Baseline):* Tamil Recall@5 jumps from **57.1% → 100.0%** (`+42.9%`) and Kannada Recall@5 jumps from **66.7% → 100.0%** (`+33.3%`), with **0.0% benign FPR** across Hindi, Hinglish, Kannada, and Tamil.

### Matryoshka Truncation Comparison (`1024d` vs. `512d` vs. `256d`)

Prefix-slicing `param2-embedding` vectors and re-L2-normalizing via NumPy yields zero degradation across the 70-sample benchmark while reducing vector memory/storage by up to **4×** (`256d`):

| Embedding Dimensions | Recall@5 | Precision@1 | Cross-Language Rate | Benign FPR | Abstention Accuracy | Unseen Generalization@5 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **`1024d`** *(Production Default)* | **100.0%** | **97.5%** | **100.0%** | **5.0%** | **96.0%** | **40.0%** |
| **`512d`** *(Matryoshka Slice)* | **100.0%** | **97.5%** | **100.0%** | **5.0%** | **96.0%** | **40.0%** |
| **`256d`** *(Matryoshka Slice)* | **100.0%** | **97.5%** | **100.0%** | **5.0%** | **96.0%** | **40.0%** |

We retain **`1024d`** in production so emerging unseen vectors keep maximum semantic separation near the `0.66` / `0.78` boundaries.

### Honest Failure Analysis & Guardrails

1. **Legitimate Bank / UPI Credit Vocabulary Overlap (`EVAL-033`, Benign FPR = 5.0%):** A genuine ICICI Bank credit SMS (`"Your A/c XX7812 is credited with Rs 1,500.00 via UPI Ref..."`) scored `0.6740` (`RELATED_PATTERN`, just above `0.66`) against a Bank KYC/UPI scam advisory (`PAT-022`) because real and spoofed bank SMS share nearly identical banking/UPI keywords.
2. **Novel Emerging Scam Surfaces (`EVAL-042` / `EVAL-043` / `EVAL-044`):** Brand-new lures absent from the 38-record index—such as a Traffic e-Challan `.apk` attachment (`EVAL-042`, score `0.6358`), a Hindi AI voice-clone relative accident UPI plea (`EVAL-043`, score `0.6574`), and a Kannada FASTag `bit.ly` blacklist threat (`EVAL-044`, score `0.6291`)—fall just below the `0.66` cutoff.
3. **Zero-AI Mitigation Strategy:** Scrubbing variable PII tokens (`[BANK_ACCOUNT]`, `[PHONE]`, `[UPI_ID]`, `[OTP]`, `[PAN_NUMBER]`) removes distracting digit strings before embedding, while our `NO_VERIFIED_MATCH` (`< 0.66`) state explicitly states **"No verified reference found. This is not a safety clearance."** and always shows core safety precautions (never install `.apk` files, never share OTP/UPI PIN, call `1930`, report on Chakshu). Adding new advisory vectors requires only updating `data/verified_patterns.json` and re-running the indexer—no model retraining.

---

## Data Provenance & Attribution

- **Official & Attributed Advisory Sources (`data/source_registry.json`, 38 records in `data/verified_patterns.json`):**
  - **I4C / Cyber Dost (MHA)** (`https://cybercrime.gov.in/`) — 11 records
  - **RBI BE(A)WARE & RBI Sachet** (`https://sachet.rbi.org.in/`) — 10 records
  - **PIB Fact Check** (`https://pib.gov.in/`) — 7 records
  - **DoT Sanchar Saathi Chakshu** (`https://sancharsaathi.gov.in/`) — 4 records
  - **NPCI UPI Safety Guidelines** (`https://www.npci.org.in/what-we-do/upi/safety-guidelines`) — 3 records
  - **BOOM FactCheck** (`https://www.boomlive.in/fact-check`) — 2 attributed records
  - **Alt News** (`https://www.altnews.in/`) — 1 attributed record
- **Illustrative Demo Seeds Disclosure:** The **9 seeded Scam DNA reports** (`DEMO-001`–`DEMO-009` across `DNA-001`–`DNA-003`) preloaded in `backend/database/scamtrace.db` are synthetic illustrative examples strictly tagged `"is_demo_seed": true` in API responses and badged **`Illustrative demo`** in the Authority Portal. Full policy in [docs/data_provenance.md](docs/data_provenance.md).
- **Open-Source UI & Security Tooling Credits:** Built with **React**, **Vite**, **Tailwind CSS**, **shadcn/ui** (Radix UI Tabs/Switch/Accordion), **Recharts**, **Lucide icons**, and **@react-bits** (`CountUp`); audited with **impeccable**, **kill-ai-slop**, **Bandit**, **pip-audit**, **npm audit**, **Semgrep CE**, and **Gitleaks**.

---

## 2-Command Local Setup & Future Scope

First copy `.env.example` to `.env` with your `PARAM2_API_URL` and `PARAM2_API_KEY`, then run:

```bash
# Command 1 — Start FastAPI backend (from SCAMTRACE/)
pip install -r backend/requirements.txt && uvicorn backend.main:app --host 127.0.0.1 --port 8000

# Command 2 — Start React frontend (from SCAMTRACE/frontend/)
npm install && npm run dev -- --host 127.0.0.1 --port 5173
```

**Future Scope:** Package SCAMTRACE's edge PII-scrubber and Param 2 cross-lingual check into an **Android `NotificationListenerService` companion app** that passively inspects incoming SMS/WhatsApp notifications in real time and alerts citizens in their preferred local language before they tap a fraudulent link or share an OTP.
