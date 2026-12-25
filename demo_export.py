"""Export today's jobs for the static demo in demo/.

The demo ranks jobs against a visitor's resume entirely in their browser, so no resume ever leaves their device.
To make that possible this script precomputes, for each job:
- BM25 term counts (a bag of words, not readable posting text), and
- a MiniLM sentence embedding (the same model rank.py uses).
The browser then embeds only the resume and fuses the two rankings exactly like rank.hybrid_blind_scores.

python3 demo_export.py            # writes demo/data/jobs.json and demo/data/emb.bin
"""
import base64
import collections
import datetime as dt
import glob
import gzip
import json
import re
from pathlib import Path

import numpy as np

import cards
import eligibility
import rank
import snapshot

ROOT = Path(__file__).parent
OUT = ROOT / "demo" / "data"
POOLS = [ROOT / "output" / "jobs.json", ROOT / "experiments" / "fresher_india_corpus.jsonl"]
INDIA = re.compile(r"\b(india|bengaluru|bangalore|hyderabad|pune|chennai|mumbai|delhi|gurgaon|gurugram|noida|kolkata|"
                   r"ahmedabad|kochi|coimbatore|jaipur|chandigarh|indore|mysore|mysuru|trivandrum|thiruvananthapuram)\b", re.I)
KEEP_DROP = ("Graduation window",)  # depends on the visitor's year, so show it as a note instead of hiding the job


def history_rows():
    f = sorted(glob.glob(str(snapshot.HIST / "*.jsonl.gz")))[-1]
    with gzip.open(f, "rt") as fh:
        return {r["url"]: r for r in map(json.loads, fh)}


def pool():
    hist = history_rows()
    seen, out = set(), []
    for p in POOLS:
        rows = json.load(open(p))["jobs"] if p.suffix == ".json" else [json.loads(l) for l in open(p)]
        for r in rows:
            url = r.get("url")
            if not url or url in seen:
                continue
            h = r.get("text_hash") or hist.get(url, {}).get("text_hash")
            text = snapshot.text_of(h) if h else ""
            if len(text) < 200 and not r.get("group"):  # no description and no verdict from the daily run
                continue
            seen.add(url)
            out.append({**{k: r.get(k) or hist.get(url, {}).get(k) for k in ("title", "company", "location", "url", "posted", "source")},
                        "text": text if len(text) >= 200 else "", "daily": (r.get("group"), r.get("fit"))})
    return out


def main():
    jobs = pool()
    kept = []
    for j in jobs:
        if j["text"]:
            group, why = eligibility.verdict(eligibility.assess(j["title"], j["text"]), j["title"])
        else:  # the source gives no description: keep the daily run's title-based verdict
            group, why = j["daily"]
        note = ""
        if group == "drop":
            if not why.startswith(KEEP_DROP):
                continue
            group, note = "likely", "Check the graduation years the posting accepts"
        j.update(group=group, fit=why, note=note, india=bool(INDIA.search(j["location"] or "")))
        j["reqs"] = [{k: q[k] for k in ("label", "value", "strictness", "quote")}
                     for q in cards.requirements(j["title"], j["text"])] if j["text"] else []
        kept.append(j)

    docs = [f"{j['title']}. {j['text']}" for j in kept]
    vocab, df, tf_rows, lens = {}, collections.Counter(), [], []
    for d in docs:
        toks = rank.tokens(d) or ["_"]
        lens.append(len(toks))
        c = collections.Counter(toks)
        df.update(c.keys())
        tf_rows.append(c)
    for t in sorted(df):
        vocab[t] = len(vocab)
    emb = rank._embedder().encode([d[:2000] for d in docs], normalize_embeddings=True, batch_size=32).astype("float32")

    meta = []
    for j, c, n in zip(kept, tf_rows, lens):
        meta.append({k: j[k] for k in ("title", "company", "location", "url", "posted", "source", "group", "fit", "note", "india", "reqs")}
                    | {"len": n, "tf": [[vocab[t], k] for t, k in sorted(c.items(), key=lambda x: vocab[x[0]])]})
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "emb.bin").write_bytes(emb.tobytes())
    json.dump({"updated": dt.datetime.now().isoformat(timespec="minutes"), "model": rank.EMBED_MODEL, "dim": int(emb.shape[1]),
               "vocab": list(vocab), "df": [df[t] for t in vocab], "jobs": meta},
              open(OUT / "jobs.json", "w"), separators=(",", ":"))
    print(f"demo: {len(meta)} jobs ({sum(m['india'] for m in meta)} in India), vocab {len(vocab)}, "
          f"{(OUT / 'jobs.json').stat().st_size // 1024} KB + {(OUT / 'emb.bin').stat().st_size // 1024} KB embeddings")
    return kept, docs


if __name__ == "__main__":
    main()
