"""ADAL AI — FastAPI application: JSON API + editorial frontend (static layer).

Run: uvicorn app.main:app --reload   (or `make run`)
"""
from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.pages.buyer import DISCLAIMER, build_buyer_response, load_sample_presets
from app.pages.specialist import (
    SORT_COLUMNS,
    build_excel_bytes,
    compute_metrics,
    facets,
    filter_predictions,
    listing_dossier,
    load_predictions_df,
    row_records,
)

BASE_DIR = Path(__file__).resolve().parent
XLSX_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

app = FastAPI(title="ADAL AI — Know Before You Buy", version="2.0.0")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
app.mount("/styles", StaticFiles(directory=BASE_DIR / "styles"), name="styles")


class AnalyzeRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=20000)
    language: str = Field("Auto", pattern="^(Auto|RU|KK)$")
    date: str = "2026-11-28"
    price_kzt: Optional[int] = Field(None, ge=0)
    area_m2: Optional[float] = Field(None, ge=0)
    district_id: str = ""
    complex_id: str = ""


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(BASE_DIR / "static" / "index.html")


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "disclaimer": DISCLAIMER}


@app.get("/api/samples")
def samples() -> dict:
    return {"samples": load_sample_presets()}


@app.post("/api/analyze")
def analyze(req: AnalyzeRequest) -> dict:
    if not req.text.strip():
        raise HTTPException(status_code=422, detail="Listing text is empty.")
    return build_buyer_response(
        req.text,
        lang_choice=req.language,
        date_val=req.date or "2026-11-28",
        price_val=req.price_kzt,
        area_val=req.area_m2,
        district_val=req.district_id,
        complex_id_val=req.complex_id,
    )


def _filtered(risk, match, flag, q, sort, asc):
    df = load_predictions_df()
    if df.empty:
        raise HTTPException(status_code=404, detail="No predictions found. Run `make predict` first.")
    return df, filter_predictions(df, risk, match, flag, q, sort, asc)


@app.get("/api/specialist")
def specialist(
    risk: List[str] = Query(default=[]),
    match: List[str] = Query(default=[]),
    flag: List[str] = Query(default=[]),
    q: str = "",
    sort: str = "flag_count",
    asc: bool = False,
) -> dict:
    df, filtered = _filtered(risk, match, flag, q, sort, asc)
    return {
        "metrics": compute_metrics(df),
        "matching": int(len(filtered)),
        "facets": facets(df),
        "sort_columns": SORT_COLUMNS,
        "rows": row_records(filtered),
    }


@app.get("/api/specialist/export.xlsx")
def specialist_export(
    risk: List[str] = Query(default=[]),
    match: List[str] = Query(default=[]),
    flag: List[str] = Query(default=[]),
    q: str = "",
    sort: str = "flag_count",
    asc: bool = False,
) -> Response:
    _, filtered = _filtered(risk, match, flag, q, sort, asc)
    return Response(
        content=build_excel_bytes(filtered),
        media_type=XLSX_MIME,
        headers={"Content-Disposition": 'attachment; filename="adal_specialist_review.xlsx"'},
    )


@app.get("/api/specialist/{listing_id}")
def specialist_listing(listing_id: str) -> dict:
    df = load_predictions_df()
    dossier = listing_dossier(df, listing_id) if not df.empty else None
    if dossier is None:
        raise HTTPException(status_code=404, detail="Listing not found.")
    return dossier
