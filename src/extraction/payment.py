from typing import Dict, Set, Tuple

from adal.cli import extract_text_flags_and_quotes


def detect_payment_signals(text: str, model_path: str = "models/payment_classifier.pkl") -> Tuple[Set[str], Dict[str, str]]:
    return extract_text_flags_and_quotes(text, model_path=model_path)
