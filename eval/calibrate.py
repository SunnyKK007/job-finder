"""Turn a model's field verdicts into a calibrated P(ineligible), fitted on the dev split, applied to the test split.

Raw score: required gating fields judged unmet, counting a field fully when its quoted span is really in the posting and
half when it is not. Isotonic regression maps the score to a probability. The job is hidden only if P > 0.95.

    python3 -m eval.calibrate student        # reads eval/predictions/student_dev.jsonl and student.jsonl
"""
import json
import sys
from pathlib import Path

import snapshot
from eval.harness import read_jsonl
from eval.rules import judge
from eval.schema import GATING, norm

ROOT = Path(__file__).parent


def raw_score(label, profile, text):
    v = judge(label, profile)["fields"]
    s = 0.0
    for f in GATING:
        if v.get(f) == "unmet":
            span = ((label.get("fields") or {}).get(f) or {}).get("span") or ""
            s += 1.0 if span and norm(span) in norm(text) else 0.5
    return s


def fit(xs, ys):
    from sklearn.isotonic import IsotonicRegression
    return IsotonicRegression(y_min=0.0, y_max=1.0, out_of_bounds="clip").fit(xs, ys)


def main():
    name = sys.argv[1]
    gold_path = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "goldset" / "labels.jsonl"
    profile = json.loads((ROOT / "reference_profile.json").read_text())
    manifest = json.loads((ROOT / "goldset" / "manifest.json").read_text())
    text = {r["id"]: snapshot.text_of(r["text_hash"]) or "" for k in ("dev", "test") for r in manifest[k]}
    gold = read_jsonl(gold_path)
    dev_pred = read_jsonl(ROOT / "predictions" / f"{name}_dev.jsonl")
    ids = [i for i in dev_pred if i in gold]
    xs = [raw_score(dev_pred[i], profile, text[i]) for i in ids]
    ys = [int(judge(gold[i], profile)["overall"] == "ineligible") for i in ids]
    iso = fit(xs, ys)
    test_path = ROOT / "predictions" / f"{name}.jsonl"
    test_pred = read_jsonl(test_path)
    with test_path.open("w") as fh:
        for i, lab in test_pred.items():
            lab["p_ineligible"] = float(iso.predict([raw_score(lab, profile, text.get(i, ""))])[0])
            fh.write(json.dumps(lab) + "\n")
    table = sorted(set(xs))
    print(f"Fitted on {len(ids)} dev postings. Score -> P(ineligible):",
          {s: round(float(iso.predict([s])[0]), 3) for s in table})


if __name__ == "__main__":
    main()
