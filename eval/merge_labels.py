"""Collect checked label batches into eval/goldset/silver_labels.jsonl (test + dev) and teacher_train.jsonl (train)."""
import json
from pathlib import Path

SRC = Path("output/annotation/labels")
OUT = Path("eval/goldset")


def main():
    split_of = {r["id"]: k for k in ("test", "dev", "train")
                for r in json.loads((OUT / "manifest.json").read_text())[k]}
    silver, train = {}, {}
    for f in sorted(SRC.glob("*.jsonl")):
        for line in f.read_text().splitlines():
            if line.strip():
                lab = json.loads(line)
                (train if split_of.get(lab["id"]) == "train" else silver)[lab["id"]] = lab
    (OUT / "silver_labels.jsonl").write_text("".join(json.dumps(v) + "\n" for v in silver.values()))
    (OUT / "teacher_train.jsonl").write_text("".join(json.dumps(v) + "\n" for v in train.values()))
    n_test = sum(split_of.get(i) == "test" for i in silver)
    print(f"silver: {n_test} test + {len(silver) - n_test} dev; teacher train: {len(train)}")


if __name__ == "__main__":
    main()
