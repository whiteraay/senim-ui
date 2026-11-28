import argparse
import json
import sys
from collections import Counter

VALID_FLAGS = {
    "no_permit",
    "unknown_object",
    "preliminary_contract",
    "early_booking",
    "direct_installment",
    "share_scheme",
    "developer_mismatch",
    "price_anomaly",
    "completed",
}
VALID_RISKS = {"red", "yellow", "green", "insufficient_data", "not_applicable"}
VALID_SOURCES = {"real_anonymized", "human_variation", "synthetic"}
VALID_MATCH_STATUS = {"matched", "not_found", "insufficient_data"}
REQUIRED_FIELDS = {
    "listing_id",
    "source",
    "date",
    "text",
    "match_status",
    "flags",
    "risk",
    "evidence_spans",
    "group_id",
    "language",
}


def load_jsonl(path):
    rows = []
    with open(path, "r", encoding="utf-8") as fh:
        for line_no, line in enumerate(fh, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_no}: invalid JSON: {exc}") from exc
    return rows


def validate_rows(rows, split_name, errors):
    for idx, r in enumerate(rows):
        lid = r.get("listing_id", f"{split_name}[{idx}]")
        missing_keys = REQUIRED_FIELDS - set(r.keys())
        if missing_keys:
            errors.append(f"{lid}: missing required fields: {sorted(missing_keys)}")
        if r.get("source") not in VALID_SOURCES:
            errors.append(f"{lid}: invalid source {r.get('source')!r}")
        if r.get("match_status") not in VALID_MATCH_STATUS:
            errors.append(f"{lid}: invalid match_status {r.get('match_status')!r}")
        if r.get("risk") not in VALID_RISKS:
            errors.append(f"{lid}: invalid risk {r.get('risk')!r}")
        flags = r.get("flags", [])
        if not isinstance(flags, list) or any(f not in VALID_FLAGS for f in flags):
            errors.append(f"{lid}: invalid flags {flags!r}")

        text = r.get("text", "")
        ev_spans = r.get("evidence_spans", [])
        if not isinstance(ev_spans, list):
            errors.append(f"{lid}: evidence_spans must be a list")
            continue

        ev_flags = set()
        for ev in ev_spans:
            if "flag" in ev:
                ev_flags.add(ev["flag"])
            if ev.get("type") == "text":
                quote = ev.get("quote", "")
                if not quote or quote not in text:
                    errors.append(f"{lid}: evidence quote not exact substring of text: {quote!r}")
                start = ev.get("start")
                end = ev.get("end")
                if isinstance(start, int) and isinstance(end, int):
                    if text[start:end] != quote:
                        errors.append(f"{lid}: evidence span [{start}:{end}] != quote {quote!r}")
        for f in flags:
            if f not in ev_flags:
                errors.append(f"{lid}: flag {f!r} missing corresponding evidence entry")


def print_coverage(all_rows):
    print("Flag coverage:", dict(Counter(f for r in all_rows for f in r.get("flags", []))))
    print("Risk coverage:", dict(Counter(r.get("risk") for r in all_rows)))
    print("Language coverage:", dict(Counter(r.get("language") for r in all_rows)))
    print("Source coverage:", dict(Counter(r.get("source") for r in all_rows)))
    print("match_status coverage:", dict(Counter(r.get("match_status") for r in all_rows)))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--train", default="data/listings_train.jsonl")
    parser.add_argument("--val", default="data/listings_val.jsonl")
    args = parser.parse_args()

    errors = []
    train_rows = load_jsonl(args.train)
    val_rows = load_jsonl(args.val)

    validate_rows(train_rows, "train", errors)
    validate_rows(val_rows, "val", errors)

    train_groups = {r.get("group_id") for r in train_rows if r.get("group_id")}
    val_groups = {r.get("group_id") for r in val_rows if r.get("group_id")}
    leaked = sorted(train_groups & val_groups)
    if leaked:
        errors.append(f"Near-duplicate group_id leakage across train and val: {leaked}")

    total = len(train_rows) + len(val_rows)
    if total < 150:
        errors.append(f"Total listings {total} < 150")
    if len(val_rows) < 50:
        errors.append(f"Validation listings {len(val_rows)} < 50")

    all_rows = train_rows + val_rows
    kk_mixed = sum(1 for r in all_rows if r.get("language") in {"kk", "mixed"})
    if total > 0 and (kk_mixed / total) < 0.30:
        errors.append(f"kk/mixed share {kk_mixed}/{total} < 30%")

    for fl in sorted(VALID_FLAGS):
        cnt = sum(1 for r in all_rows if fl in r.get("flags", []))
        if cnt < 3:
            errors.append(f"Flag {fl} has {cnt} examples < 3")
    for rk in sorted(VALID_RISKS):
        cnt = sum(1 for r in all_rows if r.get("risk") == rk)
        if cnt < 3:
            errors.append(f"Risk {rk} has {cnt} examples < 3")

    print(f"Train count: {len(train_rows)}, Val count: {len(val_rows)}, Total: {total}")
    print_coverage(all_rows)

    if errors:
        for err in errors:
            print("ERROR:", err, file=sys.stderr)
        sys.exit(1)
    print("Dataset validation PASSED.")


if __name__ == "__main__":
    main()