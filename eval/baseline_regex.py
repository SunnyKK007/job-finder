"""Baseline 0: the existing regex rules in eligibility.py, mapped onto the label schema, plus simple India-rule regexes."""
import re
import eligibility as E
from eval.schema import FIELDS

INDIA = {
    "cgpa_min": re.compile(r"(?:(?:minimum|min\.?|at least|above|>=?)\s*)?(\d{1,2}(?:\.\d{1,2})?)\s*(%|percent|cgpa|cpi|gpa)"
                           r"|(?:cgpa|cpi|gpa)\s*(?:of\s*)?(?:minimum|min\.?|at least|above|>=?)?\s*(\d{1,2}(?:\.\d{1,2})?)", re.I),
    "batch_years": re.compile(r"(?:batch|year of passing|passing out|pass[- ]?outs?)\D{0,20}((?:20\d\d)(?:\s*(?:,|/|&|and|or|-)\s*20\d\d)*)"
                              r"|((?:20\d\d)(?:\s*(?:,|/|&|and|or|-)\s*20\d\d)*)\s*(?:batch|pass[- ]?outs?)", re.I),
    "backlogs_allowed": re.compile(r"no\s+(?:active\s+|standing\s+)?(?:backlogs?|arrears?)|(?:max(?:imum)?\s*)?(\d)\s+(?:active\s+)?(?:backlogs?|arrears?)", re.I),
    "bond": re.compile(r"(\d{1,2})\s*(months?|years?)\s*(?:service\s+)?(?:bond|service agreement)|(?:bond|service agreement)\D{0,30}(\d{1,2})\s*(months?|years?)", re.I),
}


def f(value, span, strictness="required"):
    return {"value": value, "strictness": strictness, "span": span}


def predict(title, text):
    a = E.assess(title, text)
    out = {k: None for k in FIELDS}
    req = [x for x in a["asks"] if x[2] == "required"]
    pref = [x for x in a["asks"] if x[2] == "preferred"]
    if a["req_min"]:
        top = max(req, key=lambda x: x[0])
        out["years_experience"] = f({"min": a["req_min"], "max": a["req_max"]}, top[3])
    elif pref:
        top = max(pref, key=lambda x: x[0])
        out["years_experience"] = f({"min": top[0], "max": top[1]}, top[3], "preferred")
    if a["degree"]:
        lvl = {"PhD": "phd", "Master's": "master", "MBA": "mba"}[a["degree"]]
        out["degree_level"] = f([lvl], "")
    if a["language"]:
        out["language"] = f([a["language"].lower()], "")
    if a["grad_ok"] is False:
        out["graduation_window"] = f({"from": None, "to": E.GRAD_YEAR - 1}, "")
    if a["fresher"]:
        out["fresher_signal"] = f(True, a["fresher"][0])
    for field, rx in INDIA.items():
        m = rx.search(text)
        if not m:
            continue
        span = m.group(0)
        if field == "cgpa_min":
            num = float(m.group(1) or m.group(3))
            unit = (m.group(2) or "cgpa").lower()
            scale = 100 if unit in ("%", "percent") or num > 10 else 10
            out[field] = f({"value": num, "scale": scale}, span)
        elif field == "batch_years":
            out[field] = f(sorted({int(y) for y in re.findall(r"20\d\d", span)}), span)
        elif field == "backlogs_allowed":
            out[field] = f(int(m.group(1)) if m.group(1) else 0, span)
        elif field == "bond":
            n = int(m.group(1) or m.group(3))
            unit = (m.group(2) or m.group(4)).lower()
            out[field] = f({"months": n * 12 if unit.startswith("year") else n}, span)
    return {"fields": out, "notes": "", "annotator": "regex:v1", "verified": False}
