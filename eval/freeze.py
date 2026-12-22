"""Freeze the test set: 300 postings (plus 100 dev and 400 train) from one snapshot day, stratified by source, split by company.

Writes eval/goldset/manifest.json with the ids, the day, the seed and a sha256 over the sorted ids. Re-running with the
same day and seed reproduces the same hash; `python3 -m eval.freeze --check` verifies it.
"""
import hashlib, json, random, sys
from collections import defaultdict
from pathlib import Path
import snapshot

OUT = Path(__file__).parent / "goldset"
N_TEST, N_DEV, N_TRAIN, N_DOUBLE, SEED, MIN_LEN = 300, 100, 400, 50, 2027, 300


def digest(ids):
    return hashlib.sha256("\n".join(sorted(ids)).encode()).hexdigest()


def draw(rows, n, rng):
    by = defaultdict(list)
    for r in rows:
        by[r["source"]].append(r)
    total = len(rows)
    quota = {s: max(1, round(n * len(v) / total)) for s, v in by.items()}
    while sum(quota.values()) > n:
        quota[max(quota, key=quota.get)] -= 1
    picked = []
    for s, v in sorted(by.items()):
        rng.shuffle(v)
        picked += v[:quota[s]]
    return picked


def build(day=None):
    day = day or snapshot.days()[-1]
    rows = [r for r in snapshot.load(day) if r.get("text_len", 0) >= MIN_LEN]
    rng = random.Random(SEED)
    companies = sorted({r["company"] for r in rows})
    rng.shuffle(companies)
    # Split by company so the dev set never shares a company with the test set.
    dev_cos = set(companies[: max(1, len(companies) // 5)])
    test = draw([r for r in rows if r["company"] not in dev_cos], N_TEST, rng)
    dev = draw([r for r in rows if r["company"] in dev_cos], N_DEV, rng)
    dev_set = {r["id"] for r in dev}
    # Training postings for the distilled student come from the dev companies too, never from test companies.
    train = draw([r for r in rows if r["company"] in dev_cos and r["id"] not in dev_set], N_TRAIN, rng)
    test_ids = [r["id"] for r in test]
    double = sorted(rng.sample(test_ids, N_DOUBLE))
    meta = lambda r: {k: r[k] for k in ("id", "url", "source", "company", "title", "text_hash")}
    return {"day": day, "seed": SEED, "min_text_len": MIN_LEN,
            "test": [meta(r) for r in test], "dev": [meta(r) for r in dev], "train": [meta(r) for r in train],
            "double_ids": double,
            "test_sha256": digest(test_ids), "dev_sha256": digest([r["id"] for r in dev])}


def main():
    OUT.mkdir(exist_ok=True)
    path = OUT / "manifest.json"
    if "--check" in sys.argv:
        m = json.loads(path.read_text())
        ok = digest([r["id"] for r in m["test"]]) == m["test_sha256"]
        print("test set hash", "OK" if ok else "MISMATCH")
        sys.exit(0 if ok else 1)
    if path.exists() and "--force" not in sys.argv:
        sys.exit("manifest.json exists and is frozen; pass --force only to start a new benchmark version")
    m = build(sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("-") else None)
    path.write_text(json.dumps(m, indent=1))
    srcs = defaultdict(int)
    for r in m["test"]:
        srcs[r["source"]] += 1
    print(f"Froze {len(m['test'])} test, {len(m['dev'])} dev, {len(m['train'])} train postings from {m['day']}")
    print("test sha256", m["test_sha256"])
    print("by source", dict(sorted(srcs.items(), key=lambda x: -x[1])))


if __name__ == "__main__":
    main()
