import json
from pathlib import Path

from src.pipeline import run_pipeline


def test_schema_exists_and_valid_json():
    schema_path = Path("data/schemas/prediction.schema.json")
    assert schema_path.exists()
    data = json.loads(schema_path.read_text(encoding="utf-8"))
    assert "risk" in data["properties"]


def test_src_pipeline_output_keys():
    pred = run_pipeline(
        {
            "listing_id": "L-TEST-1",
            "date": "2026-11-20",
            "text": "ЖК Демо, 1 корпус. Внесите бронь 200 000 тенге.",
            "matched_complex_id": "DEMO-C1",
            "match_status": "matched",
            "match_confidence": 0.95,
        }
    )
    required = {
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
    assert required.issubset(pred.keys())
