"""Requirement cards: each requirement a posting states, with its verdict for the user's profile and the quoted line.

The extractor is pluggable: the regex baseline today, the distilled student model once it beats the baseline on the
frozen test set (see eval/harness.py).
"""
import re
import json
from pathlib import Path

from eval.baseline_regex import predict as regex_predict
from eval.rules import judge

ROOT = Path(__file__).parent
LABELS = {"years_experience": "Experience", "degree_level": "Degree level", "degree_field": "Degree subject",
          "graduation_window": "Graduation year", "language": "Language", "location": "Location",
          "work_authorization": "Work permit", "cgpa_min": "CGPA / percentage", "batch_years": "Batch",
          "backlogs_allowed": "Backlogs", "bond": "Service bond"}


def load_profile():
    p = ROOT / "eligibility_profile.json"
    return json.loads((p if p.exists() else ROOT / "eval" / "reference_profile.json").read_text())


def describe(field, v):
    if field == "years_experience":
        return f"{v.get('min')}{'-' + str(v['max']) if v.get('max') else '+'} years"
    if field == "cgpa_min":
        return f"{v['value']}{'%' if v.get('scale') == 100 else ' / ' + str(v.get('scale', 10))}"
    if field == "backlogs_allowed":
        return "No active backlogs" if v == 0 else f"Up to {v}"
    if field == "bond":
        return f"{v.get('months')} months"
    if field == "graduation_window":
        return f"{v.get('from') or 'up to'}{'-' if v.get('from') else ' '}{v.get('to') or ''}".strip()
    if isinstance(v, list):
        return ", ".join(str(x).title() for x in v)
    return str(v)


def requirements(title, text, profile=None, extractor=regex_predict):
    profile = profile or load_profile()
    label = extractor(title, text)
    verdicts = judge(label, profile)["fields"]
    out = []
    for field, name in LABELS.items():
        v = label["fields"].get(field)
        if not v or v.get("value") is None:
            continue
        verdict = verdicts.get(field, "unknown")
        if v.get("strictness") == "preferred" and verdict == "met":
            verdict = "preferred"
        out.append({"label": name, "value": describe(field, v["value"]), "verdict": verdict,
                    "strictness": v.get("strictness", "required"), "quote": re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", v.get("span") or "")).strip()[:200]})
    return out
