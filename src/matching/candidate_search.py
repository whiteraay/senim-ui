import re
from typing import List

from adal.registry import RegistryRow


def _clean_text(value: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", (value or "").lower())).strip()


def find_candidates(rows: List[RegistryRow], query_name: str, limit: int = 5) -> List[RegistryRow]:
    norm_q = _clean_text(query_name or "")
    if not norm_q:
        return []
    scored = []
    for row in rows:
        candidates_str = " ".join([row.name, row.address, row.developer, " ".join(row.developer_aliases)])
        norm_c = _clean_text(candidates_str)
        score = 0
        if norm_q == _clean_text(row.name):
            score += 100
        elif norm_q in norm_c:
            score += 60
        tokens = [t for t in norm_q.split() if len(t) > 1]
        score += sum(10 for t in tokens if t in norm_c)
        if score > 0:
            scored.append((score, row))
    scored.sort(key=lambda item: item[0], reverse=True)
    return [row for _, row in scored[:limit]]
