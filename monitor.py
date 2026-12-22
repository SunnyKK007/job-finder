"""Daily drift and health report from the history: postings per source, share with each requirement stated, verdict mix.

A sudden drop in postings means a broken connector; a shift in field rates or verdict mix means the postings (or the
extractor) changed and the frozen test set may no longer represent today's data.

    python3 monitor.py      # writes output/monitor.json and output/monitor.html
"""
import json
from collections import Counter, defaultdict
from pathlib import Path

import snapshot
from cards import load_profile
from eval.baseline_regex import predict
from eval.rules import judge
from eval.schema import GATING

OUT = Path(__file__).parent / "output"
SAMPLE_PER_DAY = 400


def day_stats(day, profile):
    rows = snapshot.load(day)
    by_source = Counter(r["source"] for r in rows)
    sample = [r for r in rows if r.get("text_len", 0) >= 300][:SAMPLE_PER_DAY]
    field_rate, verdicts = Counter(), Counter()
    for r in sample:
        lab = predict(r["title"], snapshot.text_of(r["text_hash"]) or "")
        for f in GATING:
            field_rate[f] += (lab["fields"].get(f) or {}).get("value") is not None
        verdicts[judge(lab, profile)["overall"]] += 1
    n = max(1, len(sample))
    return {"day": day, "postings": len(rows), "by_source": dict(by_source),
            "field_rate": {f: round(field_rate[f] / n, 4) for f in GATING},
            "verdict_mix": {k: round(v / n, 4) for k, v in verdicts.items()}, "sampled": len(sample)}


def alerts(series):
    out = []
    if len(series) < 2:
        return out
    prev, cur = series[-2], series[-1]
    for s, n in prev["by_source"].items():
        if n >= 20 and cur["by_source"].get(s, 0) < 0.5 * n:
            out.append(f"{s}: postings fell from {n} to {cur['by_source'].get(s, 0)} (connector may be broken)")
    for f, r in cur["field_rate"].items():
        if abs(r - prev["field_rate"].get(f, r)) > 0.1:
            out.append(f"{f}: stated in {prev['field_rate'][f]:.0%} of postings yesterday, {r:.0%} today")
    return out


def main():
    OUT.mkdir(exist_ok=True)
    profile = load_profile()
    cache = OUT / "monitor.json"
    old = {d["day"]: d for d in json.loads(cache.read_text())["days"]} if cache.exists() else {}
    series = [old.get(d) or day_stats(d, profile) for d in snapshot.days()]
    report = {"days": series, "alerts": alerts(series)}
    cache.write_text(json.dumps(report, indent=1))
    rows = "".join(f"<tr><td>{d['day']}</td><td>{d['postings']}</td>"
                   + "".join(f"<td>{d['field_rate'][f]:.0%}</td>" for f in GATING)
                   + f"<td>{d['verdict_mix'].get('ineligible', 0):.0%}</td></tr>" for d in series)
    head = "".join(f"<th>{f.replace('_', ' ')}</th>" for f in GATING)
    al = "".join(f"<li>{a}</li>" for a in report["alerts"]) or "<li>No alerts</li>"
    (OUT / "monitor.html").write_text(
        "<!doctype html><meta charset=utf-8><title>Job Finder monitor</title>"
        "<style>body{font:14px system-ui;margin:24px}table{border-collapse:collapse}td,th{border:1px solid #ddd;padding:4px 8px;text-align:right}</style>"
        f"<h1>Daily health and drift</h1><h2>Alerts</h2><ul>{al}</ul><h2>Share of postings stating each requirement (regex)</h2>"
        f"<table><tr><th>day</th><th>postings</th>{head}<th>ineligible</th></tr>{rows}</table>")
    print(f"{len(series)} day(s); alerts: {len(report['alerts'])}")


if __name__ == "__main__":
    main()
