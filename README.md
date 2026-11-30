<div align="center">

# ⚖️ ADAL AI — Know Before You Buy

### Evidence-first risk review for residential new-build advertisements

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.110%2B-009688?style=flat-square&logo=fastapi&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-payment%20classifier-F7931E?style=flat-square&logo=scikit-learn&logoColor=white)
![Languages](https://img.shields.io/badge/RU_%C2%B7_KK_%C2%B7_mixed-bilingual-blue?style=flat-square)
![Tests](https://img.shields.io/badge/tests-19%20passing-22c55e?style=flat-square)
![Status](https://img.shields.io/badge/status-decision--support%20only-lightgrey?style=flat-square)

**Paste a Russian, Kazakh or mixed-language listing. See what it says, what the registry says, and where they disagree.**

*Deterministic risk rules · exact evidence quotes · bilingual RU / KK guidance · specialist review with `.xlsx` export*

</div>

> ⚠️ **Disclaimer.** ADAL AI is a decision-support tool and **not legal advice**. A `green` outcome does **not** guarantee a safe purchase. Always verify permits, guarantees and registry status directly from official sources such as [gov.kz](https://gov.kz).

---

## 📋 Table of Contents

- [Project overview](#-project-overview)
- [Results at a glance](#-results-at-a-glance)
- [Risk tiers & decision rules](#-risk-tiers--decision-rules)
- [Detected flags](#-detected-flags)
- [Architecture & methodology](#-architecture--methodology)
- [The interface](#-the-interface)
- [API reference](#-api-reference)
- [Datasets](#-datasets)
- [Full results](#-full-results)
- [Repository structure](#-repository-structure)
- [Setup & installation](#-setup--installation)
- [How to run](#-how-to-run)
- [Testing & reproducibility](#-testing--reproducibility)
- [Docker](#-docker)
- [Limitations](#-limitations)
- [Future improvements](#-future-improvements)

---

## 🔍 Project overview

Buying a flat in a building that is still under construction means paying money to a developer before the home exists. Advertisements often hide the details that matter: *who* receives the money, *under which scheme*, and *whether the building is permitted at all*.

**ADAL AI** reads a listing, finds the building in a registry, and returns a five-tier risk verdict backed by **exact quotes from the advertisement** and **registry records**, never by a black-box score.

**What it does**

- Matches the advertised complex to a registry record (`matched` / `not_found` / `insufficient_data`)
- Detects risky payment schemes in the text: early booking, preliminary contracts, direct installments, share schemes
- Checks the building's construction and permit status against the registry
- Compares the price per m² with the district median for the listing month
- Returns **RU and KK guidance** with concrete questions to ask the seller

**Why it is hard**

- Listings mix **Russian and Kazakh** (61.9 % of the dataset is `kk` or `mixed`), sometimes within one sentence
- Payment schemes are phrased in many ways, and **negation** matters (a listing that says it does *not* take a booking fee is not a risk)
- Evidence has to be **auditable**: every flag is tied to a quote, a calculation or a registry row

**Design principle.** The final risk tier comes from **deterministic, readable rules** (`adal/risk.py`). A small scikit-learn classifier only helps the text layer find payment-scheme phrases. It never decides the verdict on its own.

---

## 🏆 Results at a glance

Held-out validation set, **n = 84** listings (group-disjoint from training).

| System | Risk accuracy | Weighted risk F1 | Match-status accuracy |
|---|:---:|:---:|:---:|
| Rule-only baseline | 79.76 % | 84.71 % | 100 % |
| **ADAL AI (rules + classifier)** | **94.05 %** | **96.49 %** | **100 %** |

> The classifier lifts risk accuracy by **+14.3 percentage points** over the rule-only baseline, mainly by recovering payment-scheme phrasings that plain patterns miss and by rejecting false positives.

| Flag | Baseline F1 | ADAL AI F1 |
|---|:---:|:---:|
| `no_permit` | 1.000 | 1.000 |
| `unknown_object` | 1.000 | 1.000 |
| `preliminary_contract` | 0.824 | **1.000** |
| `early_booking` | 0.718 | **0.941** |
| `direct_installment` | 0.941 | **1.000** |
| `share_scheme` | 0.933 | 0.923 |
| `price_anomaly` | 1.000 | 1.000 |
| `completed` | 1.000 | 1.000 |
| `developer_mismatch` | 0.000 | 0.000 ⚠️ |

*Source: `outputs/metrics.json`, `outputs/METRICS.md`. Reproduce with `make predict evaluate`.*

> ⚠️ `developer_mismatch` is a **known gap**: the rule exists in the decision engine, but no detector emits the flag yet, so all 3 validation cases are missed. See [Limitations](#-limitations).

---

## 🚦 Risk tiers & decision rules

| Tier | Meaning | Typical trigger |
|:---:|---|---|
| 🔴 `red` | Highest concern | Matched, under construction, **no permit confirmed** and **a payment scheme** offered |
| 🟡 `yellow` | Needs verification | Payment scheme before completion · developer mismatch · price anomaly · missing permit · construction "problem" status |
| 🟢 `green` | No issue found in available records | Matched, with a **verified permit or guarantee**, and no triggered flags |
| ⚪ `insufficient_data` | Cannot judge | No registry match, unknown construction status, or no permit/guarantee record |
| ⚫ `not_applicable` | Out of scope | Building is already **completed** (and no independent yellow flag) |

**Rules are evaluated top to bottom, and the first match wins** (`adal/risk.py`):

1. Completed building → `yellow` if `developer_mismatch` or `price_anomaly`, otherwise `not_applicable`
2. Matched, under construction, **no permit + payment scheme** → `red`
3. `developer_mismatch` or `price_anomaly` → `yellow`
4. Construction status `problem` → `yellow`
5. No permit → `yellow`
6. Matched, under construction, payment scheme → `yellow`
7. Not matched → `insufficient_data`
8. Unknown construction status → `insufficient_data`
9. Basis is neither `permit` nor `guarantee` → `insufficient_data`
10. Otherwise → `green` (verified permit or guarantee)

**Price anomaly.** For a *full* price with area, district and date, a flag is raised when the price per m² is **below 75 %** of that district's median for the month. Deposits and bookings are not treated as full prices.

---

## 🏷 Detected flags

| Flag | What it means | Source of evidence |
|---|---|---|
| `no_permit` | Registry confirms no construction permit | Registry row |
| `unknown_object` | Complex not found in the registry | Match result |
| `early_booking` | Paid booking, deposit or reservation (*бронь, задаток, брондау*) | Quoted text |
| `preliminary_contract` | Pre-contract before registration | Quoted text |
| `direct_installment` | Installments paid directly to the developer | Quoted text |
| `share_scheme` | Share or participation scheme | Quoted text |
| `developer_mismatch` | Seller differs from the registered developer | Registry row *(detector not implemented yet)* |
| `price_anomaly` | Price per m² far below district median | Calculation |
| `completed` | Registry says construction is complete | Registry row |

Text flags carry the **exact matched span** (`quote`, `start`, `end`), so the interface can highlight it inside the original ad.

---

## 🏗 Architecture & methodology

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         ADAL AI — SCORING PIPELINE                      │
│                                                                         │
│   Listing (RU / KK / mixed) + optional price, area, district, date      │
│                                │                                        │
│                                ▼                                        │
│   ┌───────────────────────────────────────────────┐                     │
│   │ 1. Language detection   src/preprocessing      │  ru | kk | mixed   │
│   └──────────────────────────┬────────────────────┘                     │
│                              ▼                                          │
│   ┌───────────────────────────────────────────────┐                     │
│   │ 2. Entity matching      src/matching           │  complex_id,        │
│   │                         candidate search +     │  match_status,      │
│   │                         resolver               │  confidence         │
│   └──────────────────────────┬────────────────────┘                     │
│                              ▼                                          │
│   ┌───────────────────────────────────────────────┐                     │
│   │ 3. Registry lookup      adal/registry.py       │  construction       │
│   │    as-of the listing date                      │  status, basis      │
│   └──────────────────────────┬────────────────────┘                     │
│                              ▼                                          │
│   ┌───────────────────────────────────────────────┐                     │
│   │ 4. Payment-scheme flags  regex patterns        │  negation-aware,    │
│   │    + payment_classifier.pkl (scikit-learn)     │  exact quotes       │
│   └──────────────────────────┬────────────────────┘                     │
│                              ▼                                          │
│   ┌───────────────────────────────────────────────┐                     │
│   │ 5. Price check          adal/price.py          │  price/m² vs        │
│   │                                                │  district median    │
│   └──────────────────────────┬────────────────────┘                     │
│                              ▼                                          │
│   ┌───────────────────────────────────────────────┐                     │
│   │ 6. Decision rules       adal/risk.py           │  red | yellow |     │
│   │    deterministic, first match wins             │  green | ...        │
│   └──────────────────────────┬────────────────────┘                     │
│                              ▼                                          │
│   ┌───────────────────────────────────────────────┐                     │
│   │ 7. Evidence + advice    src/advice             │  advice_ru,         │
│   │                                                │  advice_kk          │
│   └──────────────────────────┬────────────────────┘                     │
│                              ▼                                          │
│            FastAPI JSON API  ──►  editorial web frontend                │
└─────────────────────────────────────────────────────────────────────────┘
```

**Key design choices**

| Choice | Why |
|---|---|
| Deterministic final verdict | Every tier can be explained in one sentence and unit-tested |
| Classifier only on payment phrases | The learned model helps with phrasing variety but cannot override registry-based rules |
| Negation and quote guards | "No booking fee" and quoted text should not raise a flag |
| Registry rows are **as-of the listing date** | Status changes over time, so the date decides which record applies |
| Group-disjoint train/validation split | Near-duplicate listings of one complex never leak into validation (`data/VAL_LOCK.sha256`) |

---

## 🎞 The interface

A cinematic, editorial UI served by FastAPI: charcoal canvas (`#0B0B0C`), warm paper text (`#F3F1EC`), hairline borders and film grain. Saturated color is used **only** for risk signals.

### `01 / Buyer Check`

- Split workspace: paste the ad on the left, read the **verdict dossier** on the right
- **One-click sample cards** for `RED`, `YELLOW`, `GREEN`, `INSUFFICIENT_DATA`, `NOT_APPLICABLE`
- Large typographic risk stamp, match status, **price-per-m² vs district median** block, triggered flag pills
- **Inline highlight** of the exact matched quotes inside the original ad
- `RU` / `KK` tabs with due-diligence guidance and seller questions

### `02 / Specialist Review`

- Metric strip: total listings, `RED`, `YELLOW`, `GREEN`, match rate
- Search, risk / match / flag filter chips, one-click reset, sortable columns
- Slide-in **evidence dossier** for any row
- One-click **`.xlsx` export** of the filtered view

### Always visible

A disclaimer bar stays pinned at the top of every screen, and the `Auto` / `RU` / `KK` language selector sits in the masthead.

*Styling lives in `app/styles/theme.css`. The frontend (`app/static/`) is plain HTML and JavaScript with no build step, and it never changes the rules in `adal/` or `src/`.*

---

## 🔌 API reference

Interactive docs are served at **`/docs`** (Swagger UI) while the app is running.

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/` | Web frontend |
| `GET` | `/api/health` | Health check + disclaimer text |
| `GET` | `/api/samples` | One sample listing per risk tier |
| `POST` | `/api/analyze` | Score one pasted listing |
| `GET` | `/api/specialist` | Metrics, filter facets and table rows |
| `GET` | `/api/specialist/{listing_id}` | Evidence dossier for one listing |
| `GET` | `/api/specialist/export.xlsx` | Filtered export as Excel |

`/api/specialist` and the export accept `risk`, `match`, `flag` (repeatable), `q`, `sort` and `asc`.

**Example**

```bash
curl -X POST http://localhost:8000/api/analyze \
  -H "Content-Type: application/json" \
  -d '{
        "text": "ЖК Алтын Сарай, 1 корпус. Внесите бронь 250 000 тенге.",
        "language": "Auto",
        "date": "2026-11-28",
        "complex_id": "SYN-ALT-1"
      }'
```

The response contains `card` (risk tier, match status, flags, price block), `segments` (text split for highlighting), `evidence`, `advice_ru`, `advice_kk` and the `disclaimer`.

**Command line.** The same pipeline runs in batch mode:

```bash
python -m adal check \
  --listings data/listings_val.jsonl \
  --registry data/registry.csv \
  --prices data/market_prices.csv \
  --out outputs/predictions_val.jsonl
```

---

## 📁 Datasets

### Listings: `data/listings_*.jsonl`

| Property | Value |
|---|---|
| **Total rows** | 189 |
| **Train / validation** | 105 / 84 (split by `group_id`, so no group appears in both) |
| **Languages** | `ru` 72 · `kk` 73 · `mixed` 44 |
| **Sources** | `synthetic` 149 · `human_variation` 27 · `real_anonymized` 13 |
| **Annotations** | `matched_complex_id`, `flags`, `risk`, `evidence_spans`, `advice_ru`, `advice_kk` |

**Risk-tier coverage (all 189 rows)**

| Tier | Rows |
|---|---:|
| `yellow` | 62 |
| `green` | 45 |
| `insufficient_data` | 38 |
| `red` | 31 |
| `not_applicable` | 13 |

**Flag coverage:** `early_booking` 47 · `no_permit` 34 · `completed` 20 · `direct_installment` 18 · `share_scheme` 16 · `unknown_object` 13 · `price_anomaly` 13 · `preliminary_contract` 13 · `developer_mismatch` 9

### Registry: `data/registry.csv`

Complex records with developer name, BIN and aliases, `construction_status`, `basis_status` (`permit`, `guarantee`, `confirmed_absent`, …), validity dates and `source_ref`. JSON schemas for the registry, prices and predictions live in `data/schemas/`.

### District prices: `data/market_prices.csv`

Monthly median ₸/m² per district, with observation window and source notes.

> ⚠️ **Provenance.** Registry and price rows currently include **synthetic and calibration records** so the pipeline can be verified deterministically. Replace them with verified Mangystau records (see `data/REGISTRY_TODO.md`) before any live use. Details: `data/DATASET_REPORT.md`.

---

## 📈 Full results

### Risk-tier quality (validation, n = 84)

| Slice | n | Baseline accuracy | **ADAL AI accuracy** | **ADAL AI weighted F1** |
|---|:---:|:---:|:---:|:---:|
| All | 84 | 79.76 % | **94.05 %** | **96.49 %** |
| Synthetic | 78 | 78.21 % | 93.59 % | 96.49 % |
| Real (anonymized) | 6 | 100 % | 100 % | too few rows to interpret |

### Per-flag precision / recall (ADAL AI)

| Flag | Precision | Recall | F1 |
|---|:---:|:---:|:---:|
| `no_permit` | 1.000 | 1.000 | 1.000 |
| `unknown_object` | 1.000 | 1.000 | 1.000 |
| `preliminary_contract` | 1.000 | 1.000 | 1.000 |
| `early_booking` | 1.000 | 0.889 | 0.941 |
| `direct_installment` | 1.000 | 1.000 | 1.000 |
| `share_scheme` | 1.000 | 0.857 | 0.923 |
| `price_anomaly` | 1.000 | 1.000 | 1.000 |
| `completed` | 1.000 | 1.000 | 1.000 |
| `developer_mismatch` | 0.000 | 0.000 | 0.000 |

### Key findings

- 🔑 **Rules + classifier beats rules alone** by 14.3 pp risk accuracy, with **no false positives** on any flag in the table above
- 📋 **Registry-driven flags are perfect** (`no_permit`, `unknown_object`, `completed`, `price_anomaly`); the hard part is *free-text phrasing*
- ⚠️ **Free-text misses are recall errors** on `early_booking` and `share_scheme`: a listing is occasionally under-flagged rather than over-flagged
- ❌ **`developer_mismatch` is not detected** (0 of 3 validation cases), which is the main source of remaining risk-tier errors to investigate
- 🧪 **Small real sample.** Only 6 real anonymized validation rows exist, so real-data numbers are indicative, not conclusive

*Source: `outputs/metrics.json`.*

---

## 📂 Repository structure

```
senim-ui/
│
├── adal/                          ← Core library + CLI (python -m adal check)
│   ├── cli.py                     ← predict_listing(): flags, quotes, evidence
│   ├── risk.py                    ← decide(): deterministic five-tier rules
│   ├── registry.py                ← registry loading, as-of-date lookup
│   ├── price.py                   ← district medians, price-per-m² check
│   └── normalize.py               ← text normalisation
│
├── src/                           ← Modular pipeline
│   ├── pipeline.py                ← AdalPipeline (score_listing / score_batch)
│   ├── preprocessing/language.py  ← ru / kk / mixed detection
│   ├── matching/                  ← candidate search + resolver
│   ├── extraction/                ← payment flags + evidence quotes
│   ├── verification/risk_engine.py
│   └── advice/generator.py        ← bilingual RU / KK guidance
│
├── app/                           ← FastAPI application
│   ├── main.py                    ← routes + static hosting
│   ├── pages/buyer.py             ← Buyer Check logic
│   ├── pages/specialist.py        ← filters, metrics, .xlsx export
│   ├── components/risk_card.py    ← verdict card data
│   ├── components/evidence_view.py← highlight segments + evidence items
│   ├── static/                    ← index.html, app.js
│   └── styles/theme.css           ← editorial theme (A24-inspired)
│
├── data/
│   ├── listings_train.jsonl       ← 105 rows
│   ├── listings_val.jsonl         ← 84 rows (locked by VAL_LOCK.sha256)
│   ├── registry.csv
│   ├── market_prices.csv
│   ├── schemas/                   ← JSON schemas
│   ├── DATASET_REPORT.md
│   └── REGISTRY_TODO.md
│
├── models/payment_classifier.pkl  ← scikit-learn payment-phrase classifier
├── outputs/                       ← predictions_val.jsonl, metrics.json, METRICS.md
├── scripts/                       ← build, validate, train, evaluate
├── tests/                         ← pytest suite (19 tests)
│
├── Dockerfile
├── Makefile
├── SUBMISSION.md
├── requirements.txt
└── README.md
```

---

## ⚙️ Setup & installation

### Prerequisites

- Python **3.10+** (developed on 3.11 and 3.12)
- No GPU required

### 1. Clone

```bash
git clone https://github.com/whiteraay/senim-ui.git
cd senim-ui
```

### 2. Virtual environment

```bash
python3 -m venv venv
source venv/bin/activate        # macOS / Linux
# venv\Scripts\activate         # Windows
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

```
# requirements.txt
fastapi>=0.110.0
uvicorn[standard]>=0.29.0
pandas>=2.0.0
openpyxl>=3.1.0
scikit-learn>=1.3.0
pytest>=8.0.0
httpx>=0.27.0
```

---

## ▶️ How to run

### Start the web app

```bash
PYTHONPATH=. PYTHON=python3 make run
```

or directly:

```bash
PYTHONPATH=. python3 -m uvicorn app.main:app --reload --port 8000
```

| URL | What you get |
|---|---|
| http://localhost:8000 | Editorial web app (Buyer Check + Specialist Review) |
| http://localhost:8000/docs | Interactive API documentation |

> If the Specialist view says *"No predictions found"*, generate them first with `make predict`.

### Makefile targets

| Command | What it does |
|---|---|
| `make predict` | Score `data/listings_val.jsonl` → `outputs/predictions_val.jsonl` |
| `make evaluate` | Compute metrics → `outputs/metrics.json`, `outputs/METRICS.md` |
| `make test` | Run the pytest suite |
| `make run` | Start the FastAPI app on port 8000 |
| `make train` | Retrain the payment-phrase classifier |
| `make data` / `make validate-data` | Rebuild / validate the dataset |
| `make prices` / `make registry-report` | Rebuild the price table / registry report |
| `make all` | Run the full pipeline end to end |

---

## 🧪 Testing & reproducibility

```bash
PYTHONPATH=. PYTHON=python3 make predict evaluate test
```

Expected: **19 passed**.

| Test area | What is checked |
|---|---|
| Risk rules | Rule invariants and all five risk outcomes |
| Matching | Resolver states (`matched`, `not_found`, insufficient data) |
| Registry | Point-in-time lookup by listing date |
| Text rules | Negation does not trigger `early_booking`; deposits are not full prices; missing median skips the price check |
| Schema & reproducibility | Prediction JSONL matches the schema and is reproducible; pipeline output keys |
| CLI | End-to-end `python -m adal check` run |
| API & UI logic | `/api/analyze`, samples for all 5 tiers, specialist filters, `.xlsx` export, 404 / 422 handling |

The validation file is protected by a SHA-256 lock (`data/VAL_LOCK.sha256`) so results stay comparable between runs.

---

## 🐳 Docker

```bash
docker build -t adal-ai .
docker run --rm adal-ai          # runs `make predict` in python:3.11-slim
```

The current image runs the batch prediction pipeline only. To serve the web app from a container, see [Future improvements](#-future-improvements).

---

## ⚠️ Limitations

| Limitation | Details |
|---|---|
| **Synthetic registry & prices** | Most registry and district-price rows are synthetic/calibration data; verdicts are only as real as the records behind them |
| **Not legal advice** | The tool supports due diligence; it does not replace a lawyer or official checks |
| **`green` ≠ safe** | It means *no issue found in the available records* |
| **`developer_mismatch` not detected** | The rule exists in `adal/risk.py`, but nothing emits the flag yet (0 of 3 validation cases found) |
| **Small real sample** | Only 13 real anonymized listings overall (6 in validation) |
| **Regional scope** | Calibrated for Mangystau-style listings; other regions need new registry data |
| **Free-text recall** | Unusual phrasings of booking or share schemes can still be missed |
| **No live registry connection** | The registry is a local CSV, not a live government API |

---

## 🔮 Future improvements

- **Implement `developer_mismatch` detection**: compare the seller named in the ad with the registered developer and its aliases, then re-measure
- **Live official data**: replace synthetic rows with verified registry, permit and guarantee records and add a refresh job
- **Real price medians**: source district medians from observed market data with documented windows
- **More real annotations**: grow the human-labelled set so real-data metrics become meaningful
- **Better phrase recall**: error analysis on missed `early_booking` / `share_scheme` listings, plus more Kazakh phrasings
- **Document upload**: accept photos or PDFs of listings via OCR
- **Auth & audit log** for specialist reviewers, with saved case notes
- **Production container**: a Dockerfile target that serves the FastAPI app, not just `make predict`

---

## 🔗 Links

| Resource | Link |
|---|---|
| 📁 GitHub repository | [github.com/whiteraay/senim-ui](https://github.com/whiteraay/senim-ui) |
| 📄 Submission summary | [`SUBMISSION.md`](SUBMISSION.md) |
| 📊 Dataset report | [`data/DATASET_REPORT.md`](data/DATASET_REPORT.md) |
| 🗂 Registry follow-ups | [`data/REGISTRY_TODO.md`](data/REGISTRY_TODO.md) |
| 📈 Metrics | [`outputs/METRICS.md`](outputs/METRICS.md) |

---

<div align="center">
<sub>ADAL AI · Know before you buy · Decision-support only, not legal advice</sub>
</div>
