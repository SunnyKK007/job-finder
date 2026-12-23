"""Write rule-baseline predictions: python3 -m eval.run_baseline [split] [regex|rules_v2].
Output: eval/predictions/<name>.jsonl (test) or <name>_<split>.jsonl."""
import importlib
import json
import sys
from pathlib import Path

import snapshot


def main():
    split = sys.argv[1] if len(sys.argv) > 1 else "test"
    name = sys.argv[2] if len(sys.argv) > 2 else "regex"
    predict = importlib.import_module("eval.baseline_regex" if name == "regex" else f"eval.baseline_{name}").predict
    rows = json.loads(Path("eval/goldset/manifest.json").read_text())[split]
    out = Path("eval/predictions") / (f"{name}.jsonl" if split == "test" else f"{name}_{split}.jsonl")
    out.parent.mkdir(exist_ok=True)
    with out.open("w") as fh:
        for r in rows:
            lab = predict(r["title"], snapshot.text_of(r["text_hash"]) or "")
            lab["id"] = r["id"]
            fh.write(json.dumps(lab) + "\n")
    print(f"wrote {out} ({len(rows)} postings)")


if __name__ == "__main__":
    main()
