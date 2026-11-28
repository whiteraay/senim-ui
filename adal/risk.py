from typing import Iterable, List, Set, Tuple

PAYMENT_SCHEMES: Set[str] = {
    "preliminary_contract",
    "early_booking",
    "direct_installment",
    "share_scheme",
}

INDEPENDENT_YELLOW_FLAGS: Set[str] = {
    "developer_mismatch",
    "price_anomaly",
}


def decide(
    match_status: str,
    construction_status: str,
    basis_status: str,
    flags: Iterable[str],
) -> Tuple[str, List[str]]:
    flag_set: Set[str] = set(flags or [])
    reasons: List[str] = []

    if construction_status == "completed" or "completed" in flag_set:
        if flag_set & INDEPENDENT_YELLOW_FLAGS:
            if "developer_mismatch" in flag_set:
                reasons.append("developer_mismatch_on_completed")
            if "price_anomaly" in flag_set:
                reasons.append("price_anomaly_on_completed")
            return "yellow", reasons
        return "not_applicable", ["completed_building"]

    has_payment_scheme = bool(flag_set & PAYMENT_SCHEMES)
    has_no_permit = "no_permit" in flag_set or (
        match_status == "matched"
        and construction_status in ("building", "problem")
        and basis_status == "confirmed_absent"
    )

    if (
        match_status == "matched"
        and construction_status in ("building", "problem")
        and has_no_permit
        and has_payment_scheme
    ):
        reasons.append("no_permit_with_payment_scheme")
        return "red", reasons

    if flag_set & INDEPENDENT_YELLOW_FLAGS:
        if "developer_mismatch" in flag_set:
            reasons.append("developer_mismatch")
        if "price_anomaly" in flag_set:
            reasons.append("price_anomaly")
        return "yellow", reasons

    if construction_status == "problem":
        reasons.append("problem_construction_status")
        return "yellow", reasons

    if has_no_permit:
        reasons.append("no_permit")
        return "yellow", reasons

    if (
        match_status == "matched"
        and construction_status in ("building", "problem")
        and has_payment_scheme
    ):
        reasons.append("payment_scheme_pre_completion")
        return "yellow", reasons

    if match_status != "matched":
        reasons.append(f"match_status_{match_status}")
        return "insufficient_data", reasons

    if construction_status not in ("building", "problem", "completed"):
        reasons.append("unknown_construction_status")
        return "insufficient_data", reasons

    if basis_status not in ("permit", "guarantee"):
        reasons.append(f"basis_status_{basis_status}")
        return "insufficient_data", reasons

    reasons.append(f"verified_{basis_status}")
    return "green", reasons
