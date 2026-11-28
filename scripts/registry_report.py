import argparse
import csv
from datetime import date, datetime


def parse_iso_date(val):
    if not val:
        return None
    try:
        return datetime.strptime(val.strip()[:10], "%Y-%m-%d").date()
    except ValueError:
        return None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--registry", default="data/registry.csv")
    parser.add_argument("--todo", default="data/REGISTRY_TODO.md")
    parser.add_argument("--as-of", default="2026-11-28")
    args = parser.parse_args()

    as_of = parse_iso_date(args.as_of) or date.today()
    issues = []

    with open(args.registry, "r", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        for idx, row in enumerate(reader, start=2):
            cid = row.get("complex_id") or f"row_{idx}"
            reasons = []
            if not (row.get("source_url") or "").strip():
                reasons.append("missing source_url")
            if not (row.get("access_date") or "").strip():
                reasons.append("missing access_date")
            if not (row.get("construction_status") or "").strip():
                reasons.append("missing construction_status")

            valid_to = parse_iso_date(row.get("valid_to", ""))
            if valid_to and valid_to < as_of:
                reasons.append(f"stale validity window (valid_to={valid_to.isoformat()} < {as_of.isoformat()})")

            if reasons:
                issues.append((cid, idx, ", ".join(reasons)))

    report_lines = [f"\n## Registry Audit ({as_of.isoformat()})\n"]
    if not issues:
        report_lines.append("- No missing required fields or stale validity windows detected.\n")
    else:
        for cid, line_no, reason in issues:
            report_lines.append(f"- `{cid}` (line {line_no}): {reason}")
        report_lines.append("")

    with open(args.todo, "a", encoding="utf-8") as fh:
        fh.write("\n".join(report_lines))

    print(f"Appended {len(issues)} registry findings to {args.todo}")


if __name__ == "__main__":
    main()