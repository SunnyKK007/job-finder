"""Daily history of every fetched posting, before any filtering.

Each run appends one file, output/history/YYYY-MM-DD.jsonl.gz, with one line per posting:
posting id (hash of the URL), source, company, title, location, dates, pay and a hash of the text.
Full posting text is stored once per distinct text in output/history/texts/<first 2 chars>/<hash>.txt.gz,
so a posting that does not change costs only one metadata line a day.

This history is what later work needs: how long postings stay open, reposts and edits, and a fixed
sample for the eligibility test set. It never affects what the dashboard shows.
"""
import gzip, hashlib, json, re
from datetime import date
from pathlib import Path

HIST = Path(__file__).parent / "output" / "history"
TEXTS = HIST / "texts"


def _norm_text(t):
    return re.sub(r"\s+", " ", t or "").strip()


def posting_id(url):
    return hashlib.sha1(url.strip().encode()).hexdigest()[:16]


def text_hash(text):
    return hashlib.sha1(_norm_text(text).encode()).hexdigest()[:16]


def save(raw, day=None):
    """Write today's snapshot. Returns (postings written, new texts stored). A second run on the same day merges
    into that day's file (newer rows win), so a partial rerun can never shrink the day's history."""
    day = day or date.today().isoformat()
    HIST.mkdir(parents=True, exist_ok=True)
    old = {r["id"]: r for r in load(day)} if (HIST / f"{day}.jsonl.gz").exists() else {}
    rows, new_texts, seen = [], 0, set()
    for j in raw:
        url = (j.get("url") or "").strip()
        if not url or url in seen:
            continue
        seen.add(url)
        text = _norm_text(j.get("text"))
        th = text_hash(text)
        path = TEXTS / th[:2] / f"{th}.txt.gz"
        if text and not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            with gzip.open(path, "wt", encoding="utf-8") as f:
                f.write(text)
            new_texts += 1
        rows.append({
            "day": day, "id": posting_id(url), "url": url, "source": j.get("source", ""),
            "company": j.get("company", ""), "title": _norm_text(j.get("title")),
            "location": j.get("location", ""), "posted": j.get("posted", ""),
            "updated": j.get("updated", ""), "pay": j.get("pay", ""),
            "remote": bool(j.get("remote")), "text_hash": th, "text_len": len(text),
        })
    ids = {r["id"] for r in rows}
    rows += [r for i, r in old.items() if i not in ids]
    tmp = HIST / f".{day}.jsonl.gz.tmp"
    with gzip.open(tmp, "wt", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    tmp.replace(HIST / f"{day}.jsonl.gz")
    return len(rows), new_texts


def days():
    """Snapshot dates available, oldest first."""
    return sorted(p.name[:10] for p in HIST.glob("????-??-??.jsonl.gz"))


def load(day):
    with gzip.open(HIST / f"{day}.jsonl.gz", "rt", encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def text_of(th):
    """Posting text by hash. Also reads copies whose .gz was unpacked on upload (Kaggle does this): a plain
    <hash>.txt file, or a <hash>.txt.gz folder holding the unpacked file."""
    path = TEXTS / th[:2] / f"{th}.txt.gz"
    if path.is_file():
        with open(path, "rb") as f:
            gz = f.read(2) == b"\x1f\x8b"
        if gz:
            with gzip.open(path, "rt", encoding="utf-8") as f:
                return f.read()
        return path.read_text(encoding="utf-8")
    if path.is_dir():
        inner = sorted(x for x in path.rglob("*") if x.is_file())
        return inner[0].read_text(encoding="utf-8") if inner else ""
    plain = TEXTS / th[:2] / f"{th}.txt"
    return plain.read_text(encoding="utf-8") if plain.is_file() else ""


def require_texts(hashes, max_missing=0.02):
    """Stop early when posting texts are missing, instead of training or predicting on empty text."""
    hashes = list(hashes)
    missing = sum(1 for h in hashes if not text_of(h))
    if hashes and missing > max_missing * len(hashes):
        raise SystemExit(f"{missing} of {len(hashes)} posting texts are missing or empty under {TEXTS}. "
                         "Check that the bundle's output/history/texts folder was copied.")
    print(f"posting texts found: {len(hashes) - missing}/{len(hashes)}", flush=True)
