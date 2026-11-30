"""Specialist Review logic: load predictions, filter/sort, metrics, and .xlsx export."""
import io
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

from app.components.evidence_view import build_evidence_items
from app.components.risk_card import build_risk_card

PREDICTIONS_PATH = "outputs/predictions_val.jsonl"
SORT_COLUMNS = ["risk", "flag_count", "match_confidence", "listing_id", "evidence_count"]
EXPORT_COLS = [
    "listing_id", "complex_id", "match_status", "match_confidence", "construction_scope",
    "price_kind", "risk", "flags", "flag_count", "evidence_count", "advice_ru", "advice_kk",
]
DISPLAY_COLS = [
    "listing_id", "complex_id", "match_status", "match_confidence", "construction_scope",
    "price_kind", "risk", "flags", "evidence_count",
]


def load_predictions_df(path: str = PREDICTIONS_PATH) -> pd.DataFrame:
    p = Path(path)
    if not p.exists():
        return pd.DataFrame()
    records: List[Dict[str, Any]] = []
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        row = json.loads(line)
        records.append(
            {
                "listing_id": row.get("listing_id", ""),
                "complex_id": row.get("complex_id") or "",
                "match_status": row.get("match_status", ""),
                "match_confidence": row.get("match_confidence", 0.0),
                "construction_scope": row.get("construction_scope", ""),
                "price_kind": row.get("price_kind", ""),
                "risk": row.get("risk", ""),
                "flags": ", ".join(row.get("flags", [])),
                "flag_count": len(row.get("flags", [])),
                "evidence_count": len(row.get("evidence", [])),
                "advice_ru": row.get("advice_ru", ""),
                "advice_kk": row.get("advice_kk", ""),
                "_raw": row,
            }
        )
    return pd.DataFrame(records)


def build_excel_bytes(df: pd.DataFrame) -> bytes:
    export_cols = [c for c in EXPORT_COLS if c in df.columns]
    out = io.BytesIO()
    with pd.ExcelWriter(out, engine="openpyxl") as writer:
        df[export_cols].to_excel(writer, index=False, sheet_name="ADAL_Predictions")
    return out.getvalue()


def filter_predictions(
    df: pd.DataFrame,
    risks: Optional[List[str]] = None,
    matches: Optional[List[str]] = None,
    flags: Optional[List[str]] = None,
    query: str = "",
    sort: str = "flag_count",
    ascending: bool = False,
) -> pd.DataFrame:
    if df.empty:
        return df
    out = df.copy()
    if risks:
        out = out[out["risk"].isin(risks)]
    if matches:
        out = out[out["match_status"].isin(matches)]
    if flags:
        out = out[out["flags"].apply(lambda s: any(f in [x.strip() for x in s.split(",")] for f in flags))]
    q = (query or "").strip().lower()
    if q:
        hay = out["listing_id"].str.lower() + " " + out["complex_id"].str.lower() + " " + out["flags"].str.lower()
        out = out[hay.str.contains(q, regex=False)]
    sort = sort if sort in SORT_COLUMNS else "flag_count"
    return out.sort_values(by=sort, ascending=ascending, kind="stable")


def compute_metrics(df: pd.DataFrame) -> Dict[str, Any]:
    total = int(len(df))
    if total == 0:
        return {"total": 0, "red": 0, "yellow": 0, "green": 0, "match_rate": 0.0}
    counts = df["risk"].value_counts().to_dict()
    matched = int((df["match_status"] == "matched").sum())
    return {
        "total": total,
        "red": int(counts.get("red", 0)),
        "yellow": int(counts.get("yellow", 0)),
        "green": int(counts.get("green", 0)),
        "match_rate": round(matched / total, 4),
    }


def facets(df: pd.DataFrame) -> Dict[str, List[str]]:
    if df.empty:
        return {"risks": [], "matches": [], "flags": []}
    return {
        "risks": sorted(df["risk"].dropna().unique().tolist()),
        "matches": sorted(df["match_status"].dropna().unique().tolist()),
        "flags": sorted({f.strip() for raw in df["flags"].fillna("") for f in raw.split(",") if f.strip()}),
    }


def row_records(df: pd.DataFrame) -> List[Dict[str, Any]]:
    cols = [c for c in DISPLAY_COLS if c in df.columns]
    return json.loads(df[cols].to_json(orient="records", force_ascii=False))


def listing_dossier(df: pd.DataFrame, listing_id: str) -> Optional[Dict[str, Any]]:
    hit = df[df["listing_id"] == listing_id]
    if hit.empty:
        return None
    raw = hit["_raw"].iloc[0]
    return {
        "listing_id": listing_id,
        "card": build_risk_card(raw),
        "evidence": build_evidence_items(raw.get("evidence", [])),
        "advice_ru": raw.get("advice_ru", ""),
        "advice_kk": raw.get("advice_kk", ""),
    }
