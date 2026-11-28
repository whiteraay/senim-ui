import re
from typing import List, Optional, Tuple

from adal.registry import RegistryRow
from src.matching.candidate_search import find_candidates


def _clean_text(value: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", (value or "").lower())).strip()


def resolve_complex(
    rows: List[RegistryRow],
    complex_name: Optional[str],
    building: Optional[str] = None,
) -> Tuple[Optional[str], str, float]:
    norm_name = _clean_text(complex_name or "")
    if not norm_name:
        return None, "insufficient_data", 0.0

    exact_matches = [r for r in rows if _clean_text(r.name) == norm_name]
    if building:
        b_norm = _clean_text(building)
        b_filtered = [r for r in exact_matches if _clean_text(r.building) == b_norm]
        if b_filtered:
            exact_matches = b_filtered

    if len(exact_matches) == 1:
        return exact_matches[0].complex_id, "matched", 0.95
    if len(exact_matches) > 1:
        distinct_ids = {r.complex_id for r in exact_matches}
        if len(distinct_ids) == 1:
            return next(iter(distinct_ids)), "matched", 0.92
        return None, "insufficient_data", 0.4

    cands = find_candidates(rows, complex_name or "", limit=3)
    distinct_cands = {r.complex_id for r in cands}
    if len(distinct_cands) == 1:
        return next(iter(distinct_cands)), "matched", 0.78
    if len(distinct_cands) > 1:
        return None, "insufficient_data", 0.35
    return None, "not_found", 0.0
