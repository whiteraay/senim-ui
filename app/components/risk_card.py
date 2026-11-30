"""Risk verdict card model: pure-Python view data for the frontend (no UI framework)."""
from typing import Any, Dict, List, Optional

RISK_LABELS = {
    "red": "RED",
    "yellow": "YELLOW",
    "green": "GREEN",
    "insufficient_data": "INSUFFICIENT_DATA",
    "not_applicable": "NOT_APPLICABLE",
}

RISK_COLORS = {
    "red": "#D1384A",
    "yellow": "#E0A32E",
    "green": "#5FA37A",
    "insufficient_data": "#6F7F94",
    "not_applicable": "#7C8B99",
}


def _price_block(evidence: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    for item in evidence:
        if item.get("type") == "calculation" and item.get("price_per_m2"):
            median = item.get("median_kzt_m2")
            ppm = item.get("price_per_m2")
            ratio = round(float(ppm) / float(median), 3) if median else None
            return {
                "price_per_m2": ppm,
                "median_kzt_m2": median,
                "ratio_to_median": ratio,
                "district_id": item.get("district_id"),
                "month": item.get("month"),
                "price_kzt": item.get("price_kzt"),
                "area_m2": item.get("area_m2"),
            }
    return None


def build_risk_card(prediction: Dict[str, Any]) -> Dict[str, Any]:
    risk = str(prediction.get("risk", "insufficient_data")).lower()
    evidence = prediction.get("evidence", []) or []
    return {
        "risk": risk,
        "label": RISK_LABELS.get(risk, risk.upper()),
        "color": RISK_COLORS.get(risk, RISK_COLORS["insufficient_data"]),
        "match_status": prediction.get("match_status"),
        "match_confidence": prediction.get("match_confidence"),
        "complex_id": prediction.get("complex_id"),
        "construction_scope": prediction.get("construction_scope"),
        "price_kind": prediction.get("price_kind"),
        "flags": list(prediction.get("flags", []) or []),
        "price_block": _price_block(evidence),
    }
