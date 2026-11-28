from app.pages.buyer import run_buyer_view
from app.pages.specialist import build_excel_bytes, load_predictions_df


def test_buyer_view_runs_and_detects_language():
    res = run_buyer_view(
        text="ЖК Алтын Сарай, 1 корпус. Внесите бронь 250 000 тенге.",
        lang_choice="Auto",
        date_val="2026-11-28",
        complex_id_val="SYN-ALT-1",
    )
    assert res["risk"] in {"red", "yellow", "green", "insufficient_data", "not_applicable"}
    assert "early_booking" in res["flags"]
    assert res["detected_language"] in {"ru", "kk", "mixed"}


def test_specialist_dataframe_and_excel_export():
    df = load_predictions_df("outputs/predictions_val.jsonl")
    assert len(df) == 84
    xlsx_bytes = build_excel_bytes(df.head(5))
    assert len(xlsx_bytes) > 0
    assert xlsx_bytes[:2] == b"PK"
