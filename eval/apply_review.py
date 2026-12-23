"""Merge an exported review file into the gold set.

    python3 -m eval.apply_review ~/Downloads/review_test_<name>.jsonl
Checked labels go to eval/goldset/gold_labels.jsonl (verified: true), replacing any earlier check of the same posting.
Blind files (second annotator) go to eval/goldset/second_annotator.jsonl and never into gold; score them with
python3 -m eval.agreement.
"""
import json
import sys
from pathlib import Path

from eval.schema import FIELDS

ROOT = Path(__file__).resolve().parent.parent


def load(path):
    p = Path(path)
    return {json.loads(l)["id"]: json.loads(l) for l in p.read_text().splitlines() if l.strip()} if p.exists() else {}


def main():
    new = load(sys.argv[1])
    blind = any(r.get("blind") for r in new.values())
    dest = ROOT / "eval/goldset" / ("second_annotator.jsonl" if blind else "gold_labels.jsonl")
    cur = load(dest)
    for i, r in new.items():
        r["fields"] = {f: (r.get("fields") or {}).get(f) for f in FIELDS}
        r["verified"] = True
        cur[i] = r
    dest.write_text("".join(json.dumps(r) + "\n" for r in cur.values()))
    print(f"{len(new)} checked postings -> {dest} (now {len(cur)})")


if __name__ == "__main__":
    main()
