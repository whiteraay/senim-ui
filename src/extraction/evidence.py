from typing import Any, Dict, List


def filter_valid_text_evidence(text: str, evidence: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    verified: List[Dict[str, Any]] = []
    for item in evidence:
        if item.get("type") == "text":
            quote = item.get("quote", "")
            if not quote or quote not in text:
                continue
        verified.append(item)
    return verified
