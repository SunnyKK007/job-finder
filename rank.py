"""Rank postings for a resume with several rankers and compare them on the same relevance labels.

Rankers: BM25 (lexical), bi-encoder embeddings, a cross-encoder, and a hybrid (BM25 + embeddings, reciprocal rank fusion).
Metrics: NDCG@10, Poor-Match-Rate@10 (share of the top 10 judged a poor match), latency per 1k pairs, and Kendall tau
between rankings of the same pool shown in two different orders (order sensitivity; 1.0 means order does not matter).
"""
import math
import random
import re
import time

import numpy as np

EMBED_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
CROSS_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"
_models = {}


def tokens(text):
    return re.findall(r"[a-z0-9+#.]+", (text or "").lower())


def bm25_scores(query, docs):
    from rank_bm25 import BM25Okapi
    bm = BM25Okapi([tokens(d) or ["_"] for d in docs])
    return list(bm.get_scores(tokens(query)))


def _embedder():
    if "emb" not in _models:
        from sentence_transformers import SentenceTransformer
        _models["emb"] = SentenceTransformer(EMBED_MODEL, device="cpu")
    return _models["emb"]


def embed_scores(query, docs):
    m = _embedder()
    q = m.encode([query[:2000]], normalize_embeddings=True)
    key = ("docs", len(docs), hash(tuple(x[:2000] for x in docs)))
    if key not in _models:  # the same pool is scored for many resumes: encode it once
        _models[key] = m.encode([x[:2000] for x in docs], normalize_embeddings=True, batch_size=32)
    return list((_models[key] @ q.T).ravel())


def cross_scores(query, docs):
    if "cross" not in _models:
        from sentence_transformers import CrossEncoder
        _models["cross"] = CrossEncoder(CROSS_MODEL, device="cpu", max_length=512)
    pairs = [(query[:1500], d[:1500]) for d in docs]
    return list(_models["cross"].predict(pairs, batch_size=16))


def rrf(*score_lists, k=60):
    out = np.zeros(len(score_lists[0]))
    for s in score_lists:
        order = np.argsort(-np.asarray(s))
        for rank, i in enumerate(order):
            out[i] += 1 / (k + rank + 1)
    return list(out)


def hybrid_scores(query, docs):
    return rrf(bm25_scores(query, docs), embed_scores(query, docs))


INSTITUTION = re.compile(r"\b(institute|university|college|iit|nit|iiit|school|academy|vidyalaya|polytechnic)\b", re.I)


def blind(resume):
    """Resume text without the person's name (first line), email, GitHub handle or any institution name, for rankers that should judge
    skills only. The fairness audit showed the embedding model scores the same resume lower for a less famous college."""
    lines = [l for l in resume.splitlines()]
    while lines and not lines[0].strip():
        lines.pop(0)
    lines = lines[1:]
    kept = []
    for l in lines:
        parts = [x for x in l.split(" | ") if not INSTITUTION.search(x) and "@" not in x and "github.com" not in x.lower()]
        if parts:
            kept.append(" | ".join(parts))
    return "\n".join(kept)


def embed_blind_scores(query, docs):
    return embed_scores(blind(query), docs)


def hybrid_blind_scores(query, docs):
    return rrf(bm25_scores(blind(query), docs), embed_scores(blind(query), docs))


RANKERS = {"bm25": bm25_scores, "embeddings": embed_scores, "hybrid": hybrid_scores, "cross_encoder": cross_scores,
           "embeddings_blind": embed_blind_scores, "hybrid_blind": hybrid_blind_scores}


def ndcg_at_k(rels_in_rank_order, k=10):
    dcg = sum((2 ** r - 1) / math.log2(i + 2) for i, r in enumerate(rels_in_rank_order[:k]))
    ideal = sorted(rels_in_rank_order, reverse=True)
    idcg = sum((2 ** r - 1) / math.log2(i + 2) for i, r in enumerate(ideal[:k]))
    return dcg / idcg if idcg else 0.0


def poor_match_rate(rels_in_rank_order, k=10, poor=0):
    top = rels_in_rank_order[:k]
    return sum(r <= poor for r in top) / len(top) if top else 0.0


def kendall_tau(order_a, order_b):
    from scipy.stats import kendalltau
    pos_b = {x: i for i, x in enumerate(order_b)}
    return kendalltau(list(range(len(order_a))), [pos_b[x] for x in order_a]).statistic


def evaluate(resume, docs, rels, rankers=None, seed=0):
    """docs: list of texts; rels: graded relevance per doc (0 poor, 1 partial, 2 good). One row per ranker."""
    rows = {}
    for name in rankers or RANKERS:
        fn = RANKERS[name]
        t0 = time.perf_counter()
        s = fn(resume, docs)
        ms = (time.perf_counter() - t0) * 1000
        order = list(np.argsort(-np.asarray(s), kind="stable"))
        ranked = [rels[i] for i in order]
        perm = list(range(len(docs)))
        random.Random(seed).shuffle(perm)
        s2 = fn(resume, [docs[i] for i in perm])
        order2 = [perm[i] for i in np.argsort(-np.asarray(s2), kind="stable")]
        rows[name] = {"ndcg@10": round(ndcg_at_k(ranked), 4), "poor_match_rate@10": round(poor_match_rate(ranked), 4),
                      "ms_per_1k_pairs": round(ms / len(docs) * 1000, 1),
                      "order_kendall_tau": round(float(kendall_tau(order, order2)), 4)}
    return rows
