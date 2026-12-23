"""Turn requirement labels (or predictions) plus a candidate profile into per-field verdicts and one overall verdict.

Verdicts per field: met, unmet, unknown. A requirement the posting does not state is met. A preferred requirement is never
unmet: it counts as met and is listed as a reason, so it can never hide a job. Overall: ineligible if any required gating field is unmet,
unclear if any is unknown, else eligible.
"""
import re

from eval.schema import GATING, value, strictness

DEGREE_RANK = {"diploma": 0, "bachelor": 1, "any": 0, "master": 2, "mba": 2, "phd": 3}
CS_LIKE = {"computer science", "cs", "computer engineering", "it", "information technology", "software engineering",
           "engineering", "stem", "technical", "relevant", "any", "computer applications", "mca", "bca",
           "data science", "mathematics", "statistics", "electronics", "ece", "electrical"}


def to_scale10(cg):
    """CGPA on a 10-point scale. Percentage uses the common Indian rule CGPA = % / 9.5; a 4-point GPA scales by 2.5."""
    v, s = cg.get("value"), cg.get("scale", 10)
    if v is None:
        return None
    if s == 100:
        return v / 9.5
    if s == 4:
        return v * 2.5
    return float(v)


def field_verdict(field, req, profile, label):
    if req is None:
        return "met"
    if field == "years_experience":
        lo = req.get("min") or 0
        if lo <= profile.get("years_experience", 0):
            return "met"
        if lo <= 1 and value(label, "internships_count") and profile.get("has_internships"):
            return "met"
        if "master" in (label.get("notes") or "").lower() and profile.get("degree_level") in ("master", "phd"):
            return "met"
        return "unmet"
    if field == "degree_level":
        levels = [l for l in req if l in DEGREE_RANK] or ["any"]
        have = DEGREE_RANK.get(profile.get("degree_level"), 1)
        if any(l == "any" or DEGREE_RANK[l] <= have for l in levels):
            return "met"
        return "unknown" if value(label, "equivalent_experience_ok") else "unmet"
    if field == "degree_field":
        want = {f.lower() for f in req}
        mine = profile.get("degree_field", "").lower()
        if "any" in want or mine in want or (mine and any(mine in w or w in mine for w in want if len(w) > 3)):
            return "met"  # "mechanical" matches "mechanical engineering"
        if "relevant" in want:
            return "unknown"
        if mine in CS_LIKE and want & CS_LIKE:
            return "met" if want & {"engineering", "stem", "technical"} or mine in want else "unknown"
        return "unknown" if value(label, "equivalent_experience_ok") else "unmet"
    if field in ("graduation_window",):
        y = profile.get("graduation_year")
        lo, hi = req.get("from"), req.get("to")
        if lo is None and hi is None:
            return "unknown"
        return "met" if (lo is None or y >= lo) and (hi is None or y <= hi) else "unmet"
    if field == "batch_years":
        return "met" if profile.get("graduation_year") in req else "unmet"
    if field == "language":
        have = {l.lower() for l in profile.get("languages", [])}
        if isinstance(req, dict):  # {"any": [...]} means one of these is enough
            return "met" if {l.lower() for l in req.get("any", [])} & have else "unmet"
        need = {l.lower() for l in req}
        span = ((label or {}).get("fields", {}).get("language") or {}).get("span") or ""
        if len(need) > 1 and re.search(r"\bor\b", span, re.I):
            return "met" if need & have else "unmet"
        return "met" if need <= have else "unmet"
    if field == "location":
        if req.get("remote"):
            return "met"
        countries = set(req.get("countries") or [])
        if not countries:
            return "unknown"
        ok = {profile.get("country")} | set(profile.get("willing_to_relocate_countries", []))
        return "met" if countries & ok else "unmet"
    if field == "work_authorization":
        c = req.get("country")
        if c is None or c in profile.get("work_authorization", []):
            return "met"
        return "unknown" if req.get("sponsorship") in (None, True) else "unmet"
    if field == "cgpa_min":
        need, have = to_scale10(req), to_scale10(profile.get("cgpa") or {})
        if need is None or have is None:
            return "unknown"
        return "met" if have + 1e-9 >= need else "unmet"
    if field == "backlogs_allowed":
        return "met" if profile.get("active_backlogs", 0) <= req else "unmet"
    return "unknown"


def judge(label, profile):
    """{"fields": {field: verdict}, "overall": eligible|ineligible|unclear, "reasons": [...]}."""
    out, reasons = {}, []
    for f in GATING:
        req = value(label, f)
        v = field_verdict(f, req, profile, label)
        if v == "unmet" and strictness(label, f) == "preferred":
            reasons.append(f"{f}: preferred, not met")
            v = "met"
        out[f] = v
        if v != "met":
            reasons.append(f"{f}: {v}")
    if "unmet" in out.values():
        overall = "ineligible"
    elif "unknown" in out.values():
        overall = "unclear"
    else:
        overall = "eligible"
    return {"fields": out, "overall": overall, "reasons": reasons}
