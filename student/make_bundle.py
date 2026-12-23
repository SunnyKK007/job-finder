"""Pack everything the student needs into one zip for a free cloud GPU (Kaggle or Colab), so no model is trained
or run on this laptop.

    python3 -m student.make_bundle          # writes output/student_bundle.zip
Contains the code, the frozen manifest, silver and teacher labels, and the posting texts of the 800 frozen postings
(public job ads, no resumes). Results come back as results.zip; unpack it with `python3 -m student.import_results`.
"""
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILES = ["snapshot.py", "eval/__init__.py", "eval/schema.py", "eval/rules.py", "eval/metrics.py", "eval/harness.py",
         "eval/calibrate.py", "eval/reference_profile.json", "eval/goldset/manifest.json",
         "eval/goldset/silver_labels.jsonl", "eval/goldset/teacher_train.jsonl", "eval/predictions/regex.jsonl", "eval/predictions/rules_v2.jsonl",
         "student/__init__.py", "student/common.py", "student/train.py", "student/predict.py", "student/threshold.py",
         "student/run_cloud.sh"]


def main():
    manifest = json.loads((ROOT / "eval/goldset/manifest.json").read_text())
    hashes = {r["text_hash"] for k in ("test", "dev", "train") for r in manifest.get(k, [])}
    out = ROOT / "output/student_bundle.zip"
    missing = 0
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f in FILES:
            p = ROOT / f
            if p.exists():
                z.write(p, f)
        for h in sorted(hashes):
            p = ROOT / "output/history/texts" / h[:2] / f"{h}.txt.gz"
            if p.exists():
                z.write(p, f"output/history/texts/{h[:2]}/{h}.txt.gz")
            else:
                missing += 1
    print(f"wrote {out} ({out.stat().st_size / 1e6:.1f} MB), {len(hashes) - missing} posting texts, {missing} missing")


if __name__ == "__main__":
    main()
