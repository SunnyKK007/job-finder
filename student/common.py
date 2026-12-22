"""Shared prompt and parsing for the distilled student (Qwen2.5-0.5B + LoRA)."""
import json
import re

from eval.schema import FIELDS

BASE_MODEL = "Qwen/Qwen2.5-0.5B-Instruct"
MAX_CHARS = 5000
SYSTEM = ("You extract job eligibility requirements. Reply with one JSON object whose keys are only the stated "
          "requirements among: " + ", ".join(FIELDS) + ". Each value is {\"value\": ..., \"strictness\": \"required\" or "
          "\"preferred\", \"span\": exact quote from the posting}. Reply {} if none are stated.")


def prompt_messages(title, text):
    return [{"role": "system", "content": SYSTEM},
            {"role": "user", "content": f"Title: {title}\n\nPosting:\n{(text or '')[:MAX_CHARS]}"}]


def target_json(label):
    """Compact JSON of the stated fields only, the student's training target."""
    out = {}
    for f in FIELDS:
        v = (label.get("fields") or {}).get(f)
        if v and v.get("value") is not None:
            out[f] = {"value": v["value"], "strictness": v.get("strictness", "required"), "span": v.get("span", "")}
    return json.dumps(out, ensure_ascii=False, separators=(",", ":"))


def parse(output):
    """Model output -> label dict in the eval schema. Bad JSON gives an empty label (counted as 'nothing stated')."""
    fields = {f: None for f in FIELDS}
    m = re.search(r"\{.*\}", output or "", re.S)
    try:
        obj = json.loads(m.group(0)) if m else {}
    except json.JSONDecodeError:
        obj = {}
    ok = bool(m)
    for k, v in (obj or {}).items():
        if k in fields and isinstance(v, dict) and "value" in v:
            fields[k] = {"value": v["value"], "strictness": v.get("strictness", "required"), "span": v.get("span", "")}
    return {"fields": fields, "notes": "", "annotator": "student", "verified": False, "parsed": ok}
