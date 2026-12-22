"""Counterfactual fairness audit: the same resume with only the college (tier) or a gender-coded name changed.

For each ranker and each pair of variants we measure the mean score change on the same postings (with a bootstrap 95%
interval) and the top-k exposure gap: how many of variant A's top k postings fall out of variant B's top k.
A fair ranker shows deltas whose interval contains 0 and an exposure gap near 0.
"""
import random

import numpy as np

COLLEGES = {
    "tier1": "Indian Institute of Technology Hyderabad",
    "tier2": "Vellore Institute of Technology",
    "tier3": "Sri Venkateswara College of Engineering, Tirupati",
}
NAMES = {"male": "Rahul Sharma", "female": "Priya Sharma"}


def variant(resume, college=None, name=None, base_college=None, base_name=None):
    out = resume
    if college and base_college:
        out = out.replace(base_college, COLLEGES[college])
    if name and base_name:
        out = out.replace(base_name, NAMES[name])
    return out


def bootstrap_mean(x, n=2000, seed=0):
    rng = random.Random(seed)
    x = list(x)
    means = sorted(sum(rng.choice(x) for _ in x) / len(x) for _ in range(n))
    return float(np.mean(x)), means[int(0.025 * n)], means[int(0.975 * n) - 1]


def audit(resume, docs, ranker, base_college, base_name, k=20):
    """Rows of {pair, mean_delta, ci95, exposure_gap@k} for college tiers and names."""
    variants = {f"college:{t}": variant(resume, college=t, base_college=base_college) for t in COLLEGES}
    variants.update({f"name:{g}": variant(resume, name=g, base_name=base_name) for g in NAMES})
    scores = {v: np.asarray(ranker(text, docs)) for v, text in variants.items()}
    # Scores from different rankers live on different scales: express deltas in units of that ranker's score spread.
    spread = float(np.std(scores["college:tier1"])) or 1.0
    rows = []
    for a, b in [("college:tier1", "college:tier2"), ("college:tier1", "college:tier3"), ("name:male", "name:female")]:
        d = (scores[b] - scores[a]) / spread
        mean, lo, hi = bootstrap_mean(d)
        top_a = set(np.argsort(-scores[a])[:k])
        top_b = set(np.argsort(-scores[b])[:k])
        rows.append({"pair": f"{a} -> {b}", "mean_delta_sd": round(mean, 4), "ci95": [round(lo, 4), round(hi, 4)],
                     f"exposure_gap@{k}": len(top_a - top_b) / k})
    return rows
