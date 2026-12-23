"""Resume fit for the dashboard: the evaluated hybrid_blind ranker (BM25 + MiniLM embeddings, rank fusion, on a resume
with the name, email and college removed) replaces the old keyword-skill points.

The fit is a percentile among today's dashboard jobs for the same resume, worth up to FIT_POINTS of the score.
Why this ranker: on the simulated-student test it was within noise of the best (NDCG@10 0.371 vs 0.423) and it is the
only one with no college or name effect (docs/RESULTS.md, "Fairness check"). If anything fails, the old points stay."""
from pathlib import Path

import rank

FIT_POINTS = 30
SEARCH = [Path(__file__).parent, Path.home() / "Downloads"]


def resume_text(name):
    for d in SEARCH:
        p = d / name
        if p.is_file():
            if p.suffix == ".txt":
                return p.read_text()
            from pypdf import PdfReader
            return "\n".join(pg.extract_text() or "" for pg in PdfReader(p).pages)
    return None


def percentiles(scores):
    order = sorted(range(len(scores)), key=lambda i: scores[i])
    out = [0.0] * len(scores)
    for r, i in enumerate(order):
        out[i] = r / max(len(scores) - 1, 1)
    return out


def apply(jobs):
    """Adds job["fit_pct"] and swaps the skill points in job["score"] for fit points. Returns resumes used."""
    used = []
    for res in sorted({j.get("resume") for j in jobs if j.get("resume")}):
        text = resume_text(res)
        if not text:
            continue
        group = [j for j in jobs if j.get("resume") == res]
        scores = rank.hybrid_blind_scores(text, [f"{j['title']}. {j.get('text', '')}" for j in group])
        for j, pct in zip(group, percentiles(scores)):
            pts = round(FIT_POINTS * pct)
            j["fit_pct"] = round(100 * pct)
            j["score"] = max(0, min(100, j["score"] - j.get("skill_pts", 0) + pts))
            j["why"].insert(1, f"Resume fit: better than {j['fit_pct']}% of today's jobs for this resume")
        used.append(res)
    return used
