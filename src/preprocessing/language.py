import re
from typing import Optional


def detect_language(text: Optional[str], hint: Optional[str] = None) -> str:
    if hint and hint.lower().startswith("ru"):
        return "ru"
    if hint and hint.lower().startswith("kk"):
        return "kk"

    t = text or ""
    kk_specific = set("әіңғүұқөһӘІҢҒҮҰҚӨҺ")
    has_kk = any(ch in kk_specific for ch in t)
    has_ru_or_cyr = bool(re.search(r"[а-яА-ЯёЁ]", t))

    if has_kk and has_ru_or_cyr:
        return "mixed"
    if has_kk:
        return "kk"
    if has_ru_or_cyr:
        return "ru"
    return "mixed"
