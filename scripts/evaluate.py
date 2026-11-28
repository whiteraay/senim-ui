import argparse
import json
import os
import sys
from collections import Counter, defaultdict

sys.path.insert(0, ".")
from adal.normalize import parse_date
from adal.price import load_prices, median_for
from adal.registry import load_registry, row_on
from adal.risk import decide

FLAGS = [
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
RISKS = ["red", "yellow", "green", "insufficient_data", "not_applicable"]
PAYMENT_FLAGS = ["early_booking", "direct_installment", "preliminary_contract", "share_scheme"]


def load_jsonl(path):
    with open(path, "r", encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def prf1(tp, fp, fn):
    prec = tp / (tp + fp) if (tp + fp) else 0.0
    rec = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0
    return {"precision": round(prec, 4), "recall": round(rec, 4), "f1": round(f1, 4), "tp": tp, "fp": fp, "fn": fn}


def rule_baseline_predict(row, reg, prices):
    text = (row.get("text") or "").lower()
    preds = set()
    kw_map = {
        "early_booking": ["бронь", "брондау", "задаток", "резерв", "гарантийный взнос", "алдын ала төлем"],
        "preliminary_contract": ["предварительный договор", "алдын ала келісімшарт", "алдын ала сатып алу-сату"],
        "direct_installment": ["рассрочка от застройщика", "напрямую застройщику", "тікелей бөліп төлеу", "бөліп төлеуге"],
        "share_scheme": ["жск", "паевой", "инвестиционный договор", "инвестициялық шарт", "кооператив", "долевое участие через тоо"],
    }
    for fl, terms in kw_map.items():
        if any(t in text for t in terms):
            preds.add(fl)

    ms = row.get("match_status", "insufficient_data")
    cid = row.get("matched_complex_id")
    on = parse_date(row["date"]) if row.get("date") else None
    r_row = row_on(reg, cid, on) if (ms == "matched" and cid and on) else None
    cstat = r_row.construction_status if r_row else "unknown"
    bstat = r_row.basis_status if r_row else "unknown"

    if ms == "not_found":
        preds.add("unknown_object")
    if r_row and cstat == "completed":
        preds.add("completed")
    if r_row and bstat == "confirmed_absent" and cstat in ("building", "problem"):
        preds.add("no_permit")

    dist = row.get("district_id")
    price = row.get("price_kzt")
    area = row.get("area_m2")
    if row.get("price_kind") == "full" and price and area and dist and on:
        med = median_for(prices, dist, on)
        if med and (price / area) < 0.75 * float(med):
            preds.add("price_anomaly")

    risk, _ = decide(ms, cstat, bstat, preds)
    return sorted(preds), risk, ms


def compute_metrics(gold_rows, pred_by_id, reg, prices, use_classifier_model=None):
    per_flag = {}
    for fl in FLAGS:
        tp = fp = fn = 0
        for g in gold_rows:
            p_flags, _, _ = pred_by_id[g["listing_id"]]
            g_has = fl in set(g.get("flags", []))
            p_has = fl in set(p_flags)
            if g_has and p_has:
                tp += 1
            elif not g_has and p_has:
                fp += 1
            elif g_has and not p_has:
                fn += 1
        per_flag[fl] = prf1(tp, fp, fn)

    risk_correct = 0
    ms_correct = 0
    conf_mat = {r: Counter() for r in RISKS}
    for g in gold_rows:
        p_flags, p_risk, p_ms = pred_by_id[g["listing_id"]]
        g_risk = g.get("risk", "insufficient_data")
        g_ms = g.get("match_status", "insufficient_data")
        if p_risk == g_risk:
            risk_correct += 1
        if p_ms == g_ms:
            ms_correct += 1
        conf_mat[g_risk][p_risk] += 1

    n = len(gold_rows) or 1
    risk_f1s = {}
    for rk in RISKS:
        tp = conf_mat[rk][rk]
        fp = sum(conf_mat[other][rk] for other in RISKS if other != rk)
        fn = sum(conf_mat[rk][other] for other in RISKS if other != rk)
        risk_f1s[rk] = prf1(tp, fp, fn)["f1"]

    weighted_risk_f1 = (
        2.0 * risk_f1s["red"]
        + risk_f1s["yellow"]
        + risk_f1s["green"]
        + risk_f1s["insufficient_data"]
        + risk_f1s["not_applicable"]
    ) / 6.0

    return {
        "count": len(gold_rows),
        "risk_accuracy": round(risk_correct / n, 4),
        "weighted_risk_f1": round(weighted_risk_f1, 4),
        "match_status_accuracy": round(ms_correct / n, 4),
        "per_flag": per_flag,
        "per_risk_f1": risk_f1s,
        "confusion_matrix": {r: dict(conf_mat[r]) for r in RISKS},
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--gold", default="data/listings_val.jsonl")
    parser.add_argument("--preds", default="outputs/predictions_val.jsonl")
    parser.add_argument("--registry", default="data/registry.csv")
    parser.add_argument("--prices", default="data/market_prices.csv")
    parser.add_argument("--out-json", default="outputs/metrics.json")
    parser.add_argument("--out-md", default="outputs/METRICS.md")
    args = parser.parse_args()

    gold_rows = load_jsonl(args.gold)
    reg = load_registry(args.registry)
    prices = load_prices(args.prices)

    # Rule baseline predictions
    baseline_map = {}
    for g in gold_rows:
        baseline_map[g["listing_id"]] = rule_baseline_predict(g, reg, prices)

    # Model / pipeline predictions if available, else baseline
    model_map = dict(baseline_map)
    if os.path.exists(args.preds):
        for p in load_jsonl(args.preds):
            lid = p.get("listing_id")
            if lid:
                model_map[lid] = (
                    p.get("flags", []),
                    p.get("risk", "insufficient_data"),
                    p.get("match_status", "insufficient_data"),
                )

    subsets = {
        "all": gold_rows,
        "real": [r for r in gold_rows if r.get("source") == "real_anonymized"],
        "synthetic": [r for r in gold_rows if r.get("source") != "real_anonymized"],
    }

    report = {"baseline": {}, "system": {}}
    for name, rows in subsets.items():
        if rows:
            report["baseline"][name] = compute_metrics(rows, baseline_map, reg, prices)
            report["system"][name] = compute_metrics(rows, model_map, reg, prices)

    os.makedirs(os.path.dirname(args.out_json) or ".", exist_ok=True)
    with open(args.out_json, "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)

    lines = ["# Evaluation Metrics\n"]
    for mode_key, label in [("baseline", "Rule Baseline"), ("system", "System / Predictions")]:
        lines.append(f"## {label}\n")
        for sub_name, m in report[mode_key].items():
            lines.append(
                f"- **{sub_name}** (n={m['count']}): risk_acc={m['risk_accuracy']}, "
                f"weighted_risk_f1={m['weighted_risk_f1']}, match_status_acc={m['match_status_accuracy']}"
            )
        lines.append("")

    with open(args.out_md, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))

    print(f"Wrote {args.out_json} and {args.out_md}")


if __name__ == "__main__":
    main()