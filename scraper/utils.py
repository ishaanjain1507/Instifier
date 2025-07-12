# scraper/utils.py
import json, re, logging
from datetime import datetime, timezone, timedelta
from pathlib import Path
from dateutil import parser as dateparse
from typing import Any
import time

log = logging.getLogger(__name__)

MULTS = {"k": 1_000, "m": 1_000_000, "b": 1_000_000_000}

def num(text: str) -> int:
    """Parse '1.2k' → 1200 etc."""
    m = re.match(r"([\d.]+)\s*([kmb]?)", text.lower().replace(",", ""))
    if not m:
        return 0
    n, suf = m.groups()
    return int(float(n) * MULTS.get(suf, 1))

def iso(ts: int | str | None) -> str:
    if ts is None:
        return ""
    if isinstance(ts, int):
        return datetime.fromtimestamp(ts, timezone.utc).isoformat()
    try:
        return dateparse.parse(ts).astimezone(timezone.utc).isoformat()
    except Exception:
        return ""

def recent(posts: list[dict], days: int) -> list[dict]:
    now = time.time()
    cutoff = now - days * 86400
    return [p for p in posts if p["timestamp"] >= cutoff]

def dump(obj: Any, name: str):
    try:
        Path("debug").mkdir(exist_ok=True)
        Path(f"debug/{name}.json").write_text(json.dumps(obj, indent=2))
    except Exception:
        log.warning("Failed to write debug/%s.json", name)
