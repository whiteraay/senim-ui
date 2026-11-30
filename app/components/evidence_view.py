"""Evidence view model: inline highlight segments and ordered evidence items."""
from typing import Any, Dict, List


def build_highlight_segments(source_text: str, evidence: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Split raw ad text into segments; matched quotes carry the triggering flag.

    Segments are plain text (the frontend must render them as text, never HTML).
    """
    spans = []
    for item in evidence or []:
        quote = item.get("quote")
        if item.get("type") != "text" or not quote:
            continue
        start = item.get("start")
        end = item.get("end")
        if not (isinstance(start, int) and isinstance(end, int) and source_text[start:end] == quote):
            start = source_text.find(quote)
            end = start + len(quote) if start >= 0 else -1
        if start is None or start < 0:
            continue
        spans.append((start, end, item.get("flag", "")))
    spans.sort()

    segments: List[Dict[str, Any]] = []
    cursor = 0
    for start, end, flag in spans:
        if start < cursor:  # overlapping span: skip, already highlighted
            continue
        if start > cursor:
            segments.append({"text": source_text[cursor:start], "flag": None})
        segments.append({"text": source_text[start:end], "flag": flag})
        cursor = end
    if cursor < len(source_text):
        segments.append({"text": source_text[cursor:], "flag": None})
    return segments


def build_evidence_items(evidence: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return [{"index": i, **item} for i, item in enumerate(evidence or [], start=1)]
