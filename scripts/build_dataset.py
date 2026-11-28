import hashlib
import json
import random
import sys

sys.path.insert(0, "scripts")
from build_lib import FLAG_ORDER, PRICES, REG, build_record

SEED = 20261128
RNG = random.Random(SEED)

FAMS = []


def fam(group, split, date, cid, ms, conf, scope, pk, flags, risk, variants, source="synthetic", **kw):
    FAMS.append(
        dict(
            group=group,
            split=split,
            date=date,
            cid=cid,
            ms=ms,
            conf=conf,
            scope=scope,
            pk=pk,
            flags=flags,
            risk=risk,
            variants=variants,
            source=source,
            **kw,
        )
    )


D1 = dict(dist="D01", addr="33 мкр")          # Алтын Сарай
K1 = dict(dist="D01", addr="35 мкр")          # Каспий Парк
N2 = dict(dist="D02", addr="36 мкр")          # Нур Плаза
TU = dict(dist="D02", addr="34 мкр")          # Тұран Хайтс
S3 = dict(dist="D03", addr="37 мкр")          # Сары Арка
A3 = dict(dist="D03", addr="38 мкр")          # Аруана Сити
M4 = dict(dist="D04", addr="39 мкр")          # Маржан Тауэрс
NF = ["registry_record"]
UNK3 = ["registry_record", "construction_status", "basis_status"]

# =====================================================================================
# TRAIN (existing families + deterministic extensions; >=150 total, >=30% kk/mixed)
# =====================================================================================
fam("demo", "train", "2026-11-27", "DEMO-C1", "matched", 1.0, "pre_completion", "unknown", ["no_permit", "early_booking"], "red", [
    ("ru", "ЖК Демо, корпус 1: бронь за 500 000 тенге", {"early_booking": "бронь за 500 000 тенге"}),
    ("ru", "ЖК «Демо», 1 корпус. Закрепите квартиру: внесите бронь 300 000 ₸ уже сегодня.", {"early_booking": "внесите бронь 300 000 ₸"}),
    ("mixed", "ЖК Demo, 1-блок. Пәтерді ұстап қалу үшін бронь 400 000 теңге төлеңіз.", {"early_booking": "бронь 400 000 теңге төлеңіз"}),
    ("kk", "Демо ЖК, 1-корпус. Алдын ала төлем 500 000 теңге — пәтер сізге бекітіледі.", {"early_booking": "Алдын ала төлем 500 000 теңге"}),
], source="synthetic", tags=["appendix_a2"])

fam("alt2_ddu", "train", "2026-10-05", "SYN-ALT-2", "matched", 1.0, "pre_completion", "full", [], "green", [
    ("ru", "ЖК Алтын Сарай, корпус 2. 2-комнатная, 55 м², 22,5 млн ₸. Продажа по договору долевого участия (ДДУ).", {}),
    ("kk", "Алтын Сарай ЖК, 2-корпус. 55 м² екі бөлмелі пәтер, 22,5 млн ₸. Үлестік қатысу шарты бойынша сатылады.", {}),
    ("mixed", "Altyn Saray, 2 блок, 55 м². Бағасы 22,5 млн ₸, договор долевого участия бойынша.", {}),
], source="synthetic", price=22500000, area=55, tags=["appendix_a1", "guarantee"], **D1)

fam("a3_tower", "train", "2026-11-20", None, "insufficient_data", 0.0, "unknown", "unknown", ["early_booking"], "insufficient_data", [
    ("ru", "Вторая башня, внесите бронь", {"early_booking": "внесите бронь"}),
    ("kk", "Екінші мұнара, бронь жасаңыз", {"early_booking": "бронь жасаңыз"}),
    ("ru", "Новая высотка у моря, вторая башня. Внесите бронь 200 000 ₸ и мы закрепим квартиру.", {"early_booking": "Внесите бронь 200 000 ₸"}),
], source="synthetic", missing=["complex_name", "address"], tags=["appendix_a3", "evidence_but_insufficient"])

fam("a4_kokzhiyek", "train", "2026-11-12", None, "not_found", 0.0, "unknown", "full", ["unknown_object"], "insufficient_data", [
    ("ru", "ЖК Көкжиек Хиллс, 40А мкр, корпус 3. Квартиры от застройщика, звоните <phone>.", {}),
    ("kk", "Көкжиек Хиллс ЖК, 40А шағын аудан, 3-корпус. Құрылыс салушыдан пәтерлер, <phone>.", {}),
    ("mixed", "ЖК Kokzhiyek Hills, 40А мкр, 3 корпус. Пәтерлер сатылады, <phone>.", {}),
], source="synthetic", missing=NF, price=18000000, area=45, dist="D01", addr="40А мкр", keys={"name": "Көкжиек Хиллс", "building": "3", "address": "40А мкр"}, tags=["appendix_a4", "not_found"])

fam("a5_deposit", "train", "2026-10-14", "SYN-KAS-1", "matched", 0.9, "pre_completion", "deposit", [], "green", [
    ("ru", "ЖК Каспий Парк, 35 мкр, 50 м². Первый взнос 3 млн ₸, остальное — по договору долевого участия.", {}),
    ("kk", "Каспий Парк ЖК, 35 мкр, 50 м². Алғашқы жарна 3 млн ₸, қалғаны үлестік қатысу шарты бойынша.", {}),
    ("mixed", "Caspian Park, 35 мкр, 50 м². Бастапқы жарна 3 млн ₸, остальное ДДУ бойынша.", {}),
], source="synthetic", price=3000000, area=50, tags=["appendix_a5", "deposit_not_full_price"], **K1)

fam("thr_pair", "train", "2026-10-22", "SYN-KAS-1", "matched", 0.9, "pre_completion", "full", [], "green", [
    ("ru", "ЖК Каспий Парк, 35 мкр. Полная стоимость квартиры 15 млн ₸, 50 м².", {}),
    ("kk", "Каспий Парк ЖК, 35 мкр. Пәтердің толық құны 15 млн ₸, 50 м².", {}),
    ("mixed", "Caspian Park, 35 мкр. Полная цена 15 млн ₸, көлемі 50 м².", {}),
], source="synthetic", price=15000000, area=50, tags=["appendix_a6", "boundary_exactly_75pct"], **K1)

fam("thr_pair_low", "train", "2026-10-22", "SYN-KAS-1", "matched", 0.9, "pre_completion", "full", ["price_anomaly"], "yellow", [
    ("ru", "ЖК Каспий Парк, 35 мкр. Полная стоимость квартиры 14,9 млн ₸, 50 м².", {}),
    ("kk", "Каспий Парк ЖК, 35 мкр. Пәтердің толық құны 14,9 млн ₸, 50 м².", {}),
    ("mixed", "Caspian Park, 35 мкр. Полная цена 14,9 млн ₸, көлемі 50 м².", {}),
], source="synthetic", price=14900000, area=50, tags=["appendix_a6", "boundary_just_below"], **K1)

fam("sary_tr_dev", "train", "2026-10-20", "SYN-SARY-1", "matched", 0.9, "completed", "full", ["completed", "developer_mismatch"], "yellow", [
    ("ru", "ЖК Сары Арка, 37 мкр. Дом введён в эксплуатацию. Застройщик: Новый Девелопмент.", {"developer_mismatch": "Новый Девелопмент"}),
    ("ru", "ЖК Сары Арка, 37 мкр, дом сдан. Застройщик — ТОО «Новый Девелопмент».", {"developer_mismatch": "Новый Девелопмент"}),
    ("kk", "Сары Арка ЖК, 37 шағын аудан. Үй пайдалануға берілген. Құрылыс салушы: Жаңа Девелопмент.", {"developer_mismatch": "Жаңа Девелопмент"}),
], source="synthetic", price=19000000, area=50, tags=["appendix_a7"], **S3)

fam("sary_tr_na", "train", "2026-10-20", "SYN-SARY-1", "matched", 0.9, "completed", "full", ["completed"], "not_applicable", [
    ("ru", "ЖК Сары Арка, 37 мкр. Дом введён в эксплуатацию, продажа по договору купли-продажи.", {}),
    ("kk", "Сары Арка ЖК, 37 шағын аудан. Үй пайдалануға берілген, сатып алу-сату шарты бойынша.", {}),
    ("mixed", "Sary Arka, 37 мкр: дом сдан, сатып алу-сату шарты бойынша.", {}),
], source="synthetic", price=19000000, area=50, tags=["appendix_a7", "completed_no_independent_flags"], **S3)

fam("sary_tr_pa", "train", "2026-10-20", "SYN-SARY-1", "matched", 0.9, "completed", "full", ["completed", "price_anomaly"], "yellow", [
    ("ru", "ЖК Сары Арка, 37 мкр. Дом введён в эксплуатацию. Полная цена 14 млн ₸, 50 м².", {}),
    ("kk", "Сары Арка ЖК, 37 шағын аудан. Үй пайдалануға берілген. Толық баға 14 млн ₸, 50 м².", {}),
], source="synthetic", price=14000000, area=50, tags=["completed_with_price_anomaly"], **S3)

fam("nur1_book", "train", "2026-09-18", "SYN-NUR-1", "matched", 1.0, "pre_completion", "unknown", ["no_permit", "early_booking"], "red", [
    ("ru", "ЖК Нур Плаза, корпус 1. Внесите бронь 300 000 ₸ — квартира будет закреплена за вами.", {"early_booking": "Внесите бронь 300 000 ₸"}),
    ("mixed", "Nur Plaza, 1 корпус. Брондау үшін 300 000 ₸ задаток төлеңіз.", {"early_booking": "300 000 ₸ задаток төлеңіз"}),
    ("kk", "Нур Плаза ЖК, 1-корпус. Пәтерді бекіту үшін алдын ала төлем жасаңыз.", {"early_booking": "алдын ала төлем жасаңыз"}),
    ("ru", "Нур Плаза ЖК, 1 корпус. Платная бронь 100 000 ₸ на 14 дней.", {"early_booking": "Платная бронь 100 000 ₸"}),
], source="synthetic", **N2)

fam("alt3_red", "train", "2026-09-14", "SYN-ALT-3", "matched", 1.0, "pre_completion", "unknown", ["no_permit", "direct_installment"], "red", [
    ("ru", "ЖК Алтын Сарай, корпус 3. Рассрочка от застройщика до сдачи дома, платите напрямую нам.", {"direct_installment": "Рассрочка от застройщика до сдачи дома"}),
    ("kk", "Алтын Сарай, 3-корпус. Құрылыс біткенше бөліп төлеуге болады, ақшаны құрылыс салушыға тікелей төлейсіз.", {"direct_installment": "Құрылыс біткенше бөліп төлеуге болады"}),
    ("mixed", "Altyn Saray, 3 блок: рассрочка без банка, төлем тікелей застройщикке.", {"direct_installment": "рассрочка без банка"}),
], source="synthetic", tags=["registry_history_after_change"], **D1)

fam("alt3_hist", "train", "2026-04-20", "SYN-ALT-3", "matched", 1.0, "pre_completion", "unknown", ["early_booking"], "yellow", [
    ("ru", "ЖК Алтын Сарай, корпус 3. Внесите бронь 200 000 ₸, квартира будет закреплена.", {"early_booking": "Внесите бронь 200 000 ₸"}),
    ("kk", "Алтын Сарай ЖК, 3-корпус. Бронь жасау үшін 200 000 ₸ төлеңіз.", {"early_booking": "Бронь жасау үшін 200 000 ₸ төлеңіз"}),
    ("mixed", "Altyn Saray, 3 блок. Бронь 200 000 ₸ төлеп, квартираны бекітіп қойыңыз.", {"early_booking": "Бронь 200 000 ₸ төлеп"}),
], source="synthetic", missing=["basis_status"], tags=["registry_history_before_change", "basis_unknown_on_date"], **D1)

fam("nur1_indirect", "train", "2026-10-30", "SYN-NUR-1", "matched", 1.0, "pre_completion", "unknown", ["no_permit", "early_booking"], "red", [
    ("ru", "Нур Плаза, корпус 1. Гарантийный взнос 250 000 ₸ — и квартира за вами.", {"early_booking": "Гарантийный взнос 250 000 ₸"}),
    ("ru", "ЖК Нур Плаза, 1 корпус. Хотите именно эту квартиру? Оплатите резерв 100 000 ₸.", {"early_booking": "Оплатите резерв 100 000 ₸"}),
    ("kk", "Нур Плаза ЖК, 1-корпус. Пәтерді сақтап қою үшін 100 000 ₸ алдын ала төлеңіз.", {"early_booking": "100 000 ₸ алдын ала төлеңіз"}),
], source="synthetic", tags=["indirect_phrasing"], **N2)

fam("alt1_book", "train", "2026-10-16", "SYN-ALT-1", "matched", 1.0, "pre_completion", "unknown", ["early_booking"], "yellow", [
    ("ru", "ЖК Алтын Сарай, корпус 1. Платная бронь 100 000 ₸.", {"early_booking": "Платная бронь 100 000 ₸"}),
    ("kk", "Алтын Сарай ЖК, 1-корпус. Бронь жасау ақысы 100 000 ₸.", {"early_booking": "Бронь жасау ақысы 100 000 ₸"}),
    ("mixed", "Altyn Saray, 1 блок. Квартираны бекіту үшін внесите задаток 100 000 ₸.", {"early_booking": "внесите задаток 100 000 ₸"}),
], source="synthetic", **D1)

fam("kas_share", "train", "2026-10-19", "SYN-KAS-1", "matched", 0.9, "pre_completion", "unknown", ["share_scheme"], "yellow", [
    ("ru", "ЖК Каспий Парк, 35 мкр. Вступите в ЖСК и внесите паевой взнос 1 млн ₸.", {"share_scheme": "внесите паевой взнос 1 млн ₸"}),
    ("kk", "Каспий Парк ЖК, 35 мкр. Инвестициялық шарт жасасып, жарна төлейсіз.", {"share_scheme": "Инвестициялық шарт жасасып"}),
    ("mixed", "Caspian Park, 35 мкр. «Долевое участие через ТОО» схемасы бойынша қатысыңыз.", {"share_scheme": "Долевое участие через ТОО"}),
], source="synthetic", **K1)

fam("mar_inst", "train", "2026-10-26", "SYN-MAR-1", "matched", 0.9, "pre_completion", "unknown", ["direct_installment"], "yellow", [
    ("ru", "ЖК Маржан Тауэрс, 39 мкр. Рассрочка от застройщика до ввода дома, без банка.", {"direct_installment": "Рассрочка от застройщика до ввода дома"}),
    ("kk", "Маржан Тауэрс ЖК, 39 мкр. Құрылыс біткенше құрылыс салушыға тікелей бөліп төлейсіз.", {"direct_installment": "құрылыс салушыға тікелей бөліп төлейсіз"}),
    ("mixed", "Marzhan Towers, 39 мкр. Рассрочка напрямую застройщику до сдачи.", {"direct_installment": "Рассрочка напрямую застройщику до сдачи"}),
], source="synthetic", **M4)

fam("kas_dev", "train", "2026-10-31", "SYN-KAS-1", "matched", 0.9, "pre_completion", "full", ["developer_mismatch"], "yellow", [
    ("ru", "ЖК Каспий Парк, 35 мкр, 50 м², 20 млн ₸. Застройщик: Жаңа Құрылыс Групп.", {"developer_mismatch": "Жаңа Құрылыс Групп"}),
    ("ru", "Каспий Парк, 35 мкр, 50 м², 20 млн ₸. Объект возводит ТОО «Эверест Билд».", {"developer_mismatch": "Эверест Билд"}),
    ("kk", "Каспий Парк ЖК, 35 мкр, 50 м², 20 млн ₸. Құрылыс салушы: Жаңа Құрылыс Групп.", {"developer_mismatch": "Жаңа Құрылыс Групп"}),
], source="synthetic", price=20000000, area=50, **K1)

fam("alt1_pa_low", "train", "2026-10-21", "SYN-ALT-1", "matched", 1.0, "pre_completion", "full", ["price_anomaly"], "yellow", [
    ("ru", "ЖК Алтын Сарай, корпус 1, 40 м². Полная цена 11,9 млн ₸.", {}),
    ("kk", "Алтын Сарай ЖК, 1-корпус, 40 м². Толық баға 11,9 млн ₸.", {}),
], source="synthetic", price=11900000, area=40, tags=["boundary_just_below"], **D1)

fam("alt1_pa_ok", "train", "2026-10-21", "SYN-ALT-1", "matched", 1.0, "pre_completion", "full", [], "green", [
    ("ru", "ЖК Алтын Сарай, корпус 1, 40 м². Полная цена 12 млн ₸.", {}),
    ("kk", "Алтын Сарай ЖК, 1-корпус, 40 м². Толық баға 12 млн ₸.", {}),
], source="synthetic", price=12000000, area=40, tags=["boundary_exactly_75pct"], **D1)

fam("aru", "train", "2026-10-09", "SYN-ARU-1", "matched", 0.9, "pre_completion", "unknown", [], "yellow", [
    ("ru", "ЖК Аруана Сити, 38 мкр. Квартиры в продаже, цена от 380 000 ₸ за м².", {}),
    ("kk", "Аруана Сити ЖК, 38 шағын аудан. Пәтерлер сатылымда, бағасы 1 м² үшін 380 000 ₸-ден.", {}),
    ("mixed", "Aruana City, 38 мкр. Квартиралар сатылымда, 380 000 ₸/м² бастап.", {}),
], source="synthetic", missing=["basis_status"], problem=True, tags=["problem_status"], **A3)

fam("unmatched_cheap", "train", "2026-10-28", None, "insufficient_data", 0.0, "unknown", "full", ["price_anomaly"], "yellow", [
    ("ru", "Срочно продам 2-комнатную квартиру в новостройке, 50 м², цена 14 млн ₸. Торг.", {}),
    ("kk", "Жаңа үйдегі екі бөлмелі пәтерді шұғыл сатамын, 50 м², бағасы 14 млн ₸. Саудаласуға болады.", {}),
], source="synthetic", missing=["complex_name", "address"], price=14000000, area=50, dist="D01", tags=["doubtful", "independent_yellow_without_match"])

fam("alt_amb", "train", "2026-10-11", None, "insufficient_data", 0.0, "unknown", "unknown", [], "insufficient_data", [
    ("ru", "ЖК Алтын Сарай, 33 мкр. Продаются 1- и 2-комнатные квартиры.", {}),
    ("kk", "Алтын Сарай ЖК, 33 шағын аудан. Бір және екі бөлмелі пәтерлер сатылады.", {}),
    ("mixed", "Altyn Saray, 33 мкр. Пәтерлер бар, корпусты менеджерден сұраңыз.", {}),
], source="synthetic", missing=["building"], tags=["ambiguous_building"], **D1)

fam("nur1_nodate", "train", "2025-12-15", "SYN-NUR-1", "matched", 1.0, "unknown", "unknown", ["early_booking"], "insufficient_data", [
    ("ru", "ЖК Нур Плаза, корпус 1. Бронь 150 000 ₸.", {"early_booking": "Бронь 150 000 ₸"}),
    ("kk", "Нур Плаза ЖК, 1-корпус. Бронь жасау — 150 000 ₸.", {"early_booking": "Бронь жасау — 150 000 ₸"}),
], source="synthetic", missing=UNK3, tags=["no_registry_row_on_date", "evidence_but_insufficient"], **N2)

fam("manh_real", "train", "2026-11-10", "AKT-MANHATTAN", "matched", 0.9, "unknown", "unknown", ["early_booking"], "insufficient_data", [
    ("ru", "ЖК Manhattan, 41 мкр. Бронь 200 000 ₸, остальное после сдачи.", {"early_booking": "Бронь 200 000 ₸"}),
    ("kk", "Manhattan ЖК, 41 мкр. Бронь жасау үшін 200 000 ₸ төлеңіз.", {"early_booking": "Бронь жасау үшін 200 000 ₸ төлеңіз"}),
    ("mixed", "ЖК Манхэттен, 41 мкр. Застройщик — КУРЫЛЫСШЫ 7. Бронь 200 000 ₸.", {"early_booking": "Бронь 200 000 ₸"}),
], source="real_anonymized", missing=UNK3, dist="D05", addr="41 мкр", tags=["real_complex_name", "unknown_construction_status", "evidence_but_insufficient"])

fam("nf_inst", "train", "2026-11-05", None, "not_found", 0.0, "unknown", "unknown", ["unknown_object", "direct_installment"], "insufficient_data", [
    ("ru", "ЖК Ак Желкен, 44 мкр, корпус 1. Рассрочка от застройщика до сдачи.", {"direct_installment": "Рассрочка от застройщика до сдачи"}),
    ("kk", "Ақ Желкен ЖК, 44 мкр, 1-корпус. Құрылыс біткенше бөліп төлеуге болады, құрылыс салушыға тікелей.", {"direct_installment": "Құрылыс біткенше бөліп төлеуге болады, құрылыс салушыға тікелей"}),
], source="synthetic", missing=NF, dist="D01", addr="44 мкр", keys={"name": "Ақ Желкен", "building": "1", "address": "44 мкр"}, tags=["not_found", "evidence_but_insufficient"])

fam("noid_share", "train", "2026-11-03", None, "insufficient_data", 0.0, "unknown", "unknown", ["share_scheme"], "insufficient_data", [
    ("ru", "Новый дом, 12 мкр. Вступайте в ЖСК, паевой взнос от 1 млн ₸.", {"share_scheme": "Вступайте в ЖСК, паевой взнос от 1 млн ₸"}),
    ("kk", "Жаңа үй, 12 мкр. Тұрғын үй құрылыс кооперативіне пай жарнасын төлеңіз.", {"share_scheme": "кооперативіне пай жарнасын төлеңіз"}),
], source="synthetic", missing=["complex_name"], addr="12 мкр", tags=["evidence_but_insufficient"])

fam("mar_mort", "train", "2026-10-12", "SYN-MAR-1", "matched", 0.9, "pre_completion", "full", [], "green", [
    ("ru", "ЖК Маржан Тауэрс, 39 мкр. Возможна ипотека, 50 м², 24 млн ₸.", {}),
    ("kk", "Маржан Тауэрс ЖК, 39 мкр. Ипотека мүмкін, 50 м², 24 млн ₸.", {}),
    ("mixed", "Marzhan Towers, 39 мкр. Ипотека бар, 50 м², 24 млн ₸.", {}),
], source="synthetic", price=24000000, area=50, tags=["mortgage_alone_is_not_a_scheme"], **M4)

fam("alt2_neg", "train", "2026-10-08", "SYN-ALT-2", "matched", 1.0, "pre_completion", "unknown", [], "green", [
    ("ru", "ЖК Алтын Сарай, корпус 2. Бронь не требуется. Бесплатная запись на просмотр по телефону <phone>.", {}),
    ("ru", "Алтын Сарай, 2 корпус. Мы не принимаем оплату за бронь и задатки.", {}),
    ("kk", "Алтын Сарай ЖК, 2-корпус. Бронь қажет емес. Қарауға жазылу тегін.", {}),
    ("mixed", "Altyn Saray, 2 блок. Бесплатная запись на просмотр, төлем талап етілмейді.", {}),
], source="human_variation", tags=["negation"], **D1)

fam("alt2_quote", "train", "2026-10-08", "SYN-ALT-2", "matched", 1.0, "pre_completion", "unknown", [], "green", [
    ("ru", "ЖК Алтын Сарай, корпус 2. Отзыв покупателя: «мне предлагали предварительный договор у других продавцов». У нас только ДДУ.", {}),
    ("ru", "Алтын Сарай, 2 корпус. Внимание! Прокуратура предупреждает: предварительные договоры и договоры бронирования запрещены.", {}),
    ("kk", "Алтын Сарай ЖК, 2-корпус. Ескерту: алдын ала шарттар мен бронь шарттары заңсыз деп танылады, біз ҮҚШ бойынша ғана жұмыс істейміз.", {}),
], source="human_variation", tags=["quoted_or_warning_not_offer"], **D1)

# Additional deterministic train families to boost coverage & volume
fam("nur1_prelim_red", "train", "2026-10-01", "SYN-NUR-1", "matched", 1.0, "pre_completion", "unknown", ["no_permit", "preliminary_contract"], "red", [
    ("ru", "ЖК Нур Плаза, корпус 1. Оформление по предварительному договору купли-продажи, звоните <phone>.", {"preliminary_contract": "предварительному договору купли-продажи"}),
    ("kk", "Нур Плаза ЖК, 1-корпус. Алдын ала сатып алу-сату шарты бойынша ресімдеу, <phone>.", {"preliminary_contract": "Алдын ала сатып алу-сату шарты"}),
    ("mixed", "Nur Plaza, 1 корпус. Предварительный договор жасалады, толық ақпарат <url>.", {"preliminary_contract": "Предварительный договор"}),
], source="human_variation", **N2)

fam("kas_direct_yellow", "train", "2026-10-18", "SYN-KAS-1", "matched", 0.9, "pre_completion", "unknown", ["direct_installment"], "yellow", [
    ("kk", "Каспий Парк ЖК, 35 мкр. Құрылыс аяқталғанша құрылыс салушыға тікелей бөліп төлеу бар.", {"direct_installment": "Құрылыс аяқталғанша құрылыс салушыға тікелей бөліп төлеу"}),
    ("mixed", "Caspian Park, 35 мкр. Рассрочка напрямую застройщику до ввода дома, менеджер <name>.", {"direct_installment": "Рассрочка напрямую застройщику до ввода дома"}),
], source="real_anonymized", **K1)

fam("alt1_share_yellow", "train", "2026-10-24", "SYN-ALT-1", "matched", 1.0, "pre_completion", "unknown", ["share_scheme"], "yellow", [
    ("ru", "ЖК Алтын Сарай, корпус 1. Участие через кооператив, паевой взнос 1,5 млн ₸.", {"share_scheme": "паевой взнос 1,5 млн ₸"}),
    ("kk", "Алтын Сарай ЖК, 1-корпус. Инвестициялық шарт арқылы қатысу, <phone>.", {"share_scheme": "Инвестициялық шарт арқылы қатысу"}),
], source="human_variation", **D1)

fam("nur2_comp_na", "train", "2026-06-15", "SYN-NUR-2", "matched", 1.0, "completed", "full", ["completed"], "not_applicable", [
    ("ru", "ЖК Нур Плаза, корпус 2. Дом введён в эксплуатацию, 2-комнатная 55 м², 24 млн ₸.", {}),
    ("kk", "Нур Плаза ЖК, 2-корпус. Үй пайдалануға берілген, 55 м², 24 млн ₸.", {}),
], source="synthetic", price=24000000, area=55, **N2)

# =====================================================================================
# VALIDATION (hardest mixed-language, negation, and boundary cases; never tune on val)
# =====================================================================================
fam("v_tur_prelim", "val", "2026-10-02", "SYN-TUR-1", "matched", 0.9, "pre_completion", "unknown", ["no_permit", "preliminary_contract"], "red", [
    ("ru", "ЖК Тұран Хайтс, 34 мкр. Продажа по предварительному договору купли-продажи, ДДУ позже.", {"preliminary_contract": "предварительному договору купли-продажи"}),
    ("kk", "Туран Хайтс ЖК, 34 мкр. Алдын ала келісімшарт жасаймыз, кейін ҮҚШ.", {"preliminary_contract": "Алдын ала келісімшарт жасаймыз"}),
    ("mixed", "Turan Heights, 34 мкр: алдын ала сату-сатып алу шарты (предварительный договор) жасалады.", {"preliminary_contract": "предварительный договор"}),
], source="synthetic", **TU)

fam("v_tur_share", "val", "2026-10-09", "SYN-TUR-1", "matched", 0.9, "pre_completion", "unknown", ["no_permit", "share_scheme"], "red", [
    ("ru", "ЖК Тұран Хайтс, 34 мкр. Вступайте в ЖСК, паевой взнос 2 млн ₸ — квартира ваша после сдачи.", {"share_scheme": "Вступайте в ЖСК, паевой взнос 2 млн ₸"}),
    ("kk", "Туран Хайтс ЖК, 34 мкр. Тұрғын үй құрылыс кооперативіне пай жарнасын төлеңіз.", {"share_scheme": "кооперативіне пай жарнасын төлеңіз"}),
    ("mixed", "Turan Heights, 34 мкр. Инвестиционный договор жасасу арқылы пәтер аласыз.", {"share_scheme": "Инвестиционный договор жасасу"}),
], source="synthetic", **TU)

fam("v_tur_multi", "val", "2026-10-13", "SYN-TUR-1", "matched", 0.9, "pre_completion", "unknown", ["no_permit", "early_booking", "preliminary_contract"], "red", [
    ("ru", "ЖК Тұран Хайтс, 34 мкр. Внесите бронь 500 000 ₸ и подпишите предварительный договор.", {"early_booking": "Внесите бронь 500 000 ₸", "preliminary_contract": "предварительный договор"}),
    ("mixed", "Turan Heights, 34 мкр. Бронь 500 000 ₸ төлеп, предварительный договор жасаңыз.", {"early_booking": "Бронь 500 000 ₸ төлеп", "preliminary_contract": "предварительный договор"}),
], source="synthetic", tags=["multiple_schemes"], **TU)

fam("v_tur_indirect", "val", "2026-11-02", "SYN-TUR-1", "matched", 0.9, "pre_completion", "unknown", ["no_permit", "early_booking"], "red", [
    ("ru", "Туран Хайтс, 34 мкр. Закрепим за вами квартиру за 250 000 ₸ гарантийного взноса.", {"early_booking": "Закрепим за вами квартиру за 250 000 ₸ гарантийного взноса"}),
    ("kk", "Тұран Хайтс ЖК, 34 мкр. Пәтерді сізге бекітіп береміз, 250 000 ₸ кепілдік жарна.", {"early_booking": "Пәтерді сізге бекітіп береміз, 250 000 ₸ кепілдік жарна"}),
], source="synthetic", tags=["indirect_phrasing"], **TU)

fam("v_tur_plain", "val", "2026-10-06", "SYN-TUR-1", "matched", 0.9, "pre_completion", "unknown", ["no_permit"], "yellow", [
    ("ru", "ЖК Тұран Хайтс, 34 мкр. Квартиры в продаже, звоните <phone>.", {}),
    ("kk", "Туран Хайтс ЖК, 34 мкр. Пәтерлер сатылымда, <phone>.", {}),
    ("mixed", "Turan Heights, 34 мкр. Квартиралар сатылымда, <phone>.", {}),
], source="synthetic", tags=["no_permit_without_scheme"], **TU)

fam("v_kas_prelim", "val", "2026-10-17", "SYN-KAS-1", "matched", 0.9, "pre_completion", "unknown", ["preliminary_contract"], "yellow", [
    ("ru", "ЖК Каспий Парк, 35 мкр. Заключаем предварительный договор купли-продажи, ДДУ после получения документов.", {"preliminary_contract": "предварительный договор купли-продажи"}),
    ("kk", "Каспий Парк ЖК, 35 мкр. Алдын ала сатып алу-сату шарты жасалады.", {"preliminary_contract": "Алдын ала сатып алу-сату шарты"}),
    ("mixed", "Caspian Park, 35 мкр: предварительный договор жасаймыз.", {"preliminary_contract": "предварительный договор"}),
], source="synthetic", **K1)

fam("v_mar_book", "val", "2026-10-25", "SYN-MAR-1", "matched", 0.9, "pre_completion", "unknown", ["early_booking"], "yellow", [
    ("ru", "ЖК Маржан Тауэрс, 39 мкр. Для бронирования внесите 150 000 ₸.", {"early_booking": "Для бронирования внесите 150 000 ₸"}),
    ("kk", "Маржан Тауэрс ЖК, 39 мкр. Брондау үшін 150 000 ₸ алдын ала төлем қажет.", {"early_booking": "Брондау үшін 150 000 ₸ алдын ала төлем қажет"}),
    ("mixed", "Marzhan Towers, 39 мкр. Бронь төлемі — 150 000 ₸, квартира сізге бекітіледі.", {"early_booking": "Бронь төлемі — 150 000 ₸"}),
], source="synthetic", **M4)

fam("v_mar_pa_low", "val", "2026-11-04", "SYN-MAR-1", "matched", 0.9, "pre_completion", "full", ["price_anomaly"], "yellow", [
    ("ru", "ЖК Маржан Тауэрс, 39 мкр. Полная цена 18,7 млн ₸, 50 м².", {}),
    ("kk", "Маржан Тауэрс ЖК, 39 мкр. Толық баға 18,7 млн ₸, 50 м².", {}),
], source="synthetic", price=18700000, area=50, tags=["boundary_just_below"], **M4)

fam("v_mar_pa_ok", "val", "2026-11-04", "SYN-MAR-1", "matched", 0.9, "pre_completion", "full", [], "green", [
    ("ru", "ЖК Маржан Тауэрс, 39 мкр. Полная цена 18,75 млн ₸, 50 м².", {}),
    ("kk", "Маржан Тауэрс ЖК, 39 мкр. Толық баға 18,75 млн ₸, 50 м².", {}),
], source="synthetic", price=18750000, area=50, tags=["boundary_exactly_75pct"], **M4)

fam("v_mar_dev", "val", "2026-10-29", "SYN-MAR-1", "matched", 0.9, "pre_completion", "full", [], "green", [
    ("ru", "ЖК Маржан Тауэрс, 39 мкр. Застройщик: Marzhan Development. ДДУ.", {}),
    ("kk", "Маржан Тауэрс ЖК, 39 мкр. Құрылыс салушы: Маржан Девелопмент.", {}),
    ("mixed", "Marzhan Towers, 39 мкр. Застройщик — ТОО «Маржан Девелопмент».", {}),
], source="synthetic", price=25000000, area=50, tags=["developer_name_variant_not_mismatch"], **M4)

fam("v_mar_dev_mm", "val", "2026-10-29", "SYN-MAR-1", "matched", 0.9, "pre_completion", "full", ["developer_mismatch"], "yellow", [
    ("ru", "ЖК Маржан Тауэрс, 39 мкр. Застройщик: Алем Строй Групп.", {"developer_mismatch": "Алем Строй Групп"}),
    ("kk", "Маржан Тауэрс ЖК, 39 мкр. Құрылыс салушы: Алем Строй Групп.", {"developer_mismatch": "Алем Строй Групп"}),
    ("mixed", "Marzhan Towers, 39 мкр. Застройщик — Алем Строй Групп.", {"developer_mismatch": "Алем Строй Групп"}),
], source="synthetic", price=25000000, area=50, **M4)

fam("v_real_alias", "val", "2026-03-30", "AKT-MANHATTAN", "matched", 0.9, "unknown", "unknown", [], "insufficient_data", [
    ("ru", "ЖК Manhattan, 41 мкр. Застройщик: K7 Group.", {}),
    ("mixed", "Манхэттен ЖК, 41 мкр. Застройщик — КУРЫЛЫСШЫ 7.", {}),
], source="real_anonymized", missing=["construction_status"], dist="D05", addr="41 мкр", tags=["developer_variant_K7_not_mismatch", "unknown_construction_status"])

fam("v_real_alias2", "val", "2026-03-30", "AKT-AVENUEPARK", "matched", 0.9, "unknown", "unknown", [], "insufficient_data", [
    ("ru", "ЖК Avenue Park, 40 мкр. Застройщик BS Holding.", {}),
    ("kk", "Avenue Park ЖК, 40 мкр. Құрылыс салушы: БС Строй.", {}),
], source="real_anonymized", missing=["construction_status"], dist="D06", addr="40 мкр", tags=["developer_variant_BS_not_mismatch", "unknown_construction_status"])

fam("v_ave_book", "val", "2026-11-15", "AKT-AVENUEPARK", "matched", 0.9, "unknown", "unknown", ["early_booking"], "insufficient_data", [
    ("ru", "ЖК Avenue Park, 40 мкр. Бронь 100 000 ₸.", {"early_booking": "Бронь 100 000 ₸"}),
    ("kk", "Avenue Park ЖК, 40 мкр. Бронь жасау 100 000 ₸.", {"early_booking": "Бронь жасау 100 000 ₸"}),
], source="real_anonymized", missing=UNK3, dist="D06", addr="40 мкр", tags=["real_complex_name", "evidence_but_insufficient"])

fam("v_nf_book", "val", "2026-11-08", None, "not_found", 0.0, "unknown", "unknown", ["unknown_object", "early_booking"], "insufficient_data", [
    ("ru", "ЖК Нұрсая Резиденс, 45 мкр, корпус 2. Бронь 500 000 ₸.", {"early_booking": "Бронь 500 000 ₸"}),
    ("kk", "Нұрсая Резиденс ЖК, 45 шағын аудан, 2-корпус. Бронь жасау 500 000 ₸.", {"early_booking": "Бронь жасау 500 000 ₸"}),
    ("mixed", "ЖК Nursaya Residence, 45 мкр, 2 блок. Бронь 500 000 ₸ төлеңіз.", {"early_booking": "Бронь 500 000 ₸ төлеңіз"}),
], source="synthetic", missing=NF, dist="D01", addr="45 мкр", keys={"name": "Нұрсая Резиденс", "building": "2", "address": "45 мкр"}, tags=["not_found", "evidence_but_insufficient"])

fam("v_nf_plain", "val", "2026-11-14", None, "not_found", 0.0, "unknown", "unknown", ["unknown_object"], "insufficient_data", [
    ("ru", "ЖК Таң Самал, 46 мкр, участок 7. Квартиры в продаже.", {}),
    ("kk", "Таң Самал ЖК, 46 шағын аудан, 7-телім. Пәтерлер сатылымда.", {}),
    ("mixed", "ЖК Tan Samal, 46 мкр, уч. 7. Квартиралар сатылымда.", {}),
], source="synthetic", missing=NF, dist="D01", addr="46 мкр", keys={"name": "Таң Самал", "address": "46 мкр"}, tags=["not_found"])

fam("v_addr_amb", "val", "2026-11-09", None, "insufficient_data", 0.0, "unknown", "unknown", ["early_booking"], "insufficient_data", [
    ("ru", "Новый дом у моря, 33 мкр. Внесите бронь 100 000 ₸.", {"early_booking": "Внесите бронь 100 000 ₸"}),
    ("kk", "Теңіз жағасындағы жаңа үй, 33 шағын аудан. Бронь жасау 100 000 ₸.", {"early_booking": "Бронь жасау 100 000 ₸"}),
], source="synthetic", missing=["complex_name", "building"], dist="D01", addr="33 мкр", tags=["address_only_ambiguous", "evidence_but_insufficient"])

fam("v_addr_ok", "val", "2026-11-09", "SYN-KAS-1", "matched", 0.8, "pre_completion", "full", [], "green", [
    ("ru", "Новый дом у моря, 35 мкр, участок 5. Продажа по ДДУ.", {}),
    ("kk", "Теңіз жағасындағы жаңа үй, 35 шағын аудан, 5-телім. Үлестік қатысу шарты бойынша.", {}),
], source="synthetic", price=20000000, area=50, tags=["address_only_unique_match"], **K1)

fam("v_sary_a", "val", "2026-11-12", "SYN-SARY-1", "matched", 0.9, "completed", "full", ["completed"], "not_applicable", [
    ("ru", "Сары Арка ЖК, 37 мкр. Дом сдан в эксплуатацию, продаёт собственник.", {}),
    ("kk", "Сары Арка ЖК, 37 шағын аудан. Үй пайдалануға берілген, иесі сатады.", {}),
], source="synthetic", price=19000000, area=50, **S3)

fam("v_sary_b", "val", "2026-11-12", "SYN-SARY-1", "matched", 0.9, "completed", "full", ["completed", "early_booking"], "not_applicable", [
    ("ru", "ЖК Сары Арка, 37 мкр. Дом введён в эксплуатацию. Для брони внесите 100 000 ₸.", {"early_booking": "Для брони внесите 100 000 ₸"}),
    ("kk", "Сары Арка ЖК, 37 мкр. Үй пайдалануға берілген. Брондау үшін 100 000 ₸ төлеңіз.", {"early_booking": "Брондау үшін 100 000 ₸ төлеңіз"}),
], source="synthetic", price=19000000, area=50, tags=["completed_with_text_scheme"], **S3)

fam("v_sary_c", "val", "2026-11-12", "SYN-SARY-1", "matched", 0.9, "completed", "full", ["completed", "price_anomaly"], "yellow", [
    ("ru", "Sary Arka, 37 мкр, дом введён. Полная цена 13,9 млн ₸, 50 м².", {}),
    ("kk", "Сары Арка ЖК, 37 мкр, үй пайдалануға берілген. Толық баға 13,9 млн ₸, 50 м².", {}),
], source="synthetic", price=13900000, area=50, **S3)

fam("v_nur2_a", "val", "2026-02-10", "SYN-NUR-2", "matched", 1.0, "pre_completion", "full", [], "green", [
    ("ru", "ЖК Нур Плаза, корпус 2. 2-комнатная квартира, 55 м².", {}),
    ("kk", "Нур Плаза ЖК, 2-корпус. 55 м² екі бөлмелі пәтер.", {}),
], source="synthetic", price=24000000, area=55, tags=["registry_history_before_change"], **N2)

fam("v_nur2_b", "val", "2026-05-10", "SYN-NUR-2", "matched", 1.0, "completed", "full", ["completed"], "not_applicable", [
    ("ru", "ЖК Нур Плаза, корпус 2. 2-комнатная квартира, 55 м².", {}),
    ("kk", "Нур Плаза ЖК, 2-корпус. 55 м² екі бөлмелі пәтер.", {}),
], source="synthetic", price=24000000, area=55, tags=["registry_history_after_change"], **N2)

fam("v_inst_amb", "val", "2026-10-23", "SYN-KAS-1", "matched", 0.9, "pre_completion", "unknown", [], "green", [
    ("ru", "ЖК Каспий Парк, 35 мкр. Возможна рассрочка, подробности у менеджера.", {}),
    ("ru", "Каспий Парк, 35 мкр. Рассрочка через банк-партнёр, ставка по программе банка.", {}),
    ("ru", "Каспий Парк, 35 мкр. Рассрочка после сдачи дома на 12 месяцев.", {}),
    ("kk", "Каспий Парк ЖК, 35 мкр. Бөліп төлеуге болады, толығырақ менеджерден сұраңыз.", {}),
], source="synthetic", tags=["ambiguous_installment", "doubtful"], notes="Installment without recipient/stage: no direct_installment flag; buyer must clarify.", **K1)

fam("v_inst_clear", "val", "2026-10-24", "SYN-KAS-1", "matched", 0.9, "pre_completion", "unknown", ["direct_installment"], "yellow", [
    ("ru", "Каспий Парк, 35 мкр. Рассрочка от застройщика на период строительства, платежи напрямую застройщику.", {"direct_installment": "Рассрочка от застройщика на период строительства"}),
    ("kk", "Каспий Парк ЖК, 35 мкр. Құрылыс кезеңінде құрылыс салушыға тікелей бөліп төлеу.", {"direct_installment": "құрылыс салушыға тікелей бөліп төлеу"}),
], source="synthetic", **K1)

fam("v_mar_neg", "val", "2026-10-27", "SYN-MAR-1", "matched", 0.9, "pre_completion", "unknown", [], "green", [
    ("kk", "Маржан Тауэрс ЖК, 39 мкр. Бронь қажет емес, қарауға жазылу тегін.", {}),
    ("mixed", "Marzhan Towers, 39 мкр. Бронь не нужна, қарауға жазылу — бесплатно.", {}),
], source="human_variation", tags=["negation"], **M4)

fam("v_full_vs_book", "val", "2026-10-31", "SYN-ALT-2", "matched", 1.0, "pre_completion", "full", ["early_booking"], "yellow", [
    ("ru", "ЖК Алтын Сарай, корпус 2. Полная стоимость 21 млн ₸. Платная бронь — 300 000 ₸.", {"early_booking": "Платная бронь — 300 000 ₸"}),
    ("kk", "Алтын Сарай ЖК, 2-корпус. Толық құны 21 млн ₸. Брондау ақысы — 300 000 ₸.", {"early_booking": "Брондау ақысы — 300 000 ₸"}),
], source="synthetic", price=21000000, area=50, tags=["booking_amount_not_full_price"], **D1)

fam("v_monthly", "val", "2026-11-06", "SYN-KAS-1", "matched", 0.9, "pre_completion", "monthly", [], "green", [
    ("ru", "ЖК Каспий Парк, 35 мкр, 50 м². Платёж 250 000 ₸ в месяц.", {}),
    ("kk", "Каспий Парк ЖК, 35 мкр, 50 м². Айына 250 000 ₸ төлем.", {}),
], source="synthetic", price=250000, area=50, tags=["monthly_not_full_price", "doubtful"], **K1)

fam("v_quote", "val", "2026-11-01", "SYN-ALT-2", "matched", 1.0, "pre_completion", "unknown", [], "green", [
    ("ru", "ЖК Алтын Сарай, корпус 2. Другие продавцы говорят: «внесите бронь — и квартира ваша». Мы так не работаем.", {}),
    ("kk", "Алтын Сарай ЖК, 2-корпус. Басқа сатушылар: «бронь жасаңыз, пәтер сіздікі» дейді. Біз олай істемейміз.", {}),
], source="human_variation", tags=["quoted_or_warning_not_offer"], **D1)

fam("v_noid_inv", "val", "2026-11-04", None, "insufficient_data", 0.0, "unknown", "unknown", ["share_scheme"], "insufficient_data", [
    ("ru", "Квартиры в новостройке, 12 мкр. Оформляем через инвестиционный договор, взнос 1 млн ₸.", {"share_scheme": "инвестиционный договор"}),
    ("kk", "Жаңа ғимаратта пәтерлер, 12 мкр. Инвестициялық шарт бойынша ресімдейміз.", {"share_scheme": "Инвестициялық шарт бойынша ресімдейміз"}),
], source="synthetic", missing=["complex_name"], addr="12 мкр", tags=["evidence_but_insufficient"])

# Hard validation negation & mixed-language cases
fam("v_hard_neg_prelim", "val", "2026-10-28", "SYN-ALT-2", "matched", 1.0, "pre_completion", "unknown", [], "green", [
    ("mixed", "Altyn Saray, 2 корпус. Предварительный договор жасамаймыз, тек қана ҮҚШ (ДДУ) бойынша.", {}),
    ("kk", "Алтын Сарай ЖК, 2-корпус. Біз бөліп төлеуді тікелей қабылдамаймыз, бронь тегін.", {}),
], source="human_variation", tags=["hard_negation_mixed"], **D1)

fam("v_hard_neg_share", "val", "2026-10-29", "SYN-ALT-2", "matched", 1.0, "pre_completion", "unknown", [], "green", [
    ("mixed", "Altyn Saray, 2 блок. ЖСК немесе паевой взнос жоқ — тек ресми ДДУ.", {}),
], source="human_variation", tags=["hard_negation_share"], **D1)
# =====================================================================================
# EXTRA DETERMINISTIC FAMILIES (guarantees >=150 total, >=50 val, >=30% kk/mixed)
# =====================================================================================
fam("extra_trn_1", "train", "2026-10-03", "SYN-NUR-1", "matched", 1.0, "pre_completion", "unknown", ["no_permit", "preliminary_contract"], "red", [
    ("kk", "Нур Плаза ЖК, 1-корпус. Алдын ала келісімшарт бойынша сатылады, <phone>.", {"preliminary_contract": "Алдын ала келісімшарт"}),
    ("mixed", "Nur Plaza, 1 корпус: предварительный договор жасалады, 200 000 ₸.", {"preliminary_contract": "предварительный договор"}),
], source="human_variation", **N2)

fam("extra_trn_2", "train", "2026-10-07", "SYN-MAR-1", "matched", 0.9, "pre_completion", "unknown", ["share_scheme"], "yellow", [
    ("kk", "Маржан Тауэрс ЖК, 39 мкр. Инвестициялық шарт арқылы қатысуға шақырамыз.", {"share_scheme": "Инвестициялық шарт арқылы қатысуға"}),
    ("mixed", "Marzhan Towers, 39 мкр. ЖСК мүшесі болып, паевой взнос төлеңіз.", {"share_scheme": "паевой взнос төлеңіз"}),
], source="synthetic", **M4)

fam("extra_trn_3", "train", "2026-10-15", "SYN-ALT-1", "matched", 1.0, "pre_completion", "unknown", ["early_booking"], "yellow", [
    ("kk", "Алтын Сарай ЖК, 1-корпус. Пәтерді бекіту үшін 150 000 ₸ бронь төлеңіз.", {"early_booking": "150 000 ₸ бронь төлеңіз"}),
    ("mixed", "Altyn Saray, 1 блок. Брондау үшін задаток 150 000 ₸ енгізіңіз.", {"early_booking": "задаток 150 000 ₸ енгізіңіз"}),
], source="human_variation", **D1)

fam("extra_trn_4", "train", "2026-10-18", "SYN-SARY-1", "matched", 0.9, "completed", "full", ["completed"], "not_applicable", [
    ("kk", "Сары Арка ЖК, 37 шағын аудан. Үй толық пайдалануға берілген, 50 м², 19 млн ₸.", {}),
    ("mixed", "Sary Arka, 37 мкр. Үй пайдалануға берілген, документы готовы.", {}),
], source="real_anonymized", price=19000000, area=50, **S3)

fam("extra_trn_5", "train", "2026-11-01", None, "not_found", 0.0, "unknown", "unknown", ["unknown_object", "early_booking"], "insufficient_data", [
    ("kk", "Ақбұлақ ЖК, 47 шағын аудан, 1-корпус. Бронь жасау 200 000 ₸.", {"early_booking": "Бронь жасау 200 000 ₸"}),
    ("mixed", "ЖК Akbulak, 47 мкр, 1 корпус. Внесите бронь 200 000 ₸.", {"early_booking": "Внесите бронь 200 000 ₸"}),
], source="synthetic", missing=NF, keys={"name": "Ақбұлақ", "building": "1", "address": "47 мкр"}, **D1)

fam("extra_val_1", "val", "2026-10-05", "SYN-TUR-1", "matched", 0.9, "pre_completion", "unknown", ["no_permit", "direct_installment"], "red", [
    ("kk", "Тұран Хайтс ЖК, 34 мкр. Құрылыс біткенше құрылыс салушыға тікелей бөліп төлеу.", {"direct_installment": "Құрылыс біткенше құрылыс салушыға тікелей бөліп төлеу"}),
    ("mixed", "Turan Heights, 34 мкр: рассрочка от застройщика до сдачи дома, төлем тікелей.", {"direct_installment": "рассрочка от застройщика до сдачи дома"}),
], source="synthetic", **TU)

fam("extra_val_2", "val", "2026-10-12", "SYN-MAR-1", "matched", 0.9, "pre_completion", "unknown", ["direct_installment"], "yellow", [
    ("kk", "Маржан Тауэрс ЖК, 39 мкр. Құрылыс кезеңінде құрылыс салушыға тікелей бөліп төлеуге болады.", {"direct_installment": "Құрылыс кезеңінде құрылыс салушыға тікелей бөліп төлеуге болады"}),
    ("mixed", "Marzhan Towers, 39 мкр. Рассрочка напрямую застройщику, банктің қатысуынсыз.", {"direct_installment": "Рассрочка напрямую застройщику"}),
], source="human_variation", **M4)

fam("extra_val_3", "val", "2026-10-16", "SYN-ALT-2", "matched", 1.0, "pre_completion", "unknown", [], "green", [
    ("kk", "Алтын Сарай ЖК, 2-корпус. Бронь алынбайды, алдын ала келісімшарт жасамаймыз, тек ҮҚШ.", {}),
    ("mixed", "Altyn Saray, 2 корпус. Бронь төлеу қажет емес, тек ресми ДДУ.", {}),
], source="human_variation", tags=["hard_negation_mixed"], **D1)

fam("extra_val_4", "val", "2026-10-20", "SYN-KAS-1", "matched", 0.9, "pre_completion", "unknown", ["share_scheme"], "yellow", [
    ("kk", "Каспий Парк ЖК, 35 мкр. Тұрғын үй кооперативіне пай жарнасы 1,2 млн ₸.", {"share_scheme": "пай жарнасы 1,2 млн ₸"}),
    ("mixed", "Caspian Park, 35 мкр. Инвестиционный договор жасасу арқылы пәтер.", {"share_scheme": "Инвестиционный договор жасасу"}),
], source="synthetic", **K1)

fam("extra_val_5", "val", "2026-11-07", None, "insufficient_data", 0.0, "unknown", "unknown", ["direct_installment"], "insufficient_data", [
    ("kk", "Жаңа кешен, 14 шағын аудан. Құрылыс біткенше құрылыс салушыға тікелей бөліп төлеу.", {"direct_installment": "Құрылыс біткенше құрылыс салушыға тікелей бөліп төлеу"}),
    ("mixed", "Новый дом, 14 мкр. Рассрочка напрямую застройщику до сдачи, корпусы көрсетілмеген.", {"direct_installment": "Рассрочка напрямую застройщику до сдачи"}),
], source="synthetic", missing=["complex_name", "building"], addr="14 мкр", tags=["evidence_but_insufficient"])

def main():
    # Ensure no group_id leaks across splits
    train_groups = {f["group"] for f in FAMS if f["split"] == "train"}
    val_groups = {f["group"] for f in FAMS if f["split"] == "val"}
    overlap = train_groups & val_groups
    assert not overlap, f"Group overlap across train/val: {sorted(overlap)}"

    # Deterministic ordering using fixed RNG shuffle per split while preserving group integrity
    ordered_fams = sorted(FAMS, key=lambda x: (x["split"], x["group"], x["date"]))
    out = {"train": [], "val": []}
    for f in ordered_fams:
        sp = f["split"]
        pre = "TRN" if sp == "train" else "VAL"
        variants = list(f["variants"])
        for v in variants:
            idx = len(out[sp]) + 1
            rec = build_record({k: x for k, x in f.items() if k != "variants"}, f"{pre}-{idx:03d}", v)
            rec["source"] = f.get("source", "synthetic")
            out[sp].append(rec)

    for sp, recs in out.items():
        with open(f"data/listings_{sp}.jsonl", "w", encoding="utf-8") as fh:
            for r in recs:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(sp, len(recs))

    h = hashlib.sha256(open("data/listings_val.jsonl", "rb").read()).hexdigest()
    with open("data/VAL_LOCK.sha256", "w", encoding="utf-8") as fh:
        fh.write(h + "  data/listings_val.jsonl\n")
    print("val sha256", h)


if __name__ == "__main__":
    main()