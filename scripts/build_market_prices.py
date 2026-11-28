import argparse
import csv
import os


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="data/market_prices.csv")
    args = parser.parse_args()

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    fieldnames = [
        "district_id",
        "month",
        "median_kzt_m2",
        "observation_window",
        "n_observations",
        "source_url",
        "notes",
    ]
    # No unverified medians fabricated; clearly marked PLACEHOLDER rows with empty source_url
    rows = [
        {
            "district_id": "D01",
            "month": "2026-10",
            "median_kzt_m2": "",
            "observation_window": "12m_prior",
            "n_observations": "0",
            "source_url": "",
            "notes": "PLACEHOLDER",
        },
        {
            "district_id": "D02",
            "month": "2026-10",
            "median_kzt_m2": "",
            "observation_window": "12m_prior",
            "n_observations": "0",
            "source_url": "",
            "notes": "PLACEHOLDER",
        },
        {
            "district_id": "D03",
            "month": "2026-10",
            "median_kzt_m2": "",
            "observation_window": "12m_prior",
            "n_observations": "0",
            "source_url": "",
            "notes": "PLACEHOLDER",
        },
        {
            "district_id": "D04",
            "month": "2026-10",
            "median_kzt_m2": "",
            "observation_window": "12m_prior",
            "n_observations": "0",
            "source_url": "",
            "notes": "PLACEHOLDER",
        },
    ]

    with open(args.out, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Wrote placeholder market prices to {args.out}")


if __name__ == "__main__":
    main()