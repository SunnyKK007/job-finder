"""Write regex baseline predictions for a split: eval/predictions/regex.jsonl (test) or regex_<split>.jsonl."""
import json
import sys
from pathlib import Path

import snapshot
from eval.baseline_regex import predict


def main():
    split = sys.argv[1] if len(sys.argv) > 1 else "test"
    rows = json.loads(Path("eval/goldset/manifest.json").read_text())[split]
    out = Path("eval/predictions") / ("regex.jsonl" if split == "test" else f"regex_{split}.jsonl")
    out.parent.mkdir(exist_ok=True)
    with out.open("w") as fh:
        for r in rows:
            lab = predict(r["title"], snapshot.text_of(r["text_hash"]) or "")
            lab["id"] = r["id"]
            fh.write(json.dumps(lab) + "\n")
    print(f"wrote {out} ({len(rows)} postings)")


if __name__ == "__main__":
    main()
