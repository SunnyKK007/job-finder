"""How often the AI (silver) labels were right, from a human review export.
python3 -m eval.audit ~/Downloads/review_test_<name>.jsonl

Per field the human either kept the AI label (correct), changed its value (wrong), removed it (not stated), or added
a field the AI missed. Value equality uses the benchmark's own rule (eval.metrics.same_value)."""
import json
import random
import sys

from eval.metrics import same_value
from eval.harness import read_jsonl
from eval.rules import judge
from eval.schema import FIELDS


def wilson(k, n, z=1.96):
    if not n:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return (round(c - h, 3), round(c + h, 3))


def main():
    human = [json.loads(l) for l in open(sys.argv[1])]
    silver = read_jsonl("eval/goldset/silver_labels.jsonl")
    profile = json.load(open("eval/reference_profile.json"))
    kept = changed = removed = added = 0
    by_field = {}
    verdict_same = 0
    for h in human:
        s = silver[h["id"]]
        for f in FIELDS:
            a = (s.get("fields") or {}).get(f)
            b = (h.get("fields") or {}).get(f)
            av, bv = (a or {}).get("value"), (b or {}).get("value")
            if av is None and bv is None:
                continue
            row = by_field.setdefault(f, [0, 0, 0, 0])
            if av is not None and bv is None:
                removed += 1; row[2] += 1
            elif av is None:
                added += 1; row[3] += 1
            elif same_value(f, av, bv) and (a.get("strictness") == b.get("strictness")):
                kept += 1; row[0] += 1
            else:
                changed += 1; row[1] += 1
        verdict_same += judge(s, profile)["overall"] == judge(h, profile)["overall"]
    ai = kept + changed + removed
    print(f"Postings reviewed: {len(human)}")
    print(f"AI field labels correct: {kept}/{ai} = {kept / max(ai, 1):.3f}  (95% CI {wilson(kept, ai)})")
    print(f"  changed {changed}, removed as not stated {removed}; fields the AI missed: {added}")
    print(f"Overall eligibility verdict unchanged: {verdict_same}/{len(human)} = {verdict_same / max(len(human), 1):.3f}"
          f"  (95% CI {wilson(verdict_same, len(human))})")
    print(f"{'field':26} {'kept':>5} {'changed':>8} {'removed':>8} {'added':>6}")
    for f, (k, c, r, a) in sorted(by_field.items(), key=lambda x: -sum(x[1])):
        print(f"{f:26} {k:>5} {c:>8} {r:>8} {a:>6}")


if __name__ == "__main__":
    main()
