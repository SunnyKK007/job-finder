"""A fixed entry-level job pool for the synthetic-student ranking test.

    python3 -m experiments.fresher_pool           ->  experiments/fresher_corpus.jsonl (300 postings, seed 2027)
    python3 -m experiments.fresher_pool --india   ->  experiments/fresher_india_corpus.jsonl (India-located only)

Entry level = the title says intern / graduate / junior / trainee / entry / associate / new grad, or the posting asks
for at most 1 year of experience, or the existing rules see a fresher signal. Benchmark postings are excluded so the
labelling test set stays separate."""
import glob
import gzip
import json
import random
import re
from pathlib import Path

import eligibility as E
import snapshot

ROOT = Path(__file__).resolve().parent
TITLE = re.compile(r"\b(intern(ship)?|graduate|grad|junior|jr\.?|trainee|entry|associate|apprentice|fresher|campus|"
                   r"analyst i\b|engineer i\b|level 1)\b", re.I)
SENIOR = re.compile(r"\b(senior|sr\.?|staff|principal|lead|head|director|manager|vp|chief)\b", re.I)


INDIA = re.compile(r"india|bengaluru|bangalore|hyderabad|pune|mumbai|delhi|gurgaon|gurugram|noida|chennai|kolkata|ahmedabad|coimbatore|kochi|jaipur|chandigarh|indore|vizag|visakhapatnam|thiruvananthapuram|mysore|nagpur|vadodara|bhubaneswar", re.I)


def main(n=300, seed=2027, india_only=False):
    day = sorted(glob.glob(str(ROOT.parent / "output/history/2*.jsonl.gz")))[-1]
    rows = [json.loads(l) for l in gzip.open(day, "rt")]
    m = json.loads((ROOT.parent / "eval/goldset/manifest.json").read_text())
    bench = {r["id"] for k in ("train", "dev", "test") for r in m[k]}
    seen, pool = set(), []
    for r in rows:
        if r["id"] in bench or r["text_hash"] in seen or SENIOR.search(r["title"]):
            continue
        if india_only and not INDIA.search(r.get("location") or ""):
            continue
        text = snapshot.text_of(r["text_hash"])
        if not text or len(text) < 400:
            continue
        a = E.assess(r["title"], text)
        if TITLE.search(r["title"]) or a["fresher"] or (a["req_min"] is not None and a["req_min"] <= 1):
            seen.add(r["text_hash"])
            pool.append({k: r.get(k) for k in ("id", "title", "company", "location", "source", "url", "text_hash")})
    random.Random(seed).shuffle(pool)
    pool = sorted(pool[:n], key=lambda r: r["id"])
    out = "fresher_india_corpus.jsonl" if india_only else "fresher_corpus.jsonl"
    (ROOT / out).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in pool))
    india = sum(1 for r in pool if INDIA.search(r.get("location") or ""))
    print(f"{len(pool)} entry-level postings from {day.split('/')[-1]} ({india} in India) -> experiments/{out}")


if __name__ == "__main__":
    import sys
    main(india_only="--india" in sys.argv)
