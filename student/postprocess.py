"""Apply the rules-v2 location policy to model predictions: an office city is a requirement only when the quoted line
says so ("must be based in", ...). Chosen on dev; writes <name>_locpolicy[_dev].jsonl next to the inputs.
python3 -m student.postprocess student"""
import copy
import json
import sys
from pathlib import Path

from eval.baseline_rules_v2 import LOC_MUST

PRED = Path(__file__).resolve().parent.parent / "eval" / "predictions"


def apply(label):
    out = copy.deepcopy(label)
    loc = (out.get("fields") or {}).get("location")
    if loc and loc.get("strictness") == "required" and not LOC_MUST.search(loc.get("span") or ""):
        loc["strictness"] = "preferred"
    return out


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else "student"
    for src, dst in ((f"{name}_dev", f"{name}_locpolicy_dev"), (name, f"{name}_locpolicy")):
        rows = [json.loads(l) for l in (PRED / f"{src}.jsonl").open()]
        with (PRED / f"{dst}.jsonl").open("w") as fh:
            for r in rows:
                fh.write(json.dumps(apply(r)) + "\n")
        print(f"wrote {dst}.jsonl ({len(rows)})")


if __name__ == "__main__":
    main()
