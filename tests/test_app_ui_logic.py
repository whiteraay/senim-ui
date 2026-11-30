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


from fastapi.testclient import TestClient

from app.components.evidence_view import build_highlight_segments
from app.main import app

client = TestClient(app)


def test_api_index_and_disclaimer():
    r = client.get("/")
    assert r.status_code == 200 and "ADAL AI" in r.text
    assert "not legal advice" in client.get("/api/health").json()["disclaimer"]


def test_api_analyze_bilingual_and_highlight():
    text = "ЖК Алтын Сарай, 1 корпус. Внесите бронь 250 000 тенге."
    r = client.post("/api/analyze", json={"text": text, "complex_id": "SYN-ALT-1"})
    assert r.status_code == 200
    body = r.json()
    assert body["advice_ru"] and body["advice_kk"]
    assert "early_booking" in body["card"]["flags"]
    assert "".join(s["text"] for s in body["segments"]) == text
    assert any(s["flag"] for s in body["segments"])
    assert "not legal advice" in body["disclaimer"]


def test_api_analyze_rejects_empty():
    assert client.post("/api/analyze", json={"text": ""}).status_code == 422


def test_api_samples_cover_all_risk_tiers():
    risks = {s["risk"] for s in client.get("/api/samples").json()["samples"]}
    assert risks == {"red", "yellow", "green", "insufficient_data", "not_applicable"}


def test_api_specialist_metrics_filter_export_and_detail():
    data = client.get("/api/specialist").json()
    assert data["metrics"]["total"] == 84 and len(data["rows"]) == 84
    red = client.get("/api/specialist", params={"risk": "red"}).json()
    assert red["matching"] == data["metrics"]["red"]
    xlsx = client.get("/api/specialist/export.xlsx", params={"risk": "red"})
    assert xlsx.status_code == 200 and xlsx.content[:2] == b"PK"
    lid = data["rows"][0]["listing_id"]
    assert client.get(f"/api/specialist/{lid}").json()["card"]["label"]
    assert client.get("/api/specialist/NOPE").status_code == 404


def test_highlight_segments_roundtrip_without_quotes():
    assert build_highlight_segments("plain", []) == [{"text": "plain", "flag": None}]
