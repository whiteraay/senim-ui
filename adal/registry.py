import csv
from dataclasses import dataclass, field
from datetime import date
from typing import List, Optional


def _parse_optional_date(val: Optional[str]) -> Optional[date]:
    if not val:
        return None
    s = val.strip()[:10]
    if not s:
        return None
    parts = s.split("-")
    if len(parts) != 3:
        return None
    return date(int(parts[0]), int(parts[1]), int(parts[2]))


def _parse_aliases(raw: Optional[str]) -> List[str]:
    if not raw:
        return []
    for sep in ("|", ";"):
        if sep in raw:
            return [x.strip() for x in raw.split(sep) if x.strip()]
    return [raw.strip()] if raw.strip() else []


@dataclass
class RegistryRow:
    complex_id: str
    name: str = ""
    address: str = ""
    district_id: str = ""
    building: str = ""
    developer: str = ""
    developer_bin: str = ""
    developer_aliases: List[str] = field(default_factory=list)
    construction_status: str = "unknown"
    basis_status: str = "unknown"
    valid_from: Optional[date] = None
    valid_to: Optional[date] = None
    source_ref: str = ""
    source_name: str = ""
    source_url: str = ""
    access_date: str = ""
    document_ref: str = ""


def load_registry(path: str) -> List[RegistryRow]:
    rows: List[RegistryRow] = []
    with open(path, "r", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        for r in reader:
            cid = (r.get("complex_id") or "").strip()
            if not cid:
                continue
            rows.append(
                RegistryRow(
                    complex_id=cid,
                    name=(r.get("name") or r.get("complex_name") or "").strip(),
                    address=(r.get("address") or r.get("address_raw") or "").strip(),
                    district_id=(r.get("district_id") or "").strip(),
                    building=(r.get("building") or "").strip(),
                    developer=(r.get("developer") or "").strip(),
                    developer_bin=(r.get("developer_bin") or "").strip(),
                    developer_aliases=_parse_aliases(r.get("developer_aliases") or r.get("aliases") or ""),
                    construction_status=(r.get("construction_status") or "").strip().lower() or "unknown",
                    basis_status=(r.get("basis_status") or "").strip().lower() or "unknown",
                    valid_from=_parse_optional_date(r.get("valid_from", "")),
                    valid_to=_parse_optional_date(r.get("valid_to", "")),
                    source_ref=(r.get("source_ref") or "").strip(),
                    source_name=(r.get("source_name") or "").strip(),
                    source_url=(r.get("source_url") or "").strip(),
                    access_date=(r.get("access_date") or "").strip(),
                    document_ref=(r.get("document_ref") or "").strip(),
                )
            )
    return rows


def row_on(registry_rows: List[RegistryRow], complex_id: Optional[str], on_date: Optional[date]) -> Optional[RegistryRow]:
    if not complex_id or on_date is None:
        return None
    for row in registry_rows:
        if row.complex_id != complex_id:
            continue
        after_start = row.valid_from is None or row.valid_from <= on_date
        before_end = row.valid_to is None or on_date < row.valid_to
        if after_start and before_end:
            return row
    return None
