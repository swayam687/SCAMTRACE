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