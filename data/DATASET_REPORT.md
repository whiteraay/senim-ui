# ADAL AI Dataset Report

- **Train rows (`data/listings_train.jsonl`):** 105
- **Val rows (`data/listings_val.jsonl`):** 84
- **Total rows:** 189 (group-disjoint split across `group_id`)
- **Val SHA-256:** `a6409ce930980c93254c4c5fbfc0ed21e2772b74829b06b25747b6488f84a638`

## Language Coverage
- `ru`: 72
- `kk`: 73
- `mixed`: 44 (`kk` + `mixed` = 117 / 189 = 61.9%)

## Source Coverage
- `synthetic`: 149
- `human_variation`: 27
- `real_anonymized`: 13

## Risk Tier Coverage
- `insufficient_data`: 38
- `green`: 45
- `yellow`: 62
- `red`: 31
- `not_applicable`: 13

## Flag Coverage
- `early_booking`: 47
- `no_permit`: 34
- `completed`: 20
- `direct_installment`: 18
- `share_scheme`: 16
- `unknown_object`: 13
- `price_anomaly`: 13
- `preliminary_contract`: 13
- `developer_mismatch`: 9

## Notes & Limitations
- Current registry entries (`data/registry.csv`) and district price medians (`data/market_prices.csv`) include synthetic/calibration rows for deterministic pipeline verification; replace with verified Mangystau records and `data/REGISTRY_TODO.md` items prior to live deployment.
