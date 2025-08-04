# scraper/dom/utils.py
import re

SUFFIX_MULTIPLIERS = {
    'k': 1_000,
    'm': 1_000_000,
    'b': 1_000_000_000,
}

def num(text: str) -> int:
    """
    Convert a string like '1,234', '5.6k', '1–2M', '~3K+' or '12.3 k followers'
    into an integer number of units. Ranges are averaged.
    """
    if not text:
        return 0

    # normalize
    s = text.lower()

    # remove common junk
    s = re.sub(r'[^0-9kmb\.\-–—,]+', '', s)   # keep digits, ., -, k|m|b
    s = s.replace(',', '').strip()

    # handle ranges: take average of ends
    if '-' in s or '–' in s or '—' in s:
        parts = re.split(r'[-–—]', s)
        nums = [parse_count(p) for p in parts if p]
        return int(sum(nums) / len(nums)) if nums else 0

    # match number + optional suffix
    m = re.match(r'^([\d.]+)([kmb]?)$', s)
    if m:
        num_str, suffix = m.groups()
        try:
            base = float(num_str)
        except ValueError:
            return 0
        return int(base * SUFFIX_MULTIPLIERS.get(suffix, 1))

    # fallback: try integer coercion
    try:
        return int(float(s))
    except ValueError:
        return 0
