"""The browser's BM25 (demo/match.js) must give the same scores as rank_bm25 on the current demo data."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest
from rank_bm25 import BM25Okapi

import rank

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "demo" / "data" / "jobs.json"
JS = """
import { readFileSync } from "fs";
import { tokens, bm25Scores } from "./demo/match.js";
const data = JSON.parse(readFileSync("demo/data/jobs.json"));
console.log(JSON.stringify(JSON.parse(readFileSync(0)).map(t => bm25Scores(tokens(t), data))));
"""


@pytest.mark.skipif(not DATA.is_file() or not shutil.which("node"), reason="needs demo data (python3 demo_export.py) and node")
def test_browser_bm25_matches_python():
    resumes = [c["blind"] for c in json.loads((ROOT / "tests/fixtures/demo_parity.json").read_text())]
    d = json.loads(DATA.read_text())
    bm = BM25Okapi([[d["vocab"][t] for t, k in j["tf"] for _ in range(k)] for j in d["jobs"]])
    out = subprocess.run(["node", "--input-type=module", "-e", JS], cwd=ROOT, input=json.dumps(resumes),
                         capture_output=True, text=True, check=True).stdout
    for want_text, got in zip(resumes, json.loads(out)):
        want = bm.get_scores(rank.tokens(want_text))
        assert max(abs(a - b) for a, b in zip(want, got)) < 1e-6
