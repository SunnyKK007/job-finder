"""Write postings of one split into batch files for annotators (human or LLM), without any model predictions.

    python3 -m eval.export_batches test 25 /path/to/outdir
"""
import json
import sys
from pathlib import Path

import snapshot


def main():
    split, size, out = sys.argv[1], int(sys.argv[2]), Path(sys.argv[3])
    out.mkdir(parents=True, exist_ok=True)
    rows = json.loads(Path("eval/goldset/manifest.json").read_text())[split]
    for b in range(0, len(rows), size):
        with (out / f"{split}_{b // size:03d}.jsonl").open("w") as fh:
            for r in rows[b:b + size]:
                fh.write(json.dumps({"id": r["id"], "title": r["title"], "company": r["company"],
                                     "text": snapshot.text_of(r["text_hash"]) or ""}, ensure_ascii=False) + "\n")
    print(f"{len(rows)} postings in {(len(rows) + size - 1) // size} batches at {out}")


if __name__ == "__main__":
    main()
