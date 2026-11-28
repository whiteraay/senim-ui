import io
import json
from pathlib import Path
from typing import Any, Dict, List
import pandas as pd
import streamlit as st

from app.components.evidence_view import render_evidence_list
from app.components.risk_card import render_risk_summary


def load_predictions_df(path: str = "outputs/predictions_val.jsonl") -> pd.DataFrame:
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
    export_cols = [
        c
        for c in [
            "listing_id",
            "complex_id",
            "match_status",
            "match_confidence",
            "construction_scope",
            "price_kind",
            "risk",
            "flags",
            "flag_count",
            "evidence_count",
            "advice_ru",
            "advice_kk",
        ]
        if c in df.columns
    ]
    out = io.BytesIO()
    with pd.ExcelWriter(out, engine="openpyxl") as writer:
        df[export_cols].to_excel(writer, index=False, sheet_name="ADAL_Predictions")
    return out.getvalue()


def render_specialist_page(predictions_path: str = "outputs/predictions_val.jsonl") -> None:
    st.header("Specialist Review — Risk Monitoring & Export")
    df = load_predictions_df(predictions_path)
    if df.empty:
        st.warning("No predictions found. Run `make predict` first.")
        return

    c1, c2, c3 = st.columns(3)
    risk_options = sorted(df["risk"].dropna().unique().tolist())
    match_options = sorted(df["match_status"].dropna().unique().tolist())
    flag_options = sorted(
        {fl.strip() for raw_flags in df["flags"].fillna("") for fl in raw_flags.split(",") if fl.strip()}
    )

    selected_risks = c1.multiselect("Filter by Risk", risk_options, default=risk_options, key="spec_risk")
    selected_matches = c2.multiselect("Filter by Match Status", match_options, default=match_options, key="spec_match")
    selected_flags = c3.multiselect("Filter by Flag (any match)", flag_options, default=[], key="spec_flag")

    sort_col = st.selectbox(
        "Sort by",
        ["risk", "flag_count", "match_confidence", "listing_id"],
        index=1,
        key="spec_sort",
    )
    ascending = st.checkbox("Ascending order", value=False, key="spec_asc")

    filtered = df[df["risk"].isin(selected_risks) & df["match_status"].isin(selected_matches)].copy()
    if selected_flags:
        filtered = filtered[
            filtered["flags"].apply(lambda s: any(f in [x.strip() for x in s.split(",")] for f in selected_flags))
        ]
    filtered = filtered.sort_values(by=sort_col, ascending=ascending)

    st.metric("Matching Listings", len(filtered))
    display_cols = [
        "listing_id",
        "complex_id",
        "match_status",
        "match_confidence",
        "construction_scope",
        "price_kind",
        "risk",
        "flags",
        "evidence_count",
    ]
    st.dataframe(filtered[display_cols], use_container_width=True, hide_index=True)

    excel_data = build_excel_bytes(filtered)
    st.download_button(
        label="Export Filtered Listings to Excel (.xlsx)",
        data=excel_data,
        file_name="adal_specialist_review.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        key="spec_excel_btn",
    )

    if not filtered.empty:
        chosen_id = st.selectbox("Inspect Listing Evidence", filtered["listing_id"].tolist(), key="spec_inspect")
        raw_row = filtered[filtered["listing_id"] == chosen_id]["_raw"].iloc[0]
        render_risk_summary(raw_row)
        render_evidence_list(raw_row.get("evidence", []))
