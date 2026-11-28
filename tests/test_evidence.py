import hashlib
import json
import subprocess
from pathlib import Path


def test_predictions_jsonl_schema_and_reproducibility():
    pred_path = Path("outputs/predictions_val.jsonl")
    assert pred_path.exists()
    before_hash = hashlib.sha256(pred_path.read_bytes()).hexdigest()

    subprocess.run(
        ["make", "predict"],
        check=True,
        env={"PATH": "/usr/bin:/bin:/usr/local/bin", "PYTHON": "python3", "PYTHONPATH": "."},
    )
    after_hash = hashlib.sha256(pred_path.read_bytes()).hexdigest()
    assert before_hash == after_hash

    required_keys = {
        "listing_id",
        "complex_id",
        "match_status",
        "match_confidence",
        "construction_scope",
        "price_kind",
        "flags",
        "risk",
        "evidence",
        "advice_ru",
        "advice_kk",
    }
    lines = [ln for ln in pred_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(lines) == 84
    for line in lines:
        obj = json.loads(line)
        assert required_keys.issubset(obj.keys())
        assert isinstance(obj["evidence"], list)
