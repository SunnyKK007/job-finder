"""Week-1 kill test: do the postings actually state fresher eligibility rules?

Draws a random sample (default 500) from the latest daily history, stratified by source, and counts
how many postings mention each rule. This is a keyword count, an upper-bound estimate meant to decide
whether the eligibility benchmark is worth building; the real test set is labelled by hand later.

Pass rule (decided in the competitor analysis): at least 15% of sampled postings mention at least one
India-fresher rule (CGPA/percentage, batch/passing year, backlogs, bond), and each field reported with
F1 appears at least 40 times.

Run:  python3 killtest.py [sample_size] [seed]
"""
import json, random, re, sys
from collections import Counter, defaultdict

import snapshot

INDIA_FIELDS = {
    "cgpa_or_percentage": r"\b(c?gpa|cpi|sgpa)\b|\d{2}\s?%\s*(marks|aggregate|throughout|in (10th|12th|graduation|all))"
                          r"|\b(aggregate|throughout)\b[^.]{0,40}\d{2}\s?%|\bpercentage\b",
    "batch_or_passing_year": r"\b(batch|passing out|passed out|pass[- ]?out|year of passing|graduat\w*)\b[^.]{0,40}\b20[12]\d\b"
                             r"|\b20[12]\d\b[^.]{0,20}\b(batch|pass[- ]?outs?|graduates)\b",
    "backlogs": r"\bbacklogs?\b|\barrears?\b|\bkt\b",
    "bond": r"\b(service )?(bond|agreement)\b[^.]{0,60}\b(year|month|lakh|lpa|years)\b|\bbond\b",
}
GENERAL_FIELDS = {
    "years_experience": r"\b\d+\s*\+?\s*(-|to)?\s*\d*\s*\+?\s*years?\b[^.]{0,40}\bexperience\b|\bexperience\b[^.]{0,30}\b\d+\s*\+?\s*years?\b",
    "degree": r"\b(b\.?\s?tech|b\.?e\.?|bachelor'?s?|master'?s?|m\.?\s?tech|mba|ph\.?d|degree)\b",
    "graduation_window": r"\b(graduat\w*|class of|grads?)\b[^.]{0,40}\b20[12]\d\b",
    "language": r"\b(fluent|fluency|proficien\w*|business[- ]level|native)\b[^.]{0,30}\b(english|japanese|german|french|dutch|spanish|hindi)\b",
}
PASS_SHARE, MIN_FIELD = 0.15, 40


def main():
    size = int(sys.argv[1]) if len(sys.argv) > 1 else 500
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 2027
    days = snapshot.days()
    if not days:
        sys.exit("No history yet. Run finder.py once to create today's snapshot.")
    rows = [r for r in snapshot.load(days[-1]) if r["text_len"] >= 300]
    by_src = defaultdict(list)
    for r in rows:
        by_src[r["source"]].append(r)
    rng = random.Random(seed)
    sample = []
    for src, items in sorted(by_src.items()):  # proportional allocation, at least 1 per source
        k = max(1, round(size * len(items) / len(rows)))
        sample += rng.sample(items, min(k, len(items)))
    rng.shuffle(sample)
    sample = sample[:size]

    counts, any_india, examples = Counter(), 0, defaultdict(list)
    for r in sample:
        text = snapshot.text_of(r["text_hash"]).lower()
        hit = False
        for field, pat in {**INDIA_FIELDS, **GENERAL_FIELDS}.items():
            m = re.search(pat, text)
            if m:
                counts[field] += 1
                hit |= field in INDIA_FIELDS
                if len(examples[field]) < 3:
                    examples[field].append(f"{r['company']}: ...{text[max(0, m.start() - 40):m.end() + 40]}...")
        any_india += hit

    n = len(sample)
    share = any_india / n if n else 0
    print(f"Kill test on {n} postings from {days[-1]} ({len(by_src)} sources, seed {seed})\n")
    print(f"{'Field':28} {'Postings':>8} {'Share':>7}")
    for group, fields in (("India fresher rules", INDIA_FIELDS), ("General requirements", GENERAL_FIELDS)):
        print(f"-- {group}")
        for f in fields:
            print(f"{f:28} {counts[f]:>8} {counts[f] / n:>7.1%}")
    print(f"\nAt least one India fresher rule: {any_india} of {n} ({share:.1%})")
    frequent = [f for f in INDIA_FIELDS if counts[f] >= MIN_FIELD]
    if share >= PASS_SHARE and len(frequent) == len(INDIA_FIELDS):
        verdict = "PASS"
    elif share >= PASS_SHARE:
        verdict = f"PARTIAL PASS (benchmark only: {', '.join(frequent) or 'none'})"
    else:
        verdict = "FAIL: add fresher-heavy official sources and re-run"
    print(f"Verdict: {verdict}")
    print("Note: keyword counts over-count (e.g. 'percentage' in other senses); confirm by hand before labelling.")
    out = snapshot.HIST / f"killtest_{days[-1]}.json"
    out.write_text(json.dumps({"day": days[-1], "n": n, "seed": seed, "counts": counts,
                               "india_share": share, "verdict": verdict, "examples": examples,
                               "sample_ids": [r["id"] for r in sample]}, indent=1, ensure_ascii=False))
    print(f"Saved {out.relative_to(snapshot.HIST.parent.parent)}")


if __name__ == "__main__":
    main()
