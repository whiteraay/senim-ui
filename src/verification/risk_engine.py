from typing import Iterable, List, Tuple

from adal.risk import decide


def evaluate_risk(
    match_status: str,
    construction_status: str,
    basis_status: str,
    flags: Iterable[str],
) -> Tuple[str, List[str]]:
    return decide(match_status, construction_status, basis_status, flags)
