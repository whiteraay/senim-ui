import argparse
import json
import os
import re
import sys
from typing import Any, Dict, List, Optional, Set, Tuple

from adal.normalize import parse_date
from adal.price import load_prices, median_for
from adal.registry import load_registry, row_on
from adal.risk import decide

FLAG_ORDER: List[str] = [
    "no_permit",
    "unknown_object",
    "preliminary_contract",
    "early_booking",
    "direct_installment",
    "share_scheme",
    "developer_mismatch",
    "price_anomaly",
    "completed",
]

PAYMENT_SCHEMES: Set[str] = {
    "preliminary_contract",
    "early_booking",
    "direct_installment",
    "share_scheme",
}

PATTERNS: Dict[str, List[str]] = {
    "early_booking": [
        r"(?:внесите|оплатите|платная|за|на\s+\d+\s+дней)?\s*брон[ьі](?:\s+(?:за|на)?\s*[\d\s.,]+\s*(?:тенге|₸|тг))?",
        r"(?:[\d\s.,]+\s*(?:₸|тенге|тг)\s*)?брондау(?:\s+үшін|\s+ақысы|\s+жасау)?(?:\s*—?\s*[\d\s.,]+\s*(?:₸|тенге|тг))?",
        r"(?:[\d\s.,]+\s*(?:₸|тенге|тг)\s*)?задаток(?:\s+төлеңіз)?",
        r"(?:оплатите\s+)?резерв(?:\s+[\d\s.,]+\s*(?:₸|тенге|тг))?",
        r"(?:[\d\s.,]+\s*(?:₸|тенге|тг)\s+)?гарантийный\s+взнос(?:\s*—?\s*[\d\s.,]+\s*(?:₸|тенге|тг))?",
        r"(?:[\d\s.,]+\s*(?:₸|тенге|тг)\s+)?алдын\s+ала\s+төлем(?:\s+жасаңыз)?",
        r"закрепим\s+за\s+вами\s+квартиру\s+за\s+[\d\s.,]+\s*(?:₸|тенге|тг)\s+гарантийного\s+взноса",
        r"пәтерді\s+сізге\s+бекітіп\s+береміз,\s*[\d\s.,]+\s*(?:₸|тенге|тг)\s+кепілдік\s+жарна",
    ],
    "preliminary_contract": [
        r"(?:по\s+)?предварительному?\s+договор[уа]?\s+купли-продажи",
        r"предварительный\s+договор",
        r"алдын\s+ала\s+келісімшарт(?:\s+жасаймыз)?",
        r"алдын\s+ала\s+сатып\s+алу-сату\s+шарты?",
    ],
    "direct_installment": [
        r"рассрочк[аи]\s+(?:от\s+застройщика|напрямую\s+застройщику|без\s+банка)(?:\s+(?:до\s+(?:сдачи|ввода)\s+дома|на\s+период\s+строительства))?",
        r"құрылыс\s+(?:біткенше|аяқталғанша|кезеңінде)\s+құрылыс\s+салушыға\s+тікелей\s+бөліп\s+төлеу(?:\ге\s+болады)?",
        r"құрылыс\s+салушыға\s+тікелей\s+бөліп\s+төлеу",
    ],
    "share_scheme": [
        r"(?:вступайте\s+в\s+жск,\s*)?паевой\s+взнос(?:\s+[\d,.\s]+\s*(?:млн|тыс)?\s*₸)?",
        r"кооперативіне\s+пай\s+жарнасын\s+төлеңіз",
        r"инвестициялық\s+шарт(?:\s+(?:жасасып|арқылы\s+қатысу|бойынша\s+ресімдейміз))?",
        r"инвестиционный\s+договор",
        r"долевое\s+участие\s+через\s+тоо",
    ],
}

NEGATION_OR_QUOTE_MARKERS: List[str] = [
    "не требуется",
    "не принимаем",
    "не нужна",
    "не работаем",
    "запрещены",
    "қажет емес",
    "талап етілмейді",
    "заңсыз",
    "жасамаймыз",
    "қабылдамаймыз",
    "істемейміз",
    "жоқ —",
    "отзыв покупателя",
    "прокуратура предупреждает",
    "другие продавцы говорят",
    "басқа сатушылар",
    "«",
    "»",
]


def _is_negated_or_quoted(text: str, start: int, end: int) -> bool:
    window_start = max(0, start - 90)
    window_end = min(len(text), end + 90)
    ctx = text[window_start:window_end].lower()
    if any(m in ctx for m in NEGATION_OR_QUOTE_MARKERS):
        return True
    sent_start = max(
        text.rfind(".", 0, start),
        text.rfind("!", 0, start),
        text.rfind("?", 0, start),
        text.rfind("\n", 0, start),
    )
    sent_start = 0 if sent_start < 0 else sent_start + 1
    ends = [p for p in (text.find(".", end), text.find("!", end), text.find("?", end), text.find("\n", end)) if p >= 0]
    sent_end = min(len(text), *ends) if ends else len(text)
    sent = text[sent_start:sent_end].lower()
    return any(m in sent for m in NEGATION_OR_QUOTE_MARKERS)


def extract_text_flags_and_quotes(
    text: str, model_path: str = "models/payment_classifier.pkl"
) -> Tuple[Set[str], Dict[str, str]]:
    found_flags: Set[str] = set()
    quotes: Dict[str, str] = {}
    if not text:
        return found_flags, quotes

    for flag in ("preliminary_contract", "early_booking", "direct_installment", "share_scheme"):
        for pat in PATTERNS[flag]:
            for m in re.finditer(pat, text, flags=re.IGNORECASE | re.UNICODE):
                q = m.group(0)
                if not q or q not in text:
                    continue
                if _is_negated_or_quoted(text, m.start(), m.end()):
                    continue
                found_flags.add(flag)
                quotes[flag] = q
                break
            if flag in found_flags:
                break

    if os.path.exists(model_path):
        try:
            from scripts.train_classifier import predict_payment_flags

            clf_flags = predict_payment_flags(text, model_path=model_path)
            for fl in clf_flags:
                if fl in PAYMENT_SCHEMES and fl not in found_flags:
                    for pat in PATTERNS.get(fl, []):
                        m = re.search(pat, text, flags=re.IGNORECASE | re.UNICODE)
                        if m and not _is_negated_or_quoted(text, m.start(), m.end()):
                            q = m.group(0)
                            if q in text:
                                found_flags.add(fl)
                                quotes[fl] = q
                                break
        except Exception:
            pass

    return found_flags, quotes


def infer_price_kind(listing: Dict[str, Any]) -> str:
    explicit = listing.get("price_kind")
    if explicit in ("full", "deposit", "monthly", "unknown"):
        return explicit

    price = listing.get("price_kzt")
    if price is None:
        return "unknown"

    txt = (listing.get("text") or "").lower()
    has_monthly = any(k in txt for k in ["в месяц", "ежемесячно", "айына"])
    has_deposit = any(k in txt for k in ["первый взнос", "алғашқы жарна", "бастапқы жарна", "бронь", "задаток"])
    has_full = any(k in txt for k in ["полная стоимость", "полная цена", "толық құны", "толық баға"])

    if has_monthly and (has_deposit or has_full):
        return "unknown"
    if has_monthly:
        return "monthly"
    if has_deposit and not has_full:
        return "deposit"
    if has_full or listing.get("area_m2"):
        return "full"
    return "unknown"


def build_advice(
    risk: str,
    flags: List[str],
    quotes: Dict[str, str],
    match_status: str,
    construction_scope: str,
) -> Tuple[str, str]:
    if risk == "not_applicable":
        ru = (
            "Дом введён в эксплуатацию. Проверка долевого строительства неприменима. "
            "Уточните у продавца: 1) Какой документ подтверждает ввод дома в эксплуатацию? "
            "2) Кто собственник квартиры и какой документ это подтверждает? "
            "3) Какой именно договор вам предлагают подписать?"
        )
        kk = (
            "Үй пайдалануға берілген. Үлестік құрылыс тексеруі қолданылмайды. "
            "Сатушыдан нақтылаңыз: 1) Үйдің пайдалануға берілгенін қандай құжат растайды? "
            "2) Пәтердің иесі кім және оны қандай құжат растайды? "
            "3) Сізге нақты қандай шарт жасасу ұсынылады?"
        )
        return ru, kk

    reasons_ru, reasons_kk = [], []
    for f in FLAG_ORDER:
        if f not in flags:
            continue
        q = quotes.get(f)
        suffix = f" («{q}»)" if q else ""
        reasons_ru.append(f"{f}{suffix}")
        reasons_kk.append(f"{f}{suffix}")

    r_txt_ru = "; ".join(reasons_ru) if reasons_ru else "существенных нарушений по имеющимся данным не выявлено"
    r_txt_kk = "; ".join(reasons_kk) if reasons_kk else "қолда бар деректер бойынша елеулі бұзушылықтар анықталған жоқ"

    questions_ru = (
        "1) Каков точный адрес и номер корпуса или очереди? "
        "2) Какой именно договор вам предлагают подписать? "
        "3) Кому, в каком размере и за что нужно платить? "
        "4) Каким документом подтверждено право принимать деньги по этому корпусу?"
    )
    questions_kk = (
        "1) Корпустың немесе кезектің нақты мекенжайы мен нөмірі қандай? "
        "2) Сізге нақты қандай шарт жасасу ұсынылады? "
        "3) Төлемді кімге, қандай мөлшерде және не үшін төлеу керек? "
        "4) Осы корпус бойынша ақша қабылдау құқығын қандай құжат растайды?"
    )

    if match_status != "matched" or risk == "insufficient_data":
        ru = (
            f"Информации недостаточно для надёжного вывода (статус: {match_status}; признаки: {r_txt_ru}). "
            f"Запросите у продавца: {questions_ru}"
        )
        kk = (
            f"Сенімді қорытынды үшін ақпарат жеткіліксіз (мәртебе: {match_status}; белгілер: {r_txt_kk}). "
            f"Сатушыдан сұраңыз: {questions_kk}"
        )
        return ru, kk

    ru = (
        f"Уровень проверки: {risk} (признаки: {r_txt_ru}). Вопросы продавцу: {questions_ru} "
        f"Проверьте объект на официальных ресурсах gov.kz."
    )
    kk = (
        f"Тексеру деңгейі: {risk} (белгілер: {r_txt_kk}). Сатушыға сұрақтар: {questions_kk} "
        f"Объектіні gov.kz ресми ресурстарында тексеріңіз."
    )
    return ru, kk


def predict_listing(
    listing: Dict[str, Any],
    reg: List[Any],
    prices: List[Any],
    model_path: str = "models/payment_classifier.pkl",
) -> Dict[str, Any]:
    lid = listing.get("listing_id", "")
    text = listing.get("text") or ""
    date_str = listing.get("date") or ""
    on = parse_date(date_str) if date_str else None

    ms = listing.get("match_status") or ("matched" if listing.get("matched_complex_id") else "insufficient_data")
    cid = listing.get("matched_complex_id") if ms == "matched" else None
    conf = float(listing.get("match_confidence", 1.0 if ms == "matched" else 0.0))

    row = row_on(reg, cid, on) if (ms == "matched" and cid and on) else None
    cstat = row.construction_status if row else "unknown"
    bstat = row.basis_status if row else "unknown"

    scope = (
        "completed"
        if cstat == "completed"
        else ("pre_completion" if (ms == "matched" and cstat in ("building", "problem")) else "unknown")
    )

    flags, quotes = extract_text_flags_and_quotes(text, model_path=model_path)
    if ms == "not_found":
        flags.add("unknown_object")
    if row and cstat == "completed":
        flags.add("completed")
    if row and bstat == "confirmed_absent" and cstat in ("building", "problem"):
        flags.add("no_permit")

    pk = infer_price_kind(listing)
    price = listing.get("price_kzt")
    area = listing.get("area_m2")
    dist = listing.get("district_id")
    calc = None
    if pk == "full" and price and area and dist and on:
        med = median_for(prices, dist, on)
        if med and float(area) > 0 and (float(price) / float(area)) < 0.75 * float(med):
            flags.add("price_anomaly")
            calc = {
                "flag": "price_anomaly",
                "type": "calculation",
                "price_kzt": price,
                "area_m2": area,
                "price_per_m2": round(float(price) / float(area)),
                "median_kzt_m2": med,
                "district_id": dist,
                "month": date_str[:7],
            }

    ordered_flags = [f for f in FLAG_ORDER if f in flags]
    risk, _ = decide(ms, cstat, bstat, ordered_flags)

    evidence: List[Dict[str, Any]] = []
    for f in ordered_flags:
        if f in PAYMENT_SCHEMES and f in quotes:
            q = quotes[f]
            idx = text.find(q)
            if idx >= 0:
                evidence.append(
                    {
                        "flag": f,
                        "type": "text",
                        "quote": q,
                        "start": idx,
                        "end": idx + len(q),
                    }
                )
        elif f in ("no_permit", "completed") and row is not None:
            fld = "basis_status" if f == "no_permit" else "construction_status"
            val = bstat if f == "no_permit" else cstat
            evidence.append(
                {
                    "flag": f,
                    "type": "registry",
                    "complex_id": cid,
                    "source_ref": row.source_ref,
                    "field": fld,
                    "value": val,
                }
            )
        elif f == "unknown_object":
            evidence.append(
                {
                    "flag": "unknown_object",
                    "type": "lookup",
                    "match_status": "not_found",
                    "registry_date": date_str,
                }
            )
        elif f == "price_anomaly" and calc is not None:
            evidence.append(calc)

    adv_ru, adv_kk = build_advice(risk, ordered_flags, quotes, ms, scope)

    return {
        "listing_id": lid,
        "complex_id": cid,
        "match_status": ms,
        "match_confidence": conf,
        "construction_scope": scope,
        "price_kind": pk,
        "flags": ordered_flags,
        "risk": risk,
        "evidence": evidence,
        "advice_ru": adv_ru,
        "advice_kk": adv_kk,
    }


def run_check(listings_path: str, registry_path: str, prices_path: str, out_path: str) -> None:
    reg = load_registry(registry_path)
    prices = load_prices(prices_path)
    out_dir = os.path.dirname(out_path)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    count = 0
    with open(listings_path, "r", encoding="utf-8") as src, open(out_path, "w", encoding="utf-8") as dst:
        for line in src:
            line = line.strip()
            if not line:
                continue
            item = json.loads(line)
            pred = predict_listing(item, reg, prices)
            dst.write(json.dumps(pred, ensure_ascii=False) + "\n")
            count += 1
    print(f"Wrote {count} predictions to {out_path}")


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(prog="adal")
    subparsers = parser.add_subparsers(dest="command", required=True)

    check_p = subparsers.add_parser("check", help="Score listings against registry and prices")
    check_p.add_argument("--listings", required=True)
    check_p.add_argument("--registry", required=True)
    check_p.add_argument("--prices", required=True)
    check_p.add_argument("--out", required=True)

    args = parser.parse_args(argv)
    if args.command == "check":
        run_check(args.listings, args.registry, args.prices, args.out)
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
