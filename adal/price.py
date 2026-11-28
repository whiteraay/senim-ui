import csv
from dataclasses import dataclass
from datetime import date
from typing import List, Optional, Tuple


def _month_index(year: int, month: int) -> int:
    return year * 12 + (month - 1)


def _parse_ym(ym_str: Optional[str]) -> Optional[Tuple[int, int]]:
    if not ym_str:
        return None
    s = ym_str.strip()[:7]
    parts = s.split("-")
    if len(parts) != 2:
        return None
    try:
        y = int(parts[0])
        m = int(parts[1])
        if 1 <= m <= 12:
            return (y, m)
    except ValueError:
        return None
    return None


def _parse_float(val) -> Optional[float]:
    if val is None:
        return None
    s = str(val).strip().replace(" ", "").replace(",", ".")
    if not s:
        return None
    try:
        num = float(s)
        return num if num > 0 else None
    except ValueError:
        return None


def _parse_int(val) -> Optional[int]:
    if val is None:
        return None
    s = str(val).strip().replace(" ", "")
    if not s:
        return None
    try:
        return int(float(s))
    except ValueError:
        return None


@dataclass
class PriceEntry:
    district_id: str
    month_str: str
    year: int
    month: int
    median_kzt_m2: Optional[float]
    observation_window: str = ""
    n_observations: Optional[int] = None
    source_url: str = ""
    notes: str = ""


def load_prices(path: str) -> List[PriceEntry]:
    entries: List[PriceEntry] = []
    with open(path, "r", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            dist = (row.get("district_id") or "").strip()
            ym = _parse_ym((row.get("month") or row.get("месяц") or "").strip())
            if not dist or ym is None:
                continue
            notes = (row.get("notes") or row.get("источник или метод расчёта") or "").strip()
            med_val = None if "PLACEHOLDER" in notes.upper() else _parse_float(row.get("median_kzt_m2"))
            entries.append(
                PriceEntry(
                    district_id=dist,
                    month_str=f"{ym[0]:04d}-{ym[1]:02d}",
                    year=ym[0],
                    month=ym[1],
                    median_kzt_m2=med_val,
                    observation_window=(row.get("observation_window") or row.get("период наблюдения") or "").strip(),
                    n_observations=_parse_int(row.get("n_observations") or row.get("число наблюдений")),
                    source_url=(row.get("source_url") or "").strip(),
                    notes=notes,
                )
            )
    return entries


def median_for(prices: List[PriceEntry], district_id: str, on_date: Optional[date]) -> Optional[float]:
    if not prices or not district_id or on_date is None:
        return None
    target_idx = _month_index(on_date.year, on_date.month)
    window_start_idx = target_idx - 12
    window_end_idx = target_idx - 1
    window_vals: List[float] = []
    exact_or_prior_vals: List[Tuple[int, float]] = []

    for entry in prices:
        if entry.district_id != district_id:
            continue
        if entry.median_kzt_m2 is None or entry.median_kzt_m2 <= 0:
            continue
        if "PLACEHOLDER" in (entry.notes or "").upper():
            continue
        e_idx = _month_index(entry.year, entry.month)
        if window_start_idx <= e_idx <= window_end_idx:
            window_vals.append(entry.median_kzt_m2)
        if e_idx <= target_idx:
            exact_or_prior_vals.append((e_idx, entry.median_kzt_m2))

    if window_vals:
        window_vals.sort()
        mid = len(window_vals) // 2
        if len(window_vals) % 2 == 1:
            return float(window_vals[mid])
        return float((window_vals[mid - 1] + window_vals[mid]) / 2.0)

    if exact_or_prior_vals:
        exact_or_prior_vals.sort(key=lambda x: x[0])
        return float(exact_or_prior_vals[-1][1])

    return None
