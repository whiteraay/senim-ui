from typing import Any, Dict, List, Optional
import streamlit as st

from app.components.evidence_view import render_evidence_list
from app.components.risk_card import render_risk_summary
from src.pipeline import AdalPipeline
from src.preprocessing.language import detect_language


@st.cache_resource
def _get_pipeline() -> AdalPipeline:
    return AdalPipeline()


def run_buyer_view(
    text: str,
    lang_choice: str = "Auto",
    date_val: str = "2026-11-28",
    price_val: Optional[int] = None,
    area_val: Optional[float] = None,
    district_val: str = "",
    complex_id_val: str = "",
) -> Dict[str, Any]:
    pipeline = _get_pipeline()
    hint = None if lang_choice == "Auto" else ("ru" if "RU" in lang_choice else "kk")
    detected_lang = detect_language(text, hint=hint)
    payload: Dict[str, Any] = {
        "listing_id": "BUYER-UI",
        "date": date_val.strip(),
        "text": text,
        "price_kzt": price_val if price_val and price_val > 0 else None,
        "area_m2": area_val if area_val and area_val > 0 else None,
        "district_id": district_val.strip() or None,
        "language": detected_lang,
    }
    if complex_id_val.strip():
        payload["matched_complex_id"] = complex_id_val.strip()
        payload["match_status"] = "matched"
        payload["match_confidence"] = 0.95
    pred = pipeline.score_listing(payload)
    pred["detected_language"] = detected_lang
    return pred


def render_buyer_page() -> None:
    st.header("Buyer Check — Know Before You Buy")
    st.warning(
        "Decision-support tool only, not legal advice. A GREEN result does not guarantee a safe purchase. "
        "Always verify official documents on gov.kz."
    )

    lang_choice = st.selectbox("Language / Тіл / Язык", ["Auto", "Russian (RU)", "Kazakh (KK)"], key="buyer_lang")
    text = st.text_area(
        "Paste apartment advertisement (RU / KK / mixed)",
        height=150,
        placeholder="Example: ЖК Алтын Сарай, 1 корпус. Внесите бронь 300 000 тенге...",
        key="buyer_text",
    )

    c1, c2, c3, c4 = st.columns(4)
    date_val = c1.text_input("Listing Date (YYYY-MM-DD)", value="2026-11-28", key="buyer_date")
    price_val = c2.number_input("Advertised Price (KZT)", min_value=0, value=0, step=100000, key="buyer_price")
    area_val = c3.number_input("Area (m²)", min_value=0.0, value=0.0, step=1.0, key="buyer_area")
    district_val = c4.text_input("District ID (optional)", value="", placeholder="e.g. D01", key="buyer_district")

    complex_id_val = st.text_input(
        "Registry Complex ID (optional, for direct registry check)",
        value="",
        placeholder="e.g. SYN-ALT-1",
        key="buyer_complex_id",
    )

    if st.button("Analyze Advertisement", type="primary", key="buyer_analyze_btn"):
        pred = run_buyer_view(
            text=text,
            lang_choice=lang_choice,
            date_val=date_val,
            price_val=int(price_val) if price_val else None,
            area_val=float(area_val) if area_val else None,
            district_val=district_val,
            complex_id_val=complex_id_val,
        )
        st.caption(f"Detected language: `{pred['detected_language']}`")
        render_risk_summary(pred)

        st.subheader("Guidance & Questions for Seller")
        tab_ru, tab_kk = st.tabs(["Russian (RU)", "Kazakh (KK)"])
        with tab_ru:
            st.write(pred["advice_ru"])
        with tab_kk:
            st.write(pred["advice_kk"])

        st.subheader("Supporting Evidence")
        render_evidence_list(pred.get("evidence", []), source_text=text)
