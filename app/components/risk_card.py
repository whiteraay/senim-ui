from typing import Any, Dict, List
import streamlit as st

RISK_COLORS = {
    "red": "#d92d20",
    "yellow": "#dc6803",
    "green": "#15803d",
    "insufficient_data": "#475467",
    "not_applicable": "#0284c7",
}


def render_risk_summary(prediction: Dict[str, Any]) -> None:
    risk = str(prediction.get("risk", "insufficient_data")).lower()
    color = RISK_COLORS.get(risk, "#475467")
    flags: List[str] = prediction.get("flags", [])
    st.markdown(
        f"<div style='padding:12px 16px;border-left:6px solid {color};border-radius:6px;background:#f8fafc;'>"
        f"<strong>Risk Status:</strong> <span style='color:{color};font-weight:700;'>{risk.upper()}</span><br/>"
        f"<strong>Match Status:</strong> {prediction.get('match_status')} "
        f"(confidence: {prediction.get('match_confidence')}) | "
        f"<strong>Scope:</strong> {prediction.get('construction_scope')} | "
        f"<strong>Price Kind:</strong> {prediction.get('price_kind')}"
        f"</div>",
        unsafe_allow_html=True,
    )
    if flags:
        st.write("**Detected Flags:**", ", ".join(flags))
    else:
        st.write("**Detected Flags:** None")
