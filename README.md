# SCAMTRACE — India's Cross-Lingual Scam Intelligence Network

<p align="center">
  <strong>Detect the signal. Trace the source. Protect the citizen.</strong><br/>
  <em>Evidence-first cross-lingual scam defense across 22 Indian languages — powered exclusively by BharatGen Param 2 Embedding.</em>
</p>

**SCAMTRACE** directly matches suspicious SMS and WhatsApp forwards written in any of 22 Indian languages to official English/Hindi cybercrime advisories and dynamically clusters regional scam campaigns—with **zero LLMs, zero translators, and zero rerankers**.

- **Who it's for:** Everyday Indian smartphone users (especially families and elders receiving regional WhatsApp/SMS forwards) and cybercrime analysts (I4C / State Police) tracking cross-state scam waves.
- **Languages supported & tested:** Accepts messages in all **22 scheduled Indian languages + English** via Param 2 Embedding; quantitatively benchmarked on **English, Hindi, Hinglish, Kannada, and Tamil**; UI safety instructions localized in **10 Indian languages** (`English`, `हिन्दी`, `ಕನ್ನಡ`, `தமிழ்`, `मराठी`, `বাংলা`, `తెలుగు`, `ગુજરાતી`, `മലയാളം`, `ਪੰਜਾਬੀ`).

### The Real-World Problem: Native-Language Scams vs. General AI Chatbots

- **Why Scammers Use Native Languages:** Fraudsters intentionally send WhatsApp and SMS lures in the victim's own mother tongue (*e.g., an urgent Tamil power-cut notice, a Kannada Digital Arrest threat, or Hinglish Bank KYC panic*) because regional phrasing feels genuine and catches families and elders off guard.
- **Why ChatGPT & Generic AI Bots Fall Short:** General-purpose LLMs face Indic script/slang barriers, add multi-step translation fragility, risk hallucinating fake legal advice or wrong helpline numbers, and carry **high token costs and latency** when analyzing millions of citizen forwards across India.
- **Why BharatGen Param 2 Embedding Solves Both:** **Param 2 Embedding** understands all **22 scheduled Indian languages + English** natively in one vector space—matching a Tamil, Kannada, or Hindi forward directly against an English I4C, RBI, or PIB advisory with **zero hallucinations, zero generative token bloat, and tiny compute cost**. SCAMTRACE then displays **short, deterministic, evidence-first action suggestions in the user's own language** across 10 localized UI scripts (`Call 1930`, `Report on Chakshu`, and verbatim official proof).

---

## Live Demo, Visual Proof & 5-Stage Judge Walkthrough

- **Live Web App (Vercel):** https://scamtrace1.vercel.app
- **Backend API Health (Render):** https://scamtrace-5m6c.onrender.com/health — **(Note: Render free tier may take 30–50s to wake up on the first request.)**
- **Post-9 PM / API Expiry Resilience:** Pre-computed Param 2 query vectors for all 6 built-in demo samples (`SMP-01`–`SMP-06`) are stored in [data/sample_vectors.json](data/sample_vectors.json). If the event API key returns HTTP `401`/`403` after submissions close, `Param2Client` automatically falls back to the cached Param 2 vector for built-in samples and surfaces a visible **`Cached Param 2 vector — event API key expired`** badge in Citizen View so judges can run the entire 5-step walkthrough anytime. *(Custom user messages still require an active key and fail closed with HTTP `502` rather than fabricating matches.)*

### UI Screenshots (`extra/`)

| 1. Citizen View (Light Mode, Hindi — High Risk + Helpline) | 2. Cross-Lingual Match (Tamil SMS → English I4C Official Proof) |
| :---: | :---: |
| ![Citizen View Hindi High Risk](extra/citizen-hindi-high-risk.png) | ![Cross-Lingual Official Proof](extra/citizen-crosslingual-proof.png) |

| 3. Authority Portal (Dark Mode — Scam DNA Cross-Lingual Clustering) |
| :---: |
| ![Authority Portal Dark Mode Scam DNA](extra/authority-dark-scam-dna.png) |

### 5-Step Judge Walkthrough
1. **Pick a Regional Sample in Citizen View:** Keep the default light-first **Citizen View** (or toggle Light/Dark mode and switch between 10 static Indian UI languages at the top) and click a **Hindi**, **Kannada**, or **Tamil** scam example.
2. **See Direct Cross-Lingual Match Without Translation:** Observe **HIGH RISK — Likely a Scam** (`KNOWN_REFERENCE_MATCH`, `>= 0.78`), tap **Call 1930** / **Report on Chakshu** safety actions, and expand **View Official Proof** to verify that the regional-language message matched an **English I4C / RBI / PIB advisory** directly in Param 2 vector space without translating a word.
3. **Test Honest Abstention on the Benign Sample:** Click **Real Bank EMI Alert** (`SMP-06`) and confirm SCAMTRACE returns **No Known Scam Found** (`NO_VERIFIED_MATCH`, `< 0.66`) with the explicit disclaimer: *"This does not guarantee it is safe. Never share OTPs or money."*
4. **Inspect Scam DNA in Authority Portal:** Switch the top-right toggle to **Authority Portal → Scam DNA Explorer** to inspect cross-lingual clusters (`DNA-001`–`DNA-003`) grouping Hindi, Kannada, Tamil, and English variants onto one canonical advisory (with **`Illustrative demo`** tags on seeded records).
5. **View the Threat Intelligence Dashboard:** Open the **Threat Intelligence Dashboard** tab inside **Authority Portal** to explore Recharts breakdowns by scam category, language distribution, verified source coverage, and active clusters.

---

## Why Citizen View vs. Authority Portal (Security, Privacy & Responsible Use)

- **Preventing Threshold Reverse-Engineering & Script Harvesting:** Raw cosine similarity thresholds, full multi-language campaign feeds, and cross-lingual cluster variants are isolated inside the **Authority Portal** (intended in production for I4C / cybercrime law-enforcement access) so fraudsters cannot probe **Citizen View** to tune evasion scripts or harvest regional attack templates.
- **Zero-Storage PII Scrubbing Before Embedding (`backend/services/privacy.py`):** Before any message touches the Param 2 Embedding API or SQLite, deterministic regex rules redact 10-digit Indian phone numbers (`[PHONE]`), 4–6 digit OTPs (`[OTP]`), UPI IDs (`[UPI_ID]`), 12-digit ID numbers (`[ID_NUMBER]`), bank account numbers (`[BANK_ACCOUNT]`), PAN numbers (`[PAN_NUMBER]`), and emails (`[EMAIL]`).
- **API & Abuse Hardening:** `POST /api/analyze` enforces a strict `2,000`-character limit, an in-memory per-IP rate limit (`20` requests/minute), parameterized SQLite queries, locked-down CORS (`ALLOWED_ORIGINS`), and `rel="noopener noreferrer"` + `https:`/`http:` URL scheme sanitization on external proof links.
- **Responsible Use & Non-Attribution:** SCAMTRACE is a citizen awareness and investigative-triage tool—not a law-enforcement agency or bank. Automated Scam DNA clusters are leads for human review, not legal proof of criminal identity, and `NO_VERIFIED_MATCH` is never presented as a safety guarantee.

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
   │  (Falls back to data/sample_vectors.json on HTTP 401/403 ONLY for built-in SMP-01..06)
   ├──────────────────────────────────────────┬──────────────────────────────────────────┐
   ▼                                          ▼                                          │
NumPy Dot-Product Retrieval               Scam DNA Clustering                            │
(Official Advisories: 38 x 1024 float32)  (Stored Reports: dot_product >= 0.75)          │
   │                                          │                                          │
   ▼                                          ▼                                          │
3-State Evidence Verdict                  Cross-Lingual Campaign Cluster (DNA-XXX)       │
- >= 0.78      : KNOWN_REFERENCE_MATCH     Groups regional variants onto canonical      │
- 0.66 - 0.779 : RELATED_PATTERN           advisory + displays "Illustrative demo" tags │
- < 0.66       : NO_VERIFIED_MATCH                                                      │
   ("No verified reference found. This is not a safety clearance.")                      │
```

---

## Mandatory Param 2 Embedding API Disclosure

> **Single AI Model Guarantee:** **BharatGen Param 2 Embedding (`param2-embedding`)** is the **only AI model** used anywhere in SCAMTRACE. Verified across `backend/`, `frontend/src/`, `backend/requirements.txt`, and `frontend/package.json`: **zero LLMs**, **zero translation APIs**, **zero `/v1/rerank` or `/v1/score` calls** (explicitly blocked in `Param2Client._resolve_embeddings_url`), and **zero auxiliary encoders (no XLM-R)**. The 10-language UI switcher in `frontend/src/i18n.js` uses a static client-side dictionary.

| Stage & Code Location | Method | Endpoint | Payload Format (`dimensions=1024`) | Purpose |
| :--- | :--- | :--- | :--- | :--- |
| **Offline Indexing**<br>`backend/scripts/index_patterns.py` | `Param2Client.embed_documents()` | `POST /v1/embeddings` | `{"model": "param2-embedding", "input": texts, "dimensions": 1024}` *(**NO `instruction` field**)* | Embeds 38 official cybercrime advisory passages into `data/pattern_vectors.npy` |
| **Offline Sample Pre-Cache**<br>`backend/scripts/cache_sample_vectors.py` | `Param2Client.embed_query()` | `POST /v1/embeddings` | `{"model": "param2-embedding", "input": [scrubbed_text], "instruction": "Retrieve text based on user query.", "dimensions": 1024}` | Pre-computes exact `SMP-01`–`SMP-06` vectors into `data/sample_vectors.json` for post-event expiry resilience |
| **Online Query & Scam DNA**<br>`backend/services/retrieval.py` &<br>`backend/services/campaign_clustering.py` | `Param2Client.embed_query()` *(via `embed_query_with_meta`)* | `POST /v1/embeddings` | `{"model": "param2-embedding", "input": [scrubbed_text], "instruction": "Retrieve text based on user query.", "dimensions": 1024}` | Embeds scrubbed user queries for Top-5 official advisory retrieval and reuses the L2-normalized vector (`dot_product >= 0.75`) for Scam DNA clustering |

---

## Evaluation & Benchmark Results

**Reproduce with 1 command:**
```bash
python tests/retrieval_metrics.py
```

Evaluated on our frozen **70-sample suite** ([data/evaluation/eval_suite.json](data/evaluation/eval_suite.json): 20 verified scam queries, 20 benign hard negatives, 10 unseen scam variations, and 20 cross-lingual paraphrases across English, Hindi, Hinglish, Kannada, and Tamil). Full per-language metrics in [docs/evaluation.md](docs/evaluation.md).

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

Prefix-slicing `param2-embedding` vectors and re-L2-normalizing via NumPy achieves **0.0% accuracy drop** across our 70-sample evaluation suite even at `256d`:

| Embedding Dimensions | Recall@5 | Precision@1 | Cross-Language Rate | Benign FPR | Abstention Accuracy | Unseen Generalization@5 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **`1024d`** *(Production Default)* | **100.0%** | **97.5%** | **100.0%** | **5.0%** | **96.0%** | **40.0%** |
| **`512d`** *(Matryoshka Slice)* | **100.0%** | **97.5%** | **100.0%** | **5.0%** | **96.0%** | **40.0%** |
| **`256d`** *(Matryoshka Slice)* | **100.0%** | **97.5%** | **100.0%** | **5.0%** | **96.0%** | **40.0%** |

**India-Scale Payoff:** A **4× smaller `256d` vector footprint** with zero accuracy loss means millions of citizen scam reports can be clustered in RAM on a single low-cost server—or inside a future on-device Android app—at population scale. We retain `1024d` in production for maximum semantic margin near boundaries.

### Honest Failure Analysis & "1 Advisory → 22 Languages" Agility

1. **Legitimate Bank / UPI Credit Vocabulary Overlap (`EVAL-033`, Benign FPR = 5.0%):** A genuine ICICI Bank credit SMS (`"Your A/c XX7812 is credited with Rs 1,500.00 via UPI Ref..."`) scored `0.6740` (`RELATED_PATTERN`, just above `0.66`) against a Bank KYC/UPI advisory (`PAT-022`) because authentic bank receipts and bank-freeze scams share overlapping financial tokens.
2. **Novel Emerging Scam Surfaces (`EVAL-042` / `EVAL-043` / `EVAL-044`):** Brand-new lures outside our 38-record index—a Traffic e-Challan `.apk` attachment (`EVAL-042`, score `0.6358`), a Hindi AI voice-clone relative accident plea (`EVAL-043`, score `0.6574`), and a Kannada FASTag `bit.ly` blacklist notice (`EVAL-044`, score `0.6291`)—fall just below the `0.66` threshold (`NO_VERIFIED_MATCH`).
3. **"1 Advisory → 22 Languages" Agility & Guardrail Mitigation:** Pre-embedding PII scrubbing strips volatile numbers (`[BANK_ACCOUNT]`, `[PHONE]`, `[UPI_ID]`, `[OTP]`, `[PAN_NUMBER]`), while `NO_VERIFIED_MATCH` (`< 0.66`) refuses false safety assurances (*"No verified reference found. This is not a safety clearance."*) and always surfaces helpline/APK precautions. Best of all, to stop a brand-new scam wave across India (like Traffic e-Challan `.apk` or FASTag phishing), an **I4C officer only needs to add one English paragraph to `data/verified_patterns.json` and re-run `index_patterns.py`**—delivering instant protection across all **22 scheduled Indian languages with zero translation and zero model retraining**.

---

## Data Provenance, Attribution & Judge Safety Checklist

- **Official & Attributed Advisory Sources (`data/source_registry.json`, 38 records in `data/verified_patterns.json`):**
  - **I4C / Cyber Dost (MHA)** (`https://cybercrime.gov.in/`) — 11 records
  - **RBI BE(A)WARE & RBI Sachet** (`https://sachet.rbi.org.in/`) — 10 records
  - **PIB Fact Check** (`https://pib.gov.in/`) — 7 records
  - **DoT Sanchar Saathi Chakshu** (`https://sancharsaathi.gov.in/`) — 4 records
  - **NPCI UPI Safety Guidelines** (`https://www.npci.org.in/what-we-do/upi/safety-guidelines`) — 3 records
  - **BOOM FactCheck** (`https://www.boomlive.in/fact-check`) — 2 attributed records
  - **Alt News** (`https://www.altnews.in/`) — 1 attributed record
- **Illustrative Demo Seeds Disclosure:** The **9 seeded Scam DNA reports** (`DEMO-001`–`DEMO-009` across `DNA-001`–`DNA-003`) preloaded in `backend/database/scamtrace.db` are synthetic illustrative examples strictly tagged `"is_demo_seed": true` in API responses and badged **`Illustrative demo`** in the Authority Portal. Full policy in [docs/data_provenance.md](docs/data_provenance.md).
- **Open-Source UI & Security Tooling Credits:** Built with **React**, **Vite**, **Tailwind CSS**, **shadcn/ui** (Radix UI Tabs/Switch/Accordion), **Recharts**, **Lucide icons**, and **@react-bits** (`CountUp`); audited with **Bandit** (`0` High/Medium issues), **pip-audit** (`0` CVEs), **npm audit** (`0` CVEs), **Semgrep CE** (`0` findings), and **Gitleaks** (`0` secrets in git).
- **Submission Verification Checklist:**
  - `.env` is excluded via `.gitignore` (only [.env.example](.env.example) is tracked; verified clean via `gitleaks`).
  - [docs/evaluation.md](docs/evaluation.md), [data/evaluation/eval_suite.json](data/evaluation/eval_suite.json), and `extra/` UI screenshots are committed in Git.
  - Zero hidden AI models or unauthorized API endpoints verified across codebase.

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

---

## Team

*Heads up: there isn't much to see on our LinkedIn profiles yet — there's plenty more to see on our GitHubs!*

| Contributor | Email | GitHub | LinkedIn |
| :--- | :--- | :--- | :--- |
| **Swayam Jain** | `swayamrjain08@gmail.com` | [github.com/swayam687](https://github.com/swayam687) | [linkedin.com/in/swayam-jain-826b993a9](https://www.linkedin.com/in/swayam-jain-826b993a9) |
| **Shree Hari** | `shreeharib24@gmail.com` | [github.com/shreeharib22](https://github.com/shreeharib22) | [linkedin.com/in/shree-hari-16367144a](https://www.linkedin.com/in/shree-hari-16367144a) |