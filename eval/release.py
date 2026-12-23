"""Build the public dataset release in release/: posting links and labels, never full posting text.

    python3 -m eval.release
Writes release/postings.csv (id, split, source, company, title, url, text_sha256), release/labels.jsonl (human-checked
gold where it exists, otherwise the AI silver label with "verified": false), and release/DATASHEET.md.
"""
import csv
import hashlib
import json
from pathlib import Path

import snapshot

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "release"


def load(p):
    p = ROOT / p
    return {json.loads(l)["id"]: json.loads(l) for l in p.read_text().splitlines() if l.strip()} if p.exists() else {}


def main():
    manifest = json.loads((ROOT / "eval/goldset/manifest.json").read_text())
    silver, gold = load("eval/goldset/silver_labels.jsonl"), load("eval/goldset/gold_labels.jsonl")
    teacher = load("eval/goldset/teacher_train.jsonl")
    OUT.mkdir(exist_ok=True)
    n = {"gold": 0, "silver": 0}
    with (OUT / "postings.csv").open("w", newline="") as fh, (OUT / "labels.jsonl").open("w") as lf:
        w = csv.writer(fh)
        w.writerow(["id", "split", "source", "company", "title", "url", "text_sha256"])
        for split in ("test", "dev", "train"):
            for r in manifest[split]:
                text = snapshot.text_of(r["text_hash"]) or ""
                w.writerow([r["id"], split, r["source"], r["company"], r["title"], r["url"],
                            hashlib.sha256(text.encode()).hexdigest()])
                lab = gold.get(r["id"]) or silver.get(r["id"]) or teacher.get(r["id"])
                if not lab:
                    continue
                kind = "gold" if r["id"] in gold else "silver"
                n[kind] += 1
                lf.write(json.dumps({"id": r["id"], "split": split, "fields": lab["fields"],
                                     "verified": kind == "gold", "annotator": lab.get("annotator", "")}) + "\n")
    (OUT / "DATASHEET.md").write_text(f"""# Entry-level eligibility requirements: datasheet

## What it is
{sum(len(manifest[s]) for s in ("test", "dev", "train"))} job postings collected on {manifest['day']} from public company
career pages and job boards, each labelled with the eligibility requirements it states (14 fields: years of
experience, internships, degree level and field, equivalent experience, graduation window, language, location, work
authorization, CGPA, batch years, backlogs, service bond, fresher signal). Every label value carries a verbatim quote
(`span`) from the posting.

## Splits
- test: {len(manifest['test'])} postings (frozen, sha256 {manifest['test_sha256'][:16]}...)
- dev: {len(manifest['dev'])} postings, train: {len(manifest['train'])} postings
- Split by company: no company in dev or train appears in test. Stratified by source. Seed {manifest['seed']}.

## Labels
- Gold (checked by a person): {n['gold']}. Silver (written by an AI model, not yet checked): {n['silver']}.
- Use `"verified": true` rows for evaluation claims. Silver rows are for training or for a first look only.
- Guideline: docs/labelling_guideline.md (v1.0, frozen before labelling).

## What is not included
- No posting text. Download it from the URL; `text_sha256` lets you check you have the same version. Postings close and
  change, so some links will stop working.
- No resumes or personal data.

## Known limits
- Mostly global tech and product roles; Indian fresher rules (CGPA, batch, backlogs, bond) are rare in this sample
  (4.8% of 500 postings in the kill test), so those fields are extracted but not benchmarked.
- Silver labels disagree among themselves in places (location inferred from salary currency by some labellers, not
  others; "desirable" years marked required by one, preferred by another).

## Licence
Labels: CC BY 4.0. Postings remain the property of the employers; only links are shared.
""")
    print(f"release/: {sum(n.values())} labels ({n['gold']} gold, {n['silver']} silver)")


if __name__ == "__main__":
    main()
