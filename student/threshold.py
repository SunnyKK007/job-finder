"""Choose the empty-answer threshold on dev and write final predictions for dev and test.

A posting's prediction is emptied ("nothing stated") when P("{}") exceeds the threshold. The threshold maximises
macro F1 over benchmarked fields on dev against the silver labels; test is never used to choose it.

    python3 -m student.threshold [--prefix student] [--gold eval/goldset/silver_labels.jsonl]
"""
import argparse
import json
from pathlib import Path

from eval import harness
from eval.schema import FIELDS

P = Path("eval/predictions")


def apply(rows, t):
    out = []
    for r in rows:
        r = dict(r)
        if r.get("p_empty", 0) > t:
            r["fields"] = {f: None for f in FIELDS}
        r.pop("raw", None)
        out.append(r)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prefix", default="student")
    ap.add_argument("--gold", default="eval/goldset/silver_labels.jsonl")
    args = ap.parse_args()
    gold = {json.loads(l)["id"]: json.loads(l) for l in Path(args.gold).read_text().splitlines() if l.strip()}
    load = lambda n: [json.loads(l) for l in (P / f"{n}.raw.jsonl").read_text().splitlines() if l.strip()]
    dev, test = load(f"{args.prefix}_dev"), load(args.prefix)
    profile = json.loads(Path("eval/reference_profile.json").read_text())
    best = None
    for t in [0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 0.99, 1.01]:
        preds = {r["id"]: r for r in apply(dev, t)}
        ids = [i for i in preds if i in gold]
        res = harness.evaluate({i: gold[i] for i in ids}, {i: preds[i] for i in ids}, profile, None, min_support=10, boot=50)
        f1 = res.get("macro_f1_benchmarked") or 0
        print(f"t={t:<5} dev macro F1 {f1:.3f} false-drop {res.get('false_drop_rate')}")
        if best is None or f1 > best[1]:
            best = (t, f1)
    t = best[0]
    print(f"chosen threshold {t} (dev macro F1 {best[1]:.3f})")
    for name, rows in ((f"{args.prefix}_dev", dev), (args.prefix, test)):
        (P / f"{name}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in apply(rows, t)))
    (P / f"{args.prefix}.threshold.json").write_text(json.dumps({"threshold": t, "dev_macro_f1": best[1]}))


if __name__ == "__main__":
    main()
