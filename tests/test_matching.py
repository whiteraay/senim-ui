from adal.registry import load_registry
from src.matching.resolver import resolve_complex


def test_resolver_states():
    rows = load_registry("data/registry.csv")
    missing_id, missing_status, _ = resolve_complex(rows, "")
    assert missing_id is None
    assert missing_status == "insufficient_data"

    unknown_id, unknown_status, _ = resolve_complex(rows, "NonExistentGhostComplex9999")
    assert unknown_id is None
    assert unknown_status == "not_found"
