
import re
from datetime import date, datetime


def parse_date(value):
    """Convert YYYY-MM-DD text into a date object."""
    if isinstance(value, date):
        return value

    if not value:
        raise ValueError("Date cannot be empty")

    return datetime.strptime(str(value).strip(), "%Y-%m-%d").date()


def name_key(value):
    """Normalize a name for approximate text comparison."""
    if not value:
        return ""

    value = str(value).lower().strip()
    value = value.replace("ё", "е")
    value = re.sub(r"[«»\"'`]", "", value)
    value = re.sub(r"[^a-zа-яәіңғүұқөһ0-9]+", " ", value)
    return " ".join(value.split())

