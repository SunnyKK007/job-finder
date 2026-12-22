"""Validate a labels file against its batch: schema, every id present once, every span verbatim in the posting.

    python3 -m eval.check_labels LABELS.jsonl BATCH.jsonl
"""
import json
import sys

from eval.schema import validate


def main():
    labels = [json.loads(l) for l in open(sys.argv[1]) if l.strip()]
    batch = {json.loads(l)["id"]: json.loads(l) for l in open(sys.argv[2]) if l.strip()}
    problems = []
    seen = set()
    for lab in labels:
        i = lab.get("id")
        if i not in batch:
            problems.append(f"{i}: id not in batch")
            continue
        if i in seen:
            problems.append(f"{i}: duplicate")
        seen.add(i)
        problems += [f"{i}: {e}" for e in validate(lab, batch[i]["title"] + "\n" + batch[i]["text"])]
    problems += [f"{i}: missing" for i in batch if i not in seen]
    print("\n".join(problems) if problems else f"OK: {len(labels)} labels, all spans grounded")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
