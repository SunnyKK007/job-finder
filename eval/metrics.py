"""Metrics for the eligibility benchmark. Pure functions, so tests can check them on tiny hand-made cases."""
import random
from eval.schema import FIELDS, norm


def same_value(field, g, p):
    if g is None or p is None:
        return g is p
    if field == "years_experience":
        return (g.get("min") or 0) == (p.get("min") or 0)
    if field in ("degree_level", "degree_field", "language", "batch_years"):
        g, p = {norm(x) for x in g}, {norm(x) for x in p}
        return g == p if field != "degree_level" else min(g) == min(p) if g and p else g == p
    if field == "graduation_window":
        return (g.get("from"), g.get("to")) == (p.get("from"), p.get("to"))
    if field == "location":
        return set(g.get("countries") or []) == set(p.get("countries") or []) and bool(g.get("remote")) == bool(p.get("remote"))
    if field == "work_authorization":
        return g.get("country") == p.get("country")
    if field == "cgpa_min":
        return abs(float(g.get("value", 0)) - float(p.get("value", 0))) < 1e-6 and g.get("scale") == p.get("scale")
    if field == "bond":
        return g.get("months") == p.get("months")
    return g == p


def _val(lbl, f):
    v = (lbl.get("fields") or {}).get(f)
    return None if not v else v.get("value")


def field_counts(gold, pred, field):
    tp = fp = fn = 0
    for i, g in gold.items():
        gv, pv = _val(g, field), _val(pred.get(i, {}), field)
        if gv is not None and pv is not None and same_value(field, gv, pv):
            tp += 1
        else:
            fp += pv is not None
            fn += gv is not None
    return tp, fp, fn


def f1(tp, fp, fn):
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    return 2 * p * r / (p + r) if p + r else 0.0


def bootstrap(ids, stat, n=1000, seed=0):
    """95% interval of stat(sample_of_ids) by resampling postings."""
    rng = random.Random(seed)
    vals = sorted(stat([rng.choice(ids) for _ in ids]) for _ in range(n))
    return vals[int(0.025 * n)], vals[int(0.975 * n) - 1]


def drop_rates(gold_verdicts, pred_verdicts):
    """False-drop: truly not-ineligible jobs the model hides. Miss: truly ineligible jobs it shows."""
    keep = [i for i, v in gold_verdicts.items() if v != "ineligible"]
    bad = [i for i, v in gold_verdicts.items() if v == "ineligible"]
    fdr = sum(pred_verdicts.get(i) == "ineligible" for i in keep) / len(keep) if keep else 0.0
    miss = sum(pred_verdicts.get(i) != "ineligible" for i in bad) / len(bad) if bad else 0.0
    return fdr, miss, len(keep), len(bad)


def calibration(probs, outcomes, bins=10):
    """Expected calibration error and Brier score for P(ineligible) against the true 0/1 outcome."""
    if not probs:
        return None, None
    brier = sum((p - y) ** 2 for p, y in zip(probs, outcomes)) / len(probs)
    ece = 0.0
    for b in range(bins):
        lo, hi = b / bins, (b + 1) / bins
        idx = [k for k, p in enumerate(probs) if lo <= p < hi or (b == bins - 1 and p == 1.0)]
        if idx:
            conf = sum(probs[k] for k in idx) / len(idx)
            acc = sum(outcomes[k] for k in idx) / len(idx)
            ece += len(idx) / len(probs) * abs(conf - acc)
    return ece, brier


def risk_coverage(probs, outcomes, threshold):
    """Hide only when P(ineligible) > threshold: share hidden (coverage) and false-drop among hidden (risk)."""
    hidden = [y for p, y in zip(probs, outcomes) if p > threshold]
    cov = len(hidden) / len(probs) if probs else 0.0
    risk = sum(1 - y for y in hidden) / len(hidden) if hidden else 0.0
    return cov, risk


def grounding(pred, texts):
    """Share of predicted spans that appear verbatim (whitespace and case normalised) in the posting."""
    total = found = 0
    for i, lbl in pred.items():
        t = norm(texts.get(i, ""))
        for f in FIELDS:
            v = (lbl.get("fields") or {}).get(f)
            if v and v.get("value") is not None and v.get("span"):
                total += 1
                found += norm(v["span"]) in t
    return found / total if total else None, total
