"""Inter-annotator agreement on the double-label postings: per-field agreement and Cohen's kappa on
"stated or not", plus value agreement where both stated the field.

    python3 -m eval.agreement [--a eval/goldset/gold_labels.jsonl] [--b eval/goldset/second_annotator.jsonl]
"""
import argparse
import json
from pathlib import Path

from eval.metrics import same_value
from eval.schema import FIELDS


def kappa(pairs):
    n = len(pairs)
    if not n:
        return None
    po = sum(a == b for a, b in pairs) / n
    pa, pb = sum(a for a, _ in pairs) / n, sum(b for _, b in pairs) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return round((po - pe) / (1 - pe), 3) if pe < 1 else 1.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--a", default="eval/goldset/gold_labels.jsonl")
    ap.add_argument("--b", default="eval/goldset/second_annotator.jsonl")
    args = ap.parse_args()
    load = lambda p: {json.loads(l)["id"]: json.loads(l) for l in Path(p).read_text().splitlines() if l.strip()}
    a, b = load(args.a), load(args.b)
    ids = sorted(set(a) & set(b))
    print(f"{len(ids)} postings labelled by both")
    print(f"{'field':26} {'kappa':>6} {'value agree':>12}")
    for f in FIELDS:
        pairs, both, agree = [], 0, 0
        for i in ids:
            va, vb = (a[i]["fields"] or {}).get(f), (b[i]["fields"] or {}).get(f)
            sa, sb = bool(va and va.get("value") is not None), bool(vb and vb.get("value") is not None)
            pairs.append((sa, sb))
            if sa and sb:
                both += 1
                agree += same_value(f, va["value"], vb["value"])
        print(f"{f:26} {kappa(pairs) if kappa(pairs) is not None else '-':>6} "
              f"{(f'{agree}/{both}' if both else '-'):>12}")


if __name__ == "__main__":
    main()
