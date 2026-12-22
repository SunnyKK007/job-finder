"""The label format for the eligibility benchmark. See docs/labelling_guideline.md."""

FIELDS = [
    "years_experience", "internships_count", "degree_level", "degree_field", "equivalent_experience_ok",
    "graduation_window", "language", "location", "work_authorization", "cgpa_min", "batch_years",
    "backlogs_allowed", "bond", "fresher_signal",
]
# Fields that can make a candidate ineligible. The others only add context.
GATING = ["years_experience", "degree_level", "degree_field", "graduation_window", "language", "location",
          "work_authorization", "cgpa_min", "batch_years", "backlogs_allowed"]
INDIA_FIELDS = ["cgpa_min", "batch_years", "backlogs_allowed", "bond"]
STRICTNESS = ("required", "preferred")
VERDICTS = ("met", "unmet", "unknown")


def empty_label(posting_id):
    return {"id": posting_id, "fields": {f: None for f in FIELDS}, "notes": "", "annotator": "", "verified": False}


def validate(label, text=None):
    """Problems with one label, as a list of strings. An empty list means it is well-formed."""
    errs = []
    fields = label.get("fields") or {}
    for f in FIELDS:
        if f not in fields:
            errs.append(f"missing field {f}")
    for f, v in fields.items():
        if f not in FIELDS:
            errs.append(f"unknown field {f}")
            continue
        if v is None:
            continue
        if not isinstance(v, dict) or "value" not in v:
            errs.append(f"{f}: expected {{value, strictness, span}}")
            continue
        if v.get("value") is not None:
            if v.get("strictness", "required") not in STRICTNESS:
                errs.append(f"{f}: bad strictness {v.get('strictness')!r}")
            span = v.get("span") or ""
            if not span:
                errs.append(f"{f}: value without a span")
            elif text is not None and norm(span) not in norm(text):
                errs.append(f"{f}: span not found in the posting")
    return errs


def norm(s):
    return " ".join(str(s).lower().split())


def value(label, field):
    v = (label.get("fields") or {}).get(field)
    return None if not v else v.get("value")


def strictness(label, field):
    v = (label.get("fields") or {}).get(field)
    return (v or {}).get("strictness", "required")
