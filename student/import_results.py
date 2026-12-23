"""Unpack results.zip from the cloud GPU run into this repo (predictions, runs, adapter).

    python3 -m student.import_results ~/Downloads/results.zip
Only paths under eval/predictions, eval/runs and student/lora are accepted.
"""
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ALLOWED = ("eval/predictions/", "eval/runs/", "student/lora/")


def main():
    with zipfile.ZipFile(sys.argv[1]) as z:
        n = 0
        for name in z.namelist():
            if not name.startswith(ALLOWED) or ".." in name or name.endswith("/"):
                continue
            dest = ROOT / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(z.read(name))
            n += 1
    print(f"imported {n} files")


if __name__ == "__main__":
    main()
