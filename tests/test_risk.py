from src.verification.risk_engine import evaluate_risk


def test_all_five_risk_outcomes():
    assert evaluate_risk("matched", "building", "confirmed_absent", ["early_booking"])[0] == "red"
    assert evaluate_risk("matched", "building", "permit", ["early_booking"])[0] == "yellow"
    assert evaluate_risk("matched", "building", "permit", [])[0] == "green"
    assert evaluate_risk("insufficient_data", "unknown", "unknown", [])[0] == "insufficient_data"
    assert evaluate_risk("matched", "completed", "permit", ["completed"])[0] == "not_applicable"
