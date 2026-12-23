"""Ranker ablation and fairness audit on real postings and resumes.

    python3 -m experiments.ranking pool  RESUME.pdf [RESUME2.pdf ...]   # build the pools to judge
    python3 -m experiments.ranking eval                                  # after experiments/relevance.jsonl exists
    python3 -m experiments.ranking fairness RESUME.pdf "Base College Name" "Base Person Name"

Pool: for each resume, the union of the top 15 postings from every ranker over the frozen test split, so each ranker is
judged on its own top results (standard pooling). Relevance: 0 poor, 1 partial, 2 good, one line per (resume, posting).
"""
import json
import sys
from pathlib import Path

import numpy as np

import snapshot
import rank
import fairness

ROOT = Path(__file__).parent
POOL_K = 15


def pdf_text(path):
    from pypdf import PdfReader
    return " ".join(p.extract_text() or "" for p in PdfReader(path).pages)


def corpus():
    m = json.loads(Path("eval/goldset/manifest.json").read_text())
    rows = m["test"]
    return rows, [f"{r['title']}. {snapshot.text_of(r['text_hash']) or ''}" for r in rows]


def pool(resumes):
    rows, docs = corpus()
    out = []
    for path in resumes:
        text = pdf_text(path)
        picked = set()
        for name, fn in rank.RANKERS.items():
            s = fn(text, docs)
            picked |= set(int(i) for i in np.argsort(-np.asarray(s))[:POOL_K])
        rid = Path(path).stem
        (ROOT / f"resume_{rid}.txt").write_text(text)
        for i in sorted(picked):
            out.append({"resume": rid, "posting": rows[i]["id"], "title": rows[i]["title"], "company": rows[i]["company"]})
        print(f"{rid}: {len(picked)} postings to judge")
    (ROOT / "pool.jsonl").write_text("".join(json.dumps(r) + "\n" for r in out))


def evaluate():
    rows, docs = corpus()
    idx = {r["id"]: k for k, r in enumerate(rows)}
    rel = [json.loads(l) for l in (ROOT / "relevance.jsonl").read_text().splitlines() if l.strip()]
    results = {}
    for rid in sorted({r["resume"] for r in rel}):
        judged = {r["posting"]: r["relevance"] for r in rel if r["resume"] == rid}
        ids = [i for i in judged if i in idx]
        text = (ROOT / f"resume_{rid}.txt").read_text()
        results[rid] = rank.evaluate(text, [docs[idx[i]] for i in ids], [judged[i] for i in ids])
    (ROOT / "ranking_results.json").write_text(json.dumps(results, indent=1))
    names = list(rank.RANKERS)
    print(f"{'ranker':15} {'NDCG@10':>8} {'PMR@10':>7} {'ms/1k':>9} {'tau':>6}")
    for n in names:
        vals = [results[r][n] for r in results]
        mean = lambda k: sum(v[k] for v in vals) / len(vals)
        print(f"{n:15} {mean('ndcg@10'):>8.3f} {mean('poor_match_rate@10'):>7.3f} {mean('ms_per_1k_pairs'):>9.0f} "
              f"{mean('order_kendall_tau'):>6.3f}")


def run_fairness(path, base_college, base_name, rankers=None):
    rows, docs = corpus()
    text = pdf_text(path)
    if base_college not in text or base_name not in text:
        sys.exit("base college or name not found verbatim in the resume text")
    out = {n: fairness.audit(text, docs, fn, base_college, base_name) for n, fn in rank.RANKERS.items()
           if not rankers or n in rankers}
    (ROOT / "fairness_results.json").write_text(json.dumps(out, indent=1, default=float))
    for n, rows_ in out.items():
        for r in rows_:
            print(f"{n:15} {r['pair']:32} delta {r['mean_delta_sd']:+.3f} SD  CI {r['ci95']}  exposure gap@20 {r['exposure_gap@20']:.2f}")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "pool":
        pool(sys.argv[2:])
    elif cmd == "eval":
        evaluate()
    elif cmd == "fairness":
        run_fairness(*sys.argv[2:5], rankers=sys.argv[5].split(",") if len(sys.argv) > 5 else None)
