# ADAL AI — Submission Summary

- **Project:** ADAL AI — Know Before You Buy
- **Commands:** `make predict`, `make evaluate`, `make test`, `make run`, and `Dockerfile` build (`python:3.11-slim`).
- **Validation Metrics (`n=84`):** Overall risk accuracy `0.9405`, weighted risk F1 `0.9649`, match status accuracy `1.0` (`outputs/metrics.json`).
- **Limitations:** Decision-support only, not legal advice. A `green` result does not guarantee a safe purchase; synthetic/calibration registry and price records in `data/` must be replaced with verified official records for live deployment.
