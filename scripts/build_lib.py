"""Helpers for building the annotated dataset. Gold labels are hand-specified per family;
they are cross-checked against the REGISTRY (not against the prediction engine's keyword rules)."""
import sys, json
from fractions import Fraction
sys.path.insert(0, ".")
from adal.registry import load_registry, row_on
from adal.normalize import parse_date, name_key
from adal.price import load_prices, median_for
from adal.risk import decide

REG = load_registry("data/registry.csv")
PRICES = load_prices("data/market_prices.csv")
FLAG_ORDER = ["no_permit", "unknown_object", "preliminary_contract", "early_booking", "direct_installment",
              "share_scheme", "developer_mismatch", "price_anomaly", "completed"]
SCHEMES = {"preliminary_contract", "early_booking", "direct_installment", "share_scheme"}
TEXT_FLAGS = SCHEMES            # flags whose evidence is a quote from the ad text

VER = {
    "early_booking": ("продавец предлагает платёж для закрепления квартиры", "сатушы пәтерді бекіту үшін төлем ұсынады"),
    "preliminary_contract": ("предлагается предварительный договор купли-продажи", "алдын ала сатып алу-сату шарты ұсынылады"),
    "direct_installment": ("предлагается рассрочка напрямую застройщику до ввода дома", "пайдалануға беруге дейін құрылыс салушыға тікелей бөліп төлеу ұсынылады"),
    "share_scheme": ("предлагается паевая, кооперативная или инвестиционная схема", "жарналық, кооперативтік немесе инвестициялық схема ұсынылады"),
    "no_permit": ("по записи реестра на дату объявления подтверждено отсутствие обоих оснований привлечения средств (confirmed_absent)", "хабарландыру күніндегі тізілім жазбасы бойынша қаражат тартудың екі негізінің де жоқ екені расталған (confirmed_absent)"),
    "unknown_object": ("по указанным реквизитам объект в реестре не найден", "көрсетілген деректер бойынша объект тізілімнен табылған жоқ"),
    "developer_mismatch": ("названный в тексте застройщик отличается от застройщика в записи реестра", "мәтінде аталған құрылыс салушы тізілім жазбасындағы құрылыс салушыдан өзгеше"),
    "price_anomaly": ("полная цена за м² ниже 75% медианы района", "толық бағаның 1 м²-і аудан медианасының 75%-нан төмен"),
    "completed": ("ввод корпуса подтверждён записью реестра", "корпустың пайдалануға берілгені тізілім жазбасымен расталған"),
    "problem": ("в записи реестра объект отмечен как проблемный", "тізілім жазбасында объект проблемалық деп белгіленген"),
}
MISS = {
    "complex_name": ("название ЖК", "тұрғын үй кешенінің атауы"),
    "address": ("адрес, микрорайон или участок", "мекенжай, шағын аудан немесе телім"),
    "building": ("номер корпуса, блока или очереди", "корпус, блок немесе кезек нөмірі"),
    "construction_status": ("подтверждённая стадия строительства", "құрылыстың расталған кезеңі"),
    "basis_status": ("подтверждённое основание привлечения средств (разрешение акимата или гарантия Единого оператора)", "қаражат тартудың расталған негізі (әкімдік рұқсаты немесе Бірыңғай оператор кепілдігі)"),
    "registry_record": ("запись реестра на дату объявления", "хабарландыру күніндегі тізілім жазбасы"),
    "full_price": ("полная цена квартиры", "пәтердің толық бағасы"),
    "payment_terms": ("получатель платежа, стадия строительства и содержание предложения о рассрочке", "бөліп төлеудің алушысы, құрылыс кезеңі және ұсыныс мазмұны"),
}
Q = {
    "addr": ("Каков точный адрес и номер корпуса или очереди?", "Корпустың немесе кезектің нақты мекенжайы мен нөмірі қандай?"),
    "name": ("Как точно называется жилой комплекс и кто застройщик?", "Тұрғын үй кешенінің нақты атауы қандай және құрылыс салушы кім?"),
    "contract": ("Какой именно договор вам предлагают подписать?", "Сізге нақты қандай шарт жасасу ұсынылады?"),
    "payment": ("Кому, в каком размере и за что нужно платить, и что вернут, если сделка не состоится?", "Төлемді кімге, қандай мөлшерде және не үшін төлеу керек, мәміле болмаса не қайтарылады?"),
    "doc": ("Каким документом подтверждено право принимать деньги по этому корпусу (разрешение акимата или гарантия Единого оператора)?", "Осы корпус бойынша ақша қабылдау құқығын қандай құжат растайды (әкімдік рұқсаты немесе Бірыңғай оператор кепілдігі)?"),
    "dev": ("Какое юридическое лицо является застройщиком (название и БИН)?", "Құрылыс салушы қандай заңды тұлға (атауы және БСН)?"),
    "price": ("Что входит в указанную сумму: полная цена квартиры, взнос или платёж?", "Көрсетілген сомаға не кіреді: пәтердің толық бағасы, жарна немесе төлем?"),
    "inst": ("Кому платить по рассрочке, на какой стадии строительства и на каких условиях?", "Бөліп төлеуді кімге, құрылыстың қай кезеңінде және қандай шартпен төлеу керек?"),
    "act": ("Какой документ подтверждает ввод дома в эксплуатацию?", "Үйдің пайдалануға берілгенін қандай құжат растайды?"),
    "title": ("Кто собственник квартиры и какой документ это подтверждает?", "Пәтердің иесі кім және оны қандай құжат растайды?"),
}
OFFICIAL = {
    "default": ("Проверьте объект и документ-основание в управлении строительства или акимате и на официальных ресурсах gov.kz; запросите копию документа у застройщика.",
                "Объектіні және негіздеме құжатын құрылыс басқармасында немесе әкімдікте, сондай-ақ gov.kz ресми ресурстарында тексеріңіз; құжаттың көшірмесін құрылыс салушыдан сұраңыз."),
    "insufficient": ("Уточните реквизиты у продавца, затем проверьте корпус в управлении строительства или акимате.",
                     "Сатушыдан деректемелерді нақтаңыз, содан кейін корпусты құрылыс басқармасында немесе әкімдікте тексеріңіз."),
    "completed": ("Запросите акт ввода в эксплуатацию и проверьте права на квартиру при оформлении сделки.",
                  "Пайдалануға беру актісін сұраңыз және мәміле жасау кезінде пәтерге құқықтарды тексеріңіз."),
}
CLOSE = {
    "green": ("Документально подтверждённых рисков по этим данным не выявлено; это не заменяет проверку конкретной сделки.",
              "Осы деректер бойынша құжатпен расталған тәуекелдер анықталған жоқ; бұл нақты мәмілені тексеруді алмастырмайды."),
    "yellow": ("Требуется проверка перед любыми платежами.", "Кез келген төлемге дейін тексеру қажет."),
    "red": ("Высокий приоритет проверки: не вносите платежи до подтверждения основания.",
            "Тексерудің жоғары басымдығы: негіздеме расталғанға дейін төлем жасамаңыз."),
    "insufficient_data": ("Информации недостаточно для надёжного вывода; это не означает, что проект небезопасен.",
                          "Сенімді қорытынды үшін ақпарат жеткіліксіз; бұл жобаның қауіпті екенін білдірмейді."),
    "not_applicable": ("Дом введён. Проверка долевого строительства неприменима.",
                       "Үй пайдалануға берілген. Үлестік құрылыс тексеруі қолданылмайды."),
}


def pick_questions(risk, flags, missing, pk, tags):
    qs = []
    if risk == "not_applicable":
        qs = ["act", "title", "contract"]
        if "early_booking" in flags:
            qs.append("payment")
        return qs
    if "complex_name" in missing: qs.append("name")
    if "address" in missing or "building" in missing: qs.append("addr")
    if SCHEMES & set(flags): qs += ["contract", "payment"]
    if "ambiguous_installment" in tags: qs.append("inst")
    if "developer_mismatch" in flags: qs.append("dev")
    if "price_anomaly" in flags or pk in ("deposit", "monthly"): qs.append("price")
    qs.append("doc")
    for k in ("contract", "addr", "name"):
        if len(set(qs)) >= 3: break
        qs.append(k)
    out = []
    for k in qs:
        if k not in out: out.append(k)
    return out[:5]


def advice(risk, flags, missing, quotes, pk, tags, problem):
    li = 0 if True else 1
    ver_ru, ver_kk = [], []
    for f in FLAG_ORDER:
        if f in flags:
            r, k = VER[f]
            if f in quotes:
                r += f" (в объявлении: «{quotes[f]}»)"; k += f" (хабарландыруда: «{quotes[f]}»)"
            ver_ru.append(r); ver_kk.append(k)
    if problem:
        ver_ru.append(VER["problem"][0]); ver_kk.append(VER["problem"][1])
    if not ver_ru:
        ver_ru = ["документально подтверждённых рисков по имеющимся данным нет"]
        ver_kk = ["қолда бар деректер бойынша құжатпен расталған тәуекелдер жоқ"]
    mr = [MISS[m][0] for m in missing] or ["существенных пробелов в данных не выявлено"]
    mk = [MISS[m][1] for m in missing] or ["деректерде елеулі олқылықтар анықталған жоқ"]
    qk = pick_questions(risk, flags, missing, pk, tags)
    qr = " ".join(f"{i+1}) {Q[k][0]}" for i, k in enumerate(qk))
    qkk = " ".join(f"{i+1}) {Q[k][1]}" for i, k in enumerate(qk))
    off = OFFICIAL["completed"] if risk == "not_applicable" else OFFICIAL["insufficient"] if risk == "insufficient_data" else OFFICIAL["default"]
    ru = (f"Подтверждено: {'; '.join(ver_ru)}. Не хватает: {'; '.join(mr)}. Вопросы продавцу: {qr} "
          f"Официальная проверка: {off[0]} {CLOSE[risk][0]}")
    kk = (f"Расталған: {'; '.join(ver_kk)}. Жетіспейді: {'; '.join(mk)}. Сатушыға сұрақтар: {qkk} "
          f"Ресми тексеру: {off[1]} {CLOSE[risk][1]}")
    return ru, kk


def build_record(fam, lid, variant):
    lang, text, quotes = variant[0], variant[1], variant[2]
    ov = variant[3] if len(variant) > 3 else {}
    g = {**fam, **ov}
    date, cid, ms, flags, risk = g["date"], g["cid"], g["ms"], list(g["flags"]), g["risk"]
    on = parse_date(date)
    row = row_on(REG, cid, on) if (ms == "matched" and cid) else None
    cstat = row.construction_status if row else "unknown"
    bstat = row.basis_status if row else "unknown"
    price, area, dist = g.get("price"), g.get("area"), g.get("dist")
    # ---- label-quality checks against registry / arithmetic (independent of the keyword engine) ----
    assert (ms == "matched") == bool(cid), (lid, "cid/ms")
    if cid: assert any(r.complex_id == cid for r in REG), (lid, "unknown cid")
    assert ("no_permit" in flags) == bool(row and bstat == "confirmed_absent" and cstat in ("building", "problem")), (lid, "no_permit vs registry")
    assert ("completed" in flags) == bool(row and cstat == "completed"), (lid, "completed vs registry")
    assert ("unknown_object" in flags) == (ms == "not_found"), (lid, "unknown_object vs ms")
    calc = None
    if g["pk"] == "full" and price and area and dist:
        med = median_for(PRICES, dist, on)
        if med:
            ppm = Fraction(price, area)
            anomaly = ppm < Fraction(3, 4) * Fraction(med).limit_denominator()
            if anomaly:
                calc = {"flag": "price_anomaly", "type": "calculation", "price_kzt": price, "area_m2": area,
                        "price_per_m2": round(price / area), "median_kzt_m2": med, "district_id": dist,
                        "month": date[:7]}
    assert ("price_anomaly" in flags) == bool(calc), (lid, "price_anomaly vs arithmetic", price, area, dist)
    if "developer_mismatch" in flags:
        assert row, (lid, "mismatch needs row")
        nm = [x for x in [row.developer, *row.developer_aliases] if x]
        q = quotes["developer_mismatch"]
        assert not any(name_key(q) in name_key(x) or name_key(x) in name_key(q) for x in nm), (lid, "alias, not mismatch")
    scope = "completed" if cstat == "completed" else ("pre_completion" if ms == "matched" and cstat in ("building", "problem") else "unknown")
    assert scope == g["scope"], (lid, "scope", scope, g["scope"])
    eng_risk, _ = decide(ms, cstat, bstat, set(flags))
    assert eng_risk == risk, (lid, "risk gold vs rules", eng_risk, risk, flags)
    assert all(f in FLAG_ORDER for f in flags)
    # ---- evidence ----
    ev = []
    for f in FLAG_ORDER:
        if f not in flags: continue
        if f in TEXT_FLAGS or f == "developer_mismatch":
            q = quotes[f]; s = text.find(q); assert s >= 0, (lid, f, q)
            ev.append({"flag": f, "type": "text", "quote": q, "start": s, "end": s + len(q)})
        if f in ("no_permit", "completed", "developer_mismatch"):
            fld, val = {"no_permit": ("basis_status", "confirmed_absent"), "completed": ("construction_status", "completed"),
                        "developer_mismatch": ("developer", row.developer if row else None)}[f]
            ev.append({"flag": f, "type": "registry", "complex_id": cid, "source_ref": row.source_ref,
                       "source_name": row.source_name, "source_url": row.source_url, "access_date": row.access_date,
                       "valid_from": row.valid_from.isoformat(), "valid_to": row.valid_to.isoformat() if row.valid_to else None,
                       "document_ref": row.document_ref, "field": fld, "value": val})
        if f == "unknown_object":
            ev.append({"flag": f, "type": "lookup", "keys": g["keys"], "match_status": "not_found",
                       "registry_date": "2026-11-28"})
        if f == "price_anomaly": ev.append(calc)
    for f in flags:
        assert f in {e["flag"] for e in ev}, (lid, "flag without evidence", f)
    adv_ru, adv_kk = advice(risk, flags, g.get("missing", []), {k: v for k, v in quotes.items() if k in TEXT_FLAGS},
                            g["pk"], g.get("tags", []), g.get("problem", False))
    return {
        "listing_id": lid, "source": "synthetic", "date": date, "text": text, "price_kzt": price, "area_m2": area,
        "address_raw": g.get("addr"), "district_id": dist,
        "matched_complex_id": cid, "match_status": ms, "match_confidence": g["conf"], "construction_scope": scope,
        "price_kind": g["pk"], "flags": [f for f in FLAG_ORDER if f in flags], "risk": risk, "evidence_spans": ev,
        "advice_ru": adv_ru, "advice_kk": adv_kk,
        "group_id": g["group"], "language": lang, "tags": list(g.get("tags", [])),
        "missing_info": list(g.get("missing", [])), "annotation_notes": g.get("notes", ""),
    }
