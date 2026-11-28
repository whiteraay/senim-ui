from typing import Dict, List, Tuple

from adal.cli import build_advice


def generate_buyer_advice(
    risk: str,
    flags: List[str],
    quotes: Dict[str, str],
    match_status: str,
    construction_scope: str,
) -> Tuple[str, str]:
    return build_advice(risk, flags, quotes, match_status, construction_scope)
