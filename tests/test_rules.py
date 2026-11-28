from src.pipeline import AdalPipeline


def test_negation_and_deposit_vs_full_price():
    pipe = AdalPipeline()

    neg_pred = pipe.score_listing(
        {
            "listing_id": "RULE-NEG-1",
            "date": "2026-11-28",
            "text": "ЖК Алтын Сарай, 1 корпус. Бронь не требуется, бесплатная запись на просмотр.",
            "matched_complex_id": "SYN-ALT-1",
            "match_status": "matched",
            "match_confidence": 0.95,
        }
    )
    assert "early_booking" not in neg_pred["flags"]

    deposit_pred = pipe.score_listing(
        {
            "listing_id": "RULE-DEP-1",
            "date": "2026-11-28",
            "text": "ЖК Алтын Сарай, 1 корпус. Внесите бронь 500 000 тенге.",
            "price_kzt": 500000,
            "area_m2": 50.0,
            "district_id": "D01",
            "matched_complex_id": "SYN-ALT-1",
            "match_status": "matched",
            "match_confidence": 0.95,
        }
    )
    assert deposit_pred["price_kind"] == "deposit"
    assert "price_anomaly" not in deposit_pred["flags"]
