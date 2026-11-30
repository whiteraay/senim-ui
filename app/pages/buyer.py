"""Buyer Check logic: runs the deterministic ADAL pipeline for one pasted listing."""
import json
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.components.evidence_view import build_evidence_items, build_highlight_segments
from app.components.risk_card import build_risk_card
from src.pipeline import AdalPipeline
from src.preprocessing.language import detect_language

DISCLAIMER = (
    "Decision-support only, not legal advice; a green outcome does not guarantee safety. "
    "Always verify official documents on gov.kz."
)

SAMPLE_ORDER = ["red", "yellow", "green", "insufficient_data", "not_applicable"]


@lru_cache(maxsize=1)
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
    hint = None if lang_choice == "Auto" else ("ru" if "RU" in lang_choice.upper() else "kk")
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


def build_buyer_response(text: str, **kwargs: Any) -> Dict[str, Any]:
    """Full dossier for the frontend: verdict card, highlighted text, evidence, RU/KK guidance."""
    pred = run_buyer_view(text=text, **kwargs)
    evidence = pred.get("evidence", []) or []
    return {
        "detected_language": pred["detected_language"],
        "card": build_risk_card(pred),
        "segments": build_highlight_segments(text, evidence),
        "evidence": build_evidence_items(evidence),
        "advice_ru": pred.get("advice_ru", ""),
        "advice_kk": pred.get("advice_kk", ""),
        "disclaimer": DISCLAIMER,
    }


def load_sample_presets(
    listings_path: str = "data/listings_val.jsonl",
    predictions_path: str = "outputs/predictions_val.jsonl",
) -> List[Dict[str, Any]]:
    """One one-click preset per risk tier, taken from the validation set."""
    lp, pp = Path(listings_path), Path(predictions_path)
    if not lp.exists() or not pp.exists():
        return []
    listings = [json.loads(x) for x in lp.read_text(encoding="utf-8").splitlines() if x.strip()]
    preds = {}
    for x in pp.read_text(encoding="utf-8").splitlines():
        if x.strip():
            row = json.loads(x)
            preds[row["listing_id"]] = row
    chosen: Dict[str, Dict[str, Any]] = {}
    for item in listings:
        risk = preds.get(item["listing_id"], {}).get("risk")
        if risk and risk not in chosen:
            chosen[risk] = {
                "id": item["listing_id"],
                "risk": risk,
                "language": item.get("language"),
                "text": item["text"],
                "date": item.get("date"),
                "price_kzt": item.get("price_kzt"),
                "area_m2": item.get("area_m2"),
                "district_id": item.get("district_id"),
                "complex_id": item.get("matched_complex_id"),
            }
    return [chosen[r] for r in SAMPLE_ORDER if r in chosen]
