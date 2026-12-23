"""Shared prompt and parsing for the distilled student (Qwen2.5-0.5B + LoRA)."""
import json
import re

from eval.schema import FIELDS

BASE_MODEL = "Qwen/Qwen2.5-0.5B-Instruct"


def base_path():
    """The local copy of the base model when it is cached, so training and prediction never need the network."""
    from pathlib import Path
    snaps = sorted((Path.home() / ".cache/huggingface/hub/models--Qwen--Qwen2.5-0.5B-Instruct/snapshots").glob("*/"))
    full = [s for s in snaps if (s / "model.safetensors").exists() or (s / "pytorch_model.bin").exists()]
    return str(full[-1]) if full else BASE_MODEL  # a folder with only the tokenizer is not a usable local copy


def chat_ids(tok, msgs):
    """Prompt token ids as a plain list. transformers 5 returns a BatchEncoding here, version 4 a list."""
    out = tok.apply_chat_template(msgs, add_generation_prompt=True, tokenize=True)
    if not isinstance(out, list):
        out = out["input_ids"]
    if hasattr(out, "tolist"):
        out = out.tolist()
    return out[0] if out and isinstance(out[0], list) else out


MAX_CHARS = 5000
SYSTEM = ("You extract job eligibility requirements. Reply with one JSON object whose keys are only the stated "
          "requirements among: " + ", ".join(FIELDS) + ". Each value is {\"value\": ..., \"strictness\": \"required\" or "
          "\"preferred\", \"span\": exact quote from the posting}. Reply {} if none are stated.")


POSTING_TOKENS = 720  # posting budget; with the system prompt and answer this stays under 1024 tokens (8 GB Mac)
KEY = re.compile(r"(?i)\b(year|yrs|experience|degree|bachelor|master|ph\.?d|mba|diploma|b\.?tech|b\.?e\b|m\.?tech|graduat|"
                 r"cgpa|gpa|percent|%|backlog|bond|service agreement|batch|fresher|entry[- ]level|intern|language|fluent|"
                 r"english|german|french|spanish|japanese|hindi|native|proficien|located|based in|remote|hybrid|onsite|"
                 r"on-site|office|relocat|visa|sponsor|authori[sz]|citizen|clearance|eligib|right to work|equivalent|"
                 r"qualif|requir|must|preferred|nice to have|bonus|plus|months?|remotely|anywhere|timezone|time zone|country|"
                 r"countries|find jobs|jobs in|jahre|erfahrung|studium|abschluss|ausbildung|kenntnisse|deutsch|englisch|"
                 r"sprache|standort|arbeitsort|homeoffice|vor ort|ans|ann[ée]es|exp[ée]rience|dipl[oô]me|langue)")


def focus(text, tok=None, budget=POSTING_TOKENS):
    """Keep the lines of a posting that can state an eligibility requirement, in their original order, within a token
    budget. Company blurbs and benefits are dropped first; the full text is kept when it already fits."""
    text = text or ""
    count = (lambda t: len(tok(t, add_special_tokens=False)["input_ids"])) if tok else (lambda t: len(t) // 4)
    if count(text) <= budget:
        return text
    lines = [l for l in re.split(r"\n+|(?<=[.;])\s+(?=[A-Z])", text) if l.strip()]
    keep, used = [], 0
    for l in lines:
        if not KEY.search(l):
            continue
        c = count(l)
        if used + c > budget:
            continue
        keep.append(l.strip()); used += c
    return "\n".join(keep)


def prompt_messages(title, text, tok=None):
    return [{"role": "system", "content": SYSTEM},
            {"role": "user", "content": f"Title: {title}\n\nPosting:\n{focus(text, tok)}"}]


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
