"""Apply an AI cross-check to the silver labels: only changes a second, independent agent accepted or modified.
python3 -m eval.apply_crosscheck <judged.jsonl>

Each change is logged in eval/goldset/crosscheck_log.jsonl. Changed labels stay silver (verified: false) and get
"+crosscheck" in their annotator, so they are never mistaken for human-checked labels."""
import json
import sys
from pathlib import Path

GOLD = Path(__file__).resolve().parent / "goldset"


def main():
    judged = [json.loads(l) for l in open(sys.argv[1]) if l.strip()]
    path = GOLD / "silver_labels.jsonl"
    rows = [json.loads(l) for l in path.open()]
    by_id = {r["id"]: r for r in rows}
    human = {json.loads(l)["id"] for l in (GOLD / "gold_labels.jsonl").open()} if (GOLD / "gold_labels.jsonl").exists() else set()
    applied = 0
    with (GOLD / "crosscheck_log.jsonl").open("a") as log:
        for j in judged:
            if j["decision"] not in ("accept", "modify"):
                continue
            r = by_id[j["id"]]
            before = r["fields"].get(j["field"])
            r["fields"][j["field"]] = j["final"]
            if "+crosscheck" not in r.get("annotator", ""):
                r["annotator"] = r.get("annotator", "") + "+crosscheck"
            r["notes"] = (r.get("notes") or "") + f" [crosscheck {j['field']}: {j['reason']}]"
            log.write(json.dumps({"id": j["id"], "field": j["field"], "before": before, "after": j["final"],
                                  "decision": j["decision"], "reason": j["reason"],
                                  "also_human_checked": j["id"] in human}) + "\n")
            applied += 1
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    print(f"{applied} of {len(judged)} judged changes applied to {path.name}")


if __name__ == "__main__":
    main()
