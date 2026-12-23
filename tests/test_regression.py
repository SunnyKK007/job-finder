"""Regression gate on the frozen test split.

1. Metric code: scoring the committed predictions against the committed silver labels must reproduce the published
   numbers (runs in CI, no posting text needed).
2. Rule code: re-running the rules on the frozen postings must reproduce the committed predictions (runs locally,
   skipped when the posting archive is not present, as in CI).
"""
import json
from pathlib import Path

import pytest

from eval.harness import evaluate, read_jsonl

ROOT = Path(__file__).resolve().parent.parent
EVAL = ROOT / "eval"
PUBLISHED = {  # docs/RESULTS.md, silver labels, test split
    "regex": {"false_drop_rate": 0.119, "miss_rate": 0.302, "macro_f1_benchmarked": 0.232},
    "rules_v2": {"false_drop_rate": 0.143, "miss_rate": 0.205, "macro_f1_benchmarked": 0.625},
    "student": {"false_drop_rate": 0.738, "miss_rate": 0.085, "macro_f1_benchmarked": 0.290},
}


def _gold():
    ids = {r["id"] for r in json.loads((EVAL / "goldset" / "manifest.json").read_text())["test"]}
    return {i: g for i, g in read_jsonl(EVAL / "goldset" / "silver_labels.jsonl").items() if i in ids}


@pytest.mark.parametrize("model", sorted(PUBLISHED))
def test_published_numbers_reproduce(model):
    profile = json.loads((EVAL / "reference_profile.json").read_text())
    row = evaluate(_gold(), read_jsonl(EVAL / "predictions" / f"{model}.jsonl"), profile, None, boot=50)
    for k, v in PUBLISHED[model].items():
        assert abs(row[k] - v) < 0.0015, (model, k, row[k], v)


@pytest.mark.parametrize("model,module", [("regex", "eval.baseline_regex"), ("rules_v2", "eval.baseline_rules_v2")])
def test_rules_reproduce_committed_predictions(model, module):
    import importlib
    import snapshot
    rows = json.loads((EVAL / "goldset" / "manifest.json").read_text())["test"]
    if snapshot.text_of(rows[0]["text_hash"]) is None:
        pytest.skip("posting archive not present (CI)")
    predict = importlib.import_module(module).predict
    committed = read_jsonl(EVAL / "predictions" / f"{model}.jsonl")
    changed = [r["id"] for r in rows
               if predict(r["title"], snapshot.text_of(r["text_hash"]) or "")["fields"] != committed[r["id"]]["fields"]]
    assert not changed, f"{len(changed)} test predictions changed; re-run eval.run_baseline and update docs/RESULTS.md"
