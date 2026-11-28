from typing import Any, Dict, List
import streamlit as st


def render_evidence_list(evidence: List[Dict[str, Any]], source_text: str = "") -> None:
    if not evidence:
        st.info("No supporting evidence items recorded.")
        return

    for idx, item in enumerate(evidence, start=1):
        flag = item.get("flag", "unknown")
        ev_type = item.get("type", "record")
        with st.expander(f"{idx}. [{flag}] — {ev_type}", expanded=(idx == 1)):
            if ev_type == "text" and item.get("quote"):
                quote = item["quote"]
                st.markdown(f"**Exact Quote:** `{quote}`")
                if source_text and quote in source_text:
                    highlighted = source_text.replace(
                        quote,
                        f"<mark style='background:#fef08a;padding:1px 3px;'>{quote}</mark>",
                        1,
                    )
                    st.markdown(highlighted, unsafe_allow_html=True)
            st.json(item)
