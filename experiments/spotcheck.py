"""Spot-check the simulated students: a person rates the same postings, blind to the agent's ratings.

    python3 -m experiments.spotcheck build      -> output/review/spotcheck.html (20 postings, 2 students)
    python3 -m experiments.spotcheck compare <export.jsonl>

The 20 postings are fixed (seed 2027): for each of two students, every posting the agent rated 1 or 2 (up to 5) plus
random postings it rated 0, shuffled. The page shows the student's resume and the posting, never the agent's rating."""
import html
import json
import random
import re
import sys
from pathlib import Path

import snapshot

ROOT = Path(__file__).resolve().parent
STUDENTS = ["synth_01_cs_ai_tier1", "synth_06_data_analyst_bsc"]
OUT = ROOT.parent / "output/review/spotcheck.html"


def items():
    rel = [json.loads(l) for l in (ROOT / "relevance_fresher_india.jsonl").read_text().splitlines() if l.strip()]
    corpus = {json.loads(l)["id"]: json.loads(l) for l in (ROOT / "fresher_india_corpus.jsonl").read_text().splitlines() if l.strip()}
    rng = random.Random(2027)
    out = []
    for s in STUDENTS:
        mine = [r for r in rel if r["resume"] == s]
        pos = [r for r in mine if r["relevance"] > 0]
        neg = [r for r in mine if r["relevance"] == 0]
        pos = rng.sample(pos, min(5, len(pos)))
        out += pos + rng.sample(neg, 10 - len(pos))
    rng.shuffle(out)
    rows = []
    for r in out:
        c = corpus[r["posting"]]
        text = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", snapshot.text_of(c["text_hash"]) or ""))).strip()
        rows.append({"resume": r["resume"], "posting": r["posting"], "title": c["title"], "company": c["company"],
                     "location": c.get("location") or "", "text": text[:3000]})
    return rows


def build():
    rows = items()
    resumes = {s: (ROOT / "synthetic_resumes" / f"{s}.txt").read_text() for s in STUDENTS}
    page = PAGE.replace("__DATA__", json.dumps(rows)).replace("__RESUMES__", json.dumps(resumes))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(page)
    print(f"{len(rows)} postings -> {OUT}")


def compare(path):
    mine = {(r["resume"], r["posting"]): r["relevance"] for r in map(json.loads, Path(path).read_text().splitlines()) if r.get("relevance") is not None}
    agent = {(r["resume"], r["posting"]): r["relevance"] for r in map(json.loads, (ROOT / "relevance_fresher_india.jsonl").read_text().splitlines())}
    pairs = [(mine[k], agent[k]) for k in mine if k in agent]
    n = len(pairs)
    exact = sum(a == b for a, b in pairs)
    binary = sum((a > 0) == (b > 0) for a, b in pairs)
    cats = [0, 1, 2]
    w = lambda i, j: 1 - abs(i - j) / 2
    po = sum(w(a, b) for a, b in pairs) / n
    pa = {c: sum(a == c for a, _ in pairs) / n for c in cats}
    pb = {c: sum(b == c for _, b in pairs) / n for c in cats}
    pe = sum(w(i, j) * pa[i] * pb[j] for i in cats for j in cats)
    kappa = (po - pe) / (1 - pe) if pe < 1 else 1.0
    print(f"{n} postings rated by both")
    print(f"same rating (0/1/2): {exact}/{n}; same 'any fit' vs 'not for me': {binary}/{n}; weighted kappa {kappa:.2f}")
    for (a, b), k in zip(pairs, mine):
        if a != b:
            print(f"  you {a}, agent {b}: {k[0]} / {k[1]}")


PAGE = """<!doctype html><meta charset=utf-8><title>Spot-check the simulated students</title>
<style>body{font:15px/1.5 -apple-system,system-ui,sans-serif;margin:0;color:#1d2128;background:#f6f5f1}
main{display:grid;grid-template-columns:1fr 1fr;gap:20px;padding:20px;max-width:1300px;margin:auto}
pre,.post{background:#fff;border:1px solid #ddd;border-radius:8px;padding:14px;white-space:pre-wrap;max-height:70vh;overflow:auto;font-size:13px}
header{padding:14px 20px;background:#fff;border-bottom:1px solid #ddd;display:flex;gap:16px;align-items:center;flex-wrap:wrap}
button{font:inherit;padding:8px 14px;border-radius:6px;border:1px solid #999;background:#fff;cursor:pointer}
button.on{background:#1d2128;color:#fff}h2{margin:0 0 6px;font-size:17px}.muted{color:#6e6b63}</style>
<header><b>Spot-check</b><span id=pos class=muted></span>
<span>Rate as this student: <button data-r=2>2 would apply</button><button data-r=1>1 maybe</button><button data-r=0>0 not for me</button></span>
<button id=prev>Back</button><button id=exp>Export</button><span class=muted>Keys: 2, 1, 0, Backspace = back</span></header>
<main><div><h2>Student resume</h2><pre id=res></pre></div><div><h2 id=title></h2><div class=muted id=meta></div><div class=post id=text></div></div></main>
<script>
const DATA=__DATA__,RES=__RESUMES__,KEY='spotcheck_v1';let s=JSON.parse(localStorage.getItem(KEY)||'{}'),i=0;
while(i<DATA.length-1&&s[i]!==undefined)i++;
function show(){const d=DATA[i];document.getElementById('res').textContent=RES[d.resume];
document.getElementById('title').textContent=d.title;document.getElementById('meta').textContent=d.company+' | '+d.location;
document.getElementById('text').textContent=d.text;
document.getElementById('pos').textContent=(i+1)+' of '+DATA.length+', '+Object.keys(s).length+' rated';
document.querySelectorAll('[data-r]').forEach(b=>b.classList.toggle('on',s[i]==b.dataset.r))}
function rate(r){s[i]=r;localStorage.setItem(KEY,JSON.stringify(s));if(i<DATA.length-1)i++;show()}
document.querySelectorAll('[data-r]').forEach(b=>b.onclick=()=>rate(+b.dataset.r));
document.getElementById('prev').onclick=()=>{if(i>0)i--;show()};
document.onkeydown=e=>{if('012'.includes(e.key)&&e.key)rate(+e.key);if(e.key=='Backspace'&&i>0){i--;show()}};
document.getElementById('exp').onclick=()=>{const t=DATA.map((d,k)=>JSON.stringify({resume:d.resume,posting:d.posting,relevance:s[k]??null,rater:'human'})).join('\\n');
const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([t+'\\n']));a.download='spotcheck_ratings.jsonl';a.click()};
show()</script>"""

if __name__ == "__main__":
    build() if sys.argv[1] == "build" else compare(sys.argv[2])
