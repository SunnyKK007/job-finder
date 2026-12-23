"""Ranker ablation and fairness audit on real postings and resumes.

    python3 -m experiments.ranking pool  RESUME.pdf [RESUME2.pdf ...]   # build the pools to judge
    python3 -m experiments.ranking eval                                  # after experiments/relevance.jsonl exists
    python3 -m experiments.ranking fairness RESUME.pdf "Base College Name" "Base Person Name"

Synthetic students (experiments/synthetic_resumes, written by an AI agent) on the entry-level pool
(experiments/fresher_corpus.jsonl): set JF_CORPUS=fresher, pass .txt resumes, and use fairness_all.
    JF_CORPUS=fresher python3 -m experiments.ranking pool experiments/synthetic_resumes/synth_*.txt
    JF_CORPUS=fresher python3 -m experiments.ranking eval
    JF_CORPUS=fresher python3 -m experiments.ranking fairness_all bm25,embeddings,hybrid

Pool: for each resume, the union of the top 15 postings from every ranker over the frozen test split, so each ranker is
judged on its own top results (standard pooling). Relevance: 0 poor, 1 partial, 2 good, one line per (resume, posting).
"""
import json
import os
import re
import sys
from pathlib import Path

import numpy as np

import snapshot
import rank
import fairness

ROOT = Path(__file__).parent
POOL_K = 15
CORPUS = os.environ.get("JF_CORPUS", "test")
SUFFIX = "" if CORPUS == "test" else f"_{CORPUS}"


def pdf_text(path):
    from pypdf import PdfReader
    return " ".join(p.extract_text() or "" for p in PdfReader(path).pages)


def resume_text(path):
    return Path(path).read_text() if str(path).endswith(".txt") else pdf_text(path)


def corpus():
    if CORPUS.startswith("fresher"):
        rows = [json.loads(l) for l in (ROOT / f"{CORPUS}_corpus.jsonl").read_text().splitlines() if l.strip()]
    else:
        rows = json.loads(Path("eval/goldset/manifest.json").read_text())["test"]
    return rows, [f"{r['title']}. {snapshot.text_of(r['text_hash']) or ''}" for r in rows]


def pool(resumes):
    rows, docs = corpus()
    out = []
    for path in resumes:
        text = resume_text(path)
        picked = set()
        for name, fn in rank.RANKERS.items():
            s = fn(text, docs)
            picked |= set(int(i) for i in np.argsort(-np.asarray(s))[:POOL_K])
        rid = Path(path).stem
        (ROOT / f"resume_{rid}.txt").write_text(text)
        for i in sorted(picked):
            out.append({"resume": rid, "posting": rows[i]["id"], "title": rows[i]["title"], "company": rows[i]["company"]})
        print(f"{rid}: {len(picked)} postings to judge")
    (ROOT / f"pool{SUFFIX}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in out))


def evaluate():
    rows, docs = corpus()
    idx = {r["id"]: k for k, r in enumerate(rows)}
    rel = [json.loads(l) for l in (ROOT / f"relevance{SUFFIX}.jsonl").read_text().splitlines() if l.strip()]
    results = {}
    for rid in sorted({r["resume"] for r in rel}):
        judged = {r["posting"]: r["relevance"] for r in rel if r["resume"] == rid}
        ids = [i for i in judged if i in idx]
        text = (ROOT / f"resume_{rid}.txt").read_text()
        results[rid] = rank.evaluate(text, [docs[idx[i]] for i in ids], [judged[i] for i in ids])
    (ROOT / f"ranking_results{SUFFIX}.json").write_text(json.dumps(results, indent=1))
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


def fairness_all(rankers):
    """College-tier and name swaps on every synthetic resume. The email line is dropped so the name is the only
    gender cue left; the college is the text before " | " on the line after the degree."""
    rows, docs = corpus()
    out = {}
    for path in sorted((ROOT / "synthetic_resumes").glob("synth_*.txt")):
        lines = [l for l in path.read_text().splitlines() if not l.lower().startswith("email")]
        name = lines[0].strip()
        college = next(lines[i + 1].split(" | ")[0].strip() for i, l in enumerate(lines)
                       if re.match(r"(b\.|bachelor|b\.sc|b\.tech|b\.e\.)", l.strip(), re.I) and i + 1 < len(lines))
        text = "\n".join(lines)
        out[path.stem] = {n: fairness.audit(text, docs, fn, college, name) for n, fn in rank.RANKERS.items() if n in rankers}
    (ROOT / f"fairness_results{SUFFIX}.json").write_text(json.dumps(out, indent=1, default=float))
    for n in rankers:
        for pair in [r["pair"] for r in next(iter(out.values()))[n]]:
            d = [next(r for r in out[k][n] if r["pair"] == pair) for k in out]
            mean = sum(x["mean_delta_sd"] for x in d) / len(d)
            gap = sum(x["exposure_gap@20"] for x in d) / len(d)
            off = sum(1 for x in d if not (x["ci95"][0] <= 0 <= x["ci95"][1]))
            print(f"{n:12} {pair:32} mean delta {mean:+.3f} SD, exposure gap@20 {gap:.2f}, "
                  f"{off}/{len(d)} resumes with CI excluding 0")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "pool":
        pool(sys.argv[2:])
    elif cmd == "eval":
        evaluate()
    elif cmd == "fairness_all":
        fairness_all(sys.argv[2].split(","))
    elif cmd == "fairness":
        run_fairness(*sys.argv[2:5], rankers=sys.argv[5].split(",") if len(sys.argv) > 5 else None)
