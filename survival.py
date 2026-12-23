"""Survival model for "will this posting still be open in 14 days?", trained on the daily history with censoring.

A posting is an event (closed) when it stops appearing while its source kept working; it is censored while still listed.
Duration is the remaining life from the day we first saw it, and the posting's age on that day is a feature, so the
question matches what a user asks: "will this still be open in two weeks?"
Models: rule baseline (age > 45 days means likely stale), Cox proportional hazards (lifelines), and a gradient-boosted
classifier for P(open at day +14) on postings whose outcome is known. Split is temporal: train on postings first seen
before the cutoff, test on later ones.

    python3 survival.py            # fit on the history and print C-index and precision@20
"""
import json
from pathlib import Path
import sys
from datetime import date, timedelta

import numpy as np
import pandas as pd

HORIZON = 14


def frame(facts, rows, last_day):
    """One row per posting: duration (days), event (1 closed / 0 censored), first_seen, features."""
    recs = []
    for i, f in facts.items():
        r = rows.get(i, {})
        recs.append({
            "id": i, "duration": _span(f), "event": int(not f["still_listed"]),
            "first_seen": f["first_seen"], "age_at_first_seen": max(0, f["days_open"] - _span(f)),
            "reposts": f["reposts"], "dupes": f["duplicates_across_sources"],
            "official": int(f["provenance"] in ("official_ats", "company_site")),
            "text_len": np.log1p(r.get("text_len", 0)), "has_pay": int(bool(r.get("pay"))),
            "remote": int(bool(r.get("remote"))), "source": r.get("source", ""),
        })
    df = pd.DataFrame(recs)
    return df


def _span(f):
    return (date.fromisoformat(f["last_seen"]) - date.fromisoformat(f["first_seen"])).days + 1


FEATURES = ["age_at_first_seen", "reposts", "dupes", "official", "text_len", "has_pay", "remote"]


def temporal_split(df, frac=0.7):
    cut = sorted(df["first_seen"])[int(len(df) * frac)]
    return df[df["first_seen"] < cut], df[df["first_seen"] >= cut], cut


def concordance(durations, risk, events):
    from lifelines.utils import concordance_index
    # Higher risk should mean shorter survival, so negate risk for lifelines' convention.
    return concordance_index(durations, -np.asarray(risk), events)


def fit_cox(train):
    """Cox model on the features that vary in the training data (a constant column makes the fit singular)."""
    from lifelines import CoxPHFitter
    feats = [f for f in FEATURES if train[f].nunique() > 1]
    m = CoxPHFitter(penalizer=0.1)
    m.fit(train[feats + ["duration", "event"]], duration_col="duration", event_col="event")
    return m, feats


def open_at_horizon_labels(df, last_day):
    """1 if still open HORIZON days after first seen, 0 if closed before; postings too new to know are dropped."""
    last = date.fromisoformat(last_day)
    y = []
    for _, r in df.iterrows():
        first = date.fromisoformat(r["first_seen"])
        if r["event"] == 1:
            y.append(int(r["duration"] > HORIZON))
        elif (last - first).days >= HORIZON:
            y.append(1)
        else:
            y.append(None)
    return pd.Series(y, index=df.index)


def precision_at_k(scores, labels, k=20):
    order = np.argsort(-np.asarray(scores))[:k]
    picked = [labels[i] for i in order]
    return sum(picked) / len(picked) if picked else None


def evaluate(df, last_day):
    from sklearn.ensemble import GradientBoostingClassifier
    train, test, cut = temporal_split(df)
    out = {"n_train": len(train), "n_test": len(test), "cutoff": cut, "events_train": int(train["event"].sum())}
    if train["event"].sum() < 10 or test["event"].sum() < 5:
        out["status"] = "not enough closed postings yet"
        return out
    rule = (test["age_at_first_seen"] > 45).astype(float)
    out["c_index_rule_age45"] = round(concordance(test["duration"], rule, test["event"]), 4)
    cox, feats = fit_cox(train)
    risk = cox.predict_partial_hazard(test[feats]).values
    out["c_index_cox"] = round(concordance(test["duration"], risk, test["event"]), 4)
    ytr, yte = open_at_horizon_labels(train, last_day), open_at_horizon_labels(test, last_day)
    mtr, mte = ytr.notna(), yte.notna()
    if mtr.sum() >= 20 and ytr[mtr].nunique() == 2 and mte.sum() >= 20:
        gb = GradientBoostingClassifier(random_state=0).fit(train.loc[mtr, FEATURES], ytr[mtr].astype(int))
        p = gb.predict_proba(test.loc[mte, FEATURES])[:, 1]
        labels = yte[mte].astype(int).tolist()
        out["precision_at_20_gbm"] = round(precision_at_k(p, labels), 4)
        out["precision_at_20_rule"] = round(precision_at_k(-test.loc[mte, "age_at_first_seen"].values, labels), 4)
        out["base_rate_open_14d"] = round(float(np.mean(labels)), 4)
    out["status"] = "ok"
    return out


def synthetic(n=600, days=80, seed=0):
    """A fake history with a known pattern (reposted, old, aggregator postings close sooner) for tests and demos."""
    rng = np.random.default_rng(seed)
    start = date(2026, 12, 23)
    rows = []
    for i in range(n):
        first = start + timedelta(days=int(rng.integers(0, days - 5)))
        reposts, official, age = int(rng.poisson(0.5)), int(rng.random() < 0.7), int(rng.integers(0, 90))
        hazard = 0.03 * np.exp(0.5 * reposts - 0.6 * official + 0.012 * age)
        life = int(rng.exponential(1 / hazard)) + 1
        end = start + timedelta(days=days - 1)
        last = min(first + timedelta(days=life - 1), end)
        rows.append({"id": f"s{i}", "duration": (last - first).days + 1, "event": int(last < end),
                     "first_seen": first.isoformat(), "age_at_first_seen": age, "reposts": reposts, "dupes": 0,
                     "official": official, "text_len": float(rng.normal(8, 0.5)), "has_pay": int(rng.random() < 0.3),
                     "remote": int(rng.random() < 0.2), "source": "synthetic"})
    return pd.DataFrame(rows), (start + timedelta(days=days - 1)).isoformat()


MIN_DAYS = 30


def main():
    import snapshot
    import trust
    days = snapshot.days()
    if "--synthetic" in sys.argv:
        df, last = synthetic()
        print("SYNTHETIC data (pipeline check only):")
    else:
        if len(days) < MIN_DAYS:
            print(f"History: {len(days)} day(s). Survival needs at least {MIN_DAYS} daily snapshots for a fair temporal "
                  f"split; skipping. Run with --synthetic to check the pipeline.")
            return
        facts = trust.history_facts(days)
        rows = {r["id"]: r for d in days for r in snapshot.load(d)}
        df, last = frame(facts, rows, days[-1]), days[-1]
        print(f"History: {len(days)} day(s), {len(df)} postings, {int(df['event'].sum())} closed")
    res = evaluate(df, last)
    print(json.dumps(res, indent=1))
    if "--synthetic" not in sys.argv:
        (Path(__file__).parent / "output" / "survival.json").write_text(json.dumps({"days": len(days), **res}, indent=1,
                                                                                  default=float))


if __name__ == "__main__":
    main()
