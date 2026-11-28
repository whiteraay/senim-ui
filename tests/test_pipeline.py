import csv
import json
import subprocess
import sys

from adal.cli import predict_listing
from adal.normalize import parse_date
from adal.price import load_prices, median_for
from adal.registry import load_registry, row_on
from adal.risk import decide


def test_risk_rules_preserve_invariants():
    risk, _ = decide("not_found", "unknown", "unknown", ["unknown_object", "early_booking"])
    assert risk == "insufficient_data"

    risk, _ = decide("matched", "building", "unknown", [])
    assert risk == "insufficient_data"

    risk, _ = decide("matched", "unknown", "unknown", ["early_booking"])
    assert risk == "insufficient_data"

    risk, _ = decide("matched", "building", "confirmed_absent", ["no_permit", "early_booking"])
    assert risk == "red"

    risk, _ = decide("matched", "completed", "permit", ["completed", "early_booking"])
    assert risk == "not_applicable"

    risk, _ = decide("matched", "completed", "permit", ["completed", "developer_mismatch"])
    assert risk == "yellow"


def test_booking_deposit_and_missing_median_skip_price_anomaly(tmp_path):
    reg_file = tmp_path / "registry.csv"
    with open(reg_file, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["complex_id", "construction_status", "basis_status", "valid_from", "valid_to", "source_ref"])
        w.writerow(["TEST-1", "building", "permit", "2026-01-01", "", "REF-1"])

    prices_file = tmp_path / "market_prices.csv"
    with open(prices_file, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["district_id", "month", "median_kzt_m2", "notes"])
        w.writerow(["D99", "2026-10", "", "PLACEHOLDER"])

    reg = load_registry(str(reg_file))
    prices = load_prices(str(prices_file))
    assert median_for(prices, "D99", parse_date("2026-11-15")) is None

    pred = predict_listing(
        {
            "listing_id": "T-01",
            "date": "2026-11-15",
            "text": "ЖК Test, корпус 1. Первый взнос 300 000 ₸, остальное по ДДУ.",
            "price_kzt": 300000,
            "area_m2": 50,
            "district_id": "D99",
            "matched_complex_id": "TEST-1",
            "match_status": "matched",
        },
        reg,
        prices,
        model_path=str(tmp_path / "nonexistent.pkl"),
    )
    assert pred["price_kind"] == "deposit"
    assert "price_anomaly" not in pred["flags"]
    assert pred["risk"] == "green"


def test_point_in_time_registry_lookup(tmp_path):
    reg_file = tmp_path / "registry.csv"
    with open(reg_file, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["complex_id", "construction_status", "basis_status", "valid_from", "valid_to", "source_ref"])
        w.writerow(["TEST-HIST", "building", "unknown", "2026-01-01", "2026-06-01", "REF-OLD"])
        w.writerow(["TEST-HIST", "building", "confirmed_absent", "2026-06-01", "", "REF-NEW"])

    reg = load_registry(str(reg_file))
    early = row_on(reg, "TEST-HIST", parse_date("2026-04-15"))
    late = row_on(reg, "TEST-HIST", parse_date("2026-09-15"))
    assert early is not None and early.basis_status == "unknown"
    assert late is not None and late.basis_status == "confirmed_absent"


def test_negation_does_not_trigger_early_booking():
    pred = predict_listing(
        {
            "listing_id": "T-NEG",
            "date": "2026-10-08",
            "text": "ЖК Алтын Сарай, корпус 2. Бронь не требуется. Бесплатная запись на просмотр.",
            "match_status": "insufficient_data",
        },
        [],
        [],
        model_path="models/does_not_exist.pkl",
    )
    assert "early_booking" not in pred["flags"]


def test_cli_end_to_end(tmp_path):
    in_path = tmp_path / "in.jsonl"
    out_path = tmp_path / "out.jsonl"
    with open(in_path, "w", encoding="utf-8") as fh:
        fh.write(
            json.dumps(
                {
                    "listing_id": "CLI-1",
                    "date": "2026-11-20",
                    "text": "Вторая башня, внесите бронь",
                    "match_status": "insufficient_data",
                },
                ensure_ascii=False,
            )
            + "\n"
        )

    reg_path = tmp_path / "reg.csv"
    with open(reg_path, "w", encoding="utf-8", newline="") as fh:
        csv.writer(fh).writerow(["complex_id", "construction_status", "basis_status", "valid_from", "valid_to", "source_ref"])

    prices_path = tmp_path / "prices.csv"
    with open(prices_path, "w", encoding="utf-8", newline="") as fh:
        csv.writer(fh).writerow(["district_id", "month", "median_kzt_m2", "notes"])

    res = subprocess.run(
        [
            sys.executable,
            "-m",
            "adal",
            "check",
            "--listings",
            str(in_path),
            "--registry",
            str(reg_path),
            "--prices",
            str(prices_path),
            "--out",
            str(out_path),
        ],
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0, res.stderr
    rows = [json.loads(line) for line in out_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(rows) == 1
    assert rows[0]["risk"] == "insufficient_data"
    assert "early_booking" in rows[0]["flags"]
    assert rows[0]["evidence"][0]["quote"] in "Вторая башня, внесите бронь"
