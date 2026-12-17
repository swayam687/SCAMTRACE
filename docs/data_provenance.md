# SCAMTRACE Data Provenance & Integrity Policy

SCAMTRACE maintains a strict separation between **verified official reference advisories** and **illustrative demo cluster reports**.

## 1. Verified Reference Advisories (`data/verified_patterns.json` & `data/source_registry.json`)

- **Total Indexed Records:** `38` (`PAT-001` through `PAT-038`), indexed as `(38, 1024)` L2-normalized `float32` vectors in `data/pattern_vectors.npy` and stored in `backend/database/scamtrace.db` (`verified_patterns` and `source_registry` tables).
- **12 Covered Scam Categories:**
  - `Fake Job & Task Rackets` (5)
  - `Digital Arrest Impersonation` (4)
  - `Bank KYC & OTP Freeze` (4)
  - `UPI Collect & QR Fraud` (4)
  - `Fake Govt Subsidy & Scheme Links` (4)
  - `WhatsApp Web Account Renting` (3)
  - `Matrimonial & Romance Investment Fraud` (3)
  - `Electricity Disconnection SMS` (3)
  - `Courier & Customs Seizure` (3)
  - `TRAI SIM Deactivation` (3)
  - `Loan App & APK Malware Extortion` (1)
  - `Deepfake & Investment Fraud` (1)

### Registered Sources (`source_registry.json` — 7 Sources)

| `source_id` | Organization | Authority Tier | Records | Official URL |
| :--- | :--- | :--- | ---: | :--- |
| `i4c_cybercrime` | Indian Cyber Crime Coordination Centre (I4C) / Cyber Dost (MHA) | `primary_official` | 11 | `https://cybercrime.gov.in/` |
| `rbi_beaware` | Reserve Bank of India — BE(A)WARE & RBI Sachet | `primary_official` | 10 | `https://sachet.rbi.org.in/` |
| `pib_fact_check` | Press Information Bureau (PIB) Fact Check | `primary_official` | 7 | `https://pib.gov.in/` |
| `sanchar_saathi_chakshu` | Department of Telecommunications (DoT) — Sanchar Saathi Chakshu | `primary_official` | 4 | `https://sancharsaathi.gov.in/` |
| `npci_upi_safety` | National Payments Corporation of India (NPCI) — UPI Safety | `primary_official` | 3 | `https://www.npci.org.in/what-we-do/upi/safety-guidelines` |
| `boom_factcheck` | BOOM FactCheck (IFCN Signatory) | `secondary_attributed` | 2 | `https://www.boomlive.in/fact-check` |
| `alt_news` | Alt News (IFCN Signatory) | `secondary_attributed` | 1 | `https://www.altnews.in/` |

Every record carries explicit `source_id`, `source_name`, `publication_date`, `source_url`, `key_indicators`, and `safety_steps` (always referencing `1930` / `cybercrime.gov.in` for financial loss and Chakshu at `sancharsaathi.gov.in` for suspicious messages).

## 2. Illustrative Demo Seeds (`scam_reports` with `"is_demo_seed": true`)

To demonstrate cross-lingual Scam DNA clustering out of the box without exposing real citizen submissions:
- **9 illustrative demo reports** (`DEMO-001` through `DEMO-009`) are pre-seeded in `backend/database/scamtrace.db` across **3 clusters × 3 languages** (`hi`, `kn`, `ta`, `en`):
  - `DNA-001` (Digital Arrest Impersonation → `PAT-001`): Hindi, Kannada, English
  - `DNA-002` (Electricity Disconnection SMS → `PAT-016`): Tamil, Hindi, English
  - `DNA-003` (UPI Collect & QR Fraud → `PAT-026`): Kannada, Tamil, Hindi
- **Synthetic / Scrubbed:** Demo seeds contain zero real victim PII (any phone numbers are replaced with `[PHONE]`) and are **strictly tagged `"is_demo_seed": true`** in API responses and badged **`Illustrative demo`** in the Authority Portal UI.
- **User Reports (`save_to_dna=true`):** Incoming user messages are always scrubbed by `backend/services/privacy.py` before embedding or SQLite insertion and tagged `"is_demo_seed": false` (`Live report`).

## 3. Frozen 70-Sample Evaluation Suite (`data/evaluation/eval_suite.json`)

- **20** `verified_scam` queries (`EVAL-001`..`EVAL-020`) — paraphrased, non-verbatim queries tied to official advisories
- **20** `benign` hard negatives (`EVAL-021`..`EVAL-040`) — real bank EMI alerts, IRCTC PNRs/refunds, genuine BESCOM/TANGEDCO bills, UPSC/NTA/CBSE notices, Jio/EPFO/ITR alerts
- **10** `unseen_variation` queries (`EVAL-041`..`EVAL-050`) — 5 novel surface scams + 5 out-of-index emerging scams for abstention testing
- **20** `cross_lingual_paraphrase` queries (`EVAL-051`..`EVAL-070`) — 4 campaign groups (`GRP-01`..`GRP-04`) × 5 languages (`en`, `hi`, `hinglish`, `kn`, `ta`)
