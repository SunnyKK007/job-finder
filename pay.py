"""Yearly pay in lakh rupees (LPA), read from the posting's pay field or its text.

Only amounts with a currency are read. Ranges give (low, high). Hourly and monthly pay are
annualised. Returns None when no pay is stated, which is most postings in India.
"""
import re

# Rough rates to INR, December 2026. Precision does not matter much for an 18 LPA threshold.
TO_INR = {"inr": 1, "₹": 1, "rs": 1, "usd": 85, "$": 85, "eur": 92, "€": 92, "gbp": 108, "£": 108,
          "jpy": 0.57, "¥": 0.57, "chf": 97, "sgd": 64, "pln": 21, "sek": 8, "dkk": 12.3, "nok": 8, "cad": 61, "aud": 56}

CUR = r"(₹|rs\.?|inr|usd|\$|eur|€|gbp|£|jpy|¥|chf|sgd|pln|sek|dkk|nok|cad|aud)"
NUM = r"(\d{1,3}(?:[,.\s]\d{2,3})+|\d+(?:\.\d+)?)\s*(k|m|mn|million|lakhs?|lacs?|lpa|l|cr|crore)?\b"
AMOUNT = CUR + r"\s*" + NUM + r"|" + NUM + r"\s*" + CUR
CONTEXT = r"salary|compensation|pay|ctc|package|base|stipend|remuneration|per (year|annum|month|hour)|/\s*(yr|year|month|hour|hr)|annual|lpa|range"


def _value(num, unit, cur):
    digits = re.sub(r"[,\s]", "", num)
    if cur in ("₹", "rs", "rs.", "inr") and num.count(",") >= 2:  # Indian grouping: 18,00,000
        digits = num.replace(",", "")
    if re.fullmatch(r"\d{1,3}(\.\d{3})+", digits):  # European grouping: 60.000
        digits = digits.replace(".", "")
    v = float(digits)
    unit = (unit or "").lower()
    if unit == "k":
        v *= 1e3
    elif unit in ("m", "mn", "million"):
        v *= 1e6
    elif unit in ("lakh", "lakhs", "lac", "lacs", "lpa", "l"):
        v *= 1e5
    elif unit in ("cr", "crore"):
        v *= 1e7
    return v


def _amounts(chunk):
    out = []
    for m in re.finditer(AMOUNT, chunk, re.I):
        if m.group(1):
            cur, num, unit = m.group(1), m.group(2), m.group(3)
        else:
            num, unit, cur = m.group(4), m.group(5), m.group(6)
        cur = cur.lower().rstrip(".")
        if cur not in TO_INR:
            continue
        try:
            v = _value(num, unit, cur)
        except ValueError:
            continue
        out.append((v, cur))
    return out


def lpa(pay_field, text, region_hint=""):
    """(low, high) in lakh rupees per year, or None."""
    chunks = [pay_field] if pay_field else []
    for m in re.finditer(r"[^.\n]{0,120}(" + CONTEXT + r")[^.\n]{0,160}", text or "", re.I):
        chunks.append(m.group(0))
    for chunk in chunks:
        # "12-16 LPA", "₹12 to 18 lakhs": the unit after a range covers both numbers
        r = re.search(r"(\d+(?:\.\d+)?)\s*(?:-|–|to)\s*(\d+(?:\.\d+)?)\s*(lpa|lakhs?|lacs?|l\b)", chunk, re.I)
        if r:
            return float(r.group(1)), float(r.group(2))
        r = re.search(r"(\d+(?:\.\d+)?)\s*(lpa|lakhs? per annum)\b", chunk, re.I)
        if r:
            return float(r.group(1)), float(r.group(1))
        r = re.search(CUR + r"\s*(\d+(?:\.\d+)?)\s*(?:-|–|to)\s*" + CUR + r"?\s*(\d+(?:\.\d+)?)\s*(k|m)\b", chunk, re.I)
        if r and r.group(1).lower().rstrip(".") in TO_INR:  # "$120-150K"
            mult = 1e3 if r.group(5).lower() == "k" else 1e6
            rate = TO_INR[r.group(1).lower().rstrip(".")]
            return round(float(r.group(2)) * mult * rate / 1e5, 1), round(float(r.group(4)) * mult * rate / 1e5, 1)
        am = _amounts(chunk)
        if not am:
            continue
        low_c = chunk.lower()
        per = 2080 if re.search(r"per hour|/\s*h(ou)?r|hourly", low_c) else 12 if re.search(r"per month|/\s*month|monthly|p\.m\.", low_c) else 1
        vals = [v * TO_INR[c] * per / 1e5 for v, c in am]
        vals = [v for v in vals if 1 <= v <= 2000]  # ignore stray numbers: under 1 LPA or over 20 crore
        if vals:
            return round(min(vals), 1), round(max(vals), 1)
    return None
