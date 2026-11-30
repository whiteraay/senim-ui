<<<<<<< HEAD
# ADAL AI — Know Before You Buy

Evidence-first decision-support system for evaluating residential new-build real estate advertisements in Russian (`ru`), Kazakh (`kk`), and mixed Kazakh/Russian (`mixed`) text.

> **Disclaimer:** ADAL AI provides decision-support only and is not legal advice. A `green` risk outcome does not guarantee a safe purchase. Always verify official permits, guarantees, and registry status directly from official sources.

## Quickstart

```bash
PYTHONPATH=. PYTHON=python3 make predict
PYTHONPATH=. PYTHON=python3 make evaluate test
PYTHONPATH=. PYTHON=python3 make run
```

## Key Components

- **Pipeline & CLI (`adal/`, `src/`):** Entity matching, payment/flag detection, district price verification, five-tier risk decision rules (`red`, `yellow`, `green`, `insufficient_data`, `not_applicable`), exact evidence quotes, and bilingual (`RU` / `KK`) guidance.
- **Datasets (`data/`):** `listings_train.jsonl` (105 rows), `listings_val.jsonl` (84 rows), `registry.csv`, `market_prices.csv`, `DATASET_REPORT.md`, `REGISTRY_TODO.md`, and `schemas/`.
- **Models & Outputs (`models/`, `outputs/`):** `payment_classifier.pkl`, `predictions_val.jsonl`, `metrics.json`, and `METRICS.md`.
- **Interface (`app/`):** FastAPI application (`app/main.py`) serving a JSON API and an A24-inspired editorial frontend (`app/static/`, `app/styles/theme.css`). Buyer Check (`app/pages/buyer.py`) and Specialist Review (`app/pages/specialist.py`: filtering, sorting, search, evidence dossier panel, `.xlsx` export). Run with `make run`, then open http://localhost:8000 (API docs at `/docs`).
- **Tests (`tests/`):** Unit, schema, UI logic, and reproducibility tests via `pytest`.

## Data Provenance & Limitations

- 189 group-disjoint listings (`105` train, `84` validation) across `ru`, `kk`, and `mixed` texts (`synthetic`, `human_variation`, and `real_anonymized` sources).
- Registry and price files include synthetic/calibration rows for deterministic verification and documented follow-ups in `data/REGISTRY_TODO.md` prior to live official deployment.
=======
# hack-31e69c1f-ugo
Hackathon team repository for Ugo
>>>>>>> d466671f91ccc4f4d9a60010a2b9ea079300627c
