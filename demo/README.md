# Job Finder demo

A static page: today's entry-level jobs ranked against a visitor's resume inside their browser. No server, no signup, and the
resume never leaves the device.

- `data/jobs.json`, `data/emb.bin`: written by `python3 demo_export.py` (run automatically after each successful daily run).
  Each job carries BM25 term counts and a MiniLM embedding, not the posting text; requirement quotes are short excerpts.
- `match.js`: browser ports of `rank.tokens`, `rank.blind`, BM25Okapi and reciprocal rank fusion.
- The resume is embedded in the browser with Transformers.js (`Xenova/all-MiniLM-L6-v2`, fp32, 256 tokens), the same model
  the Python ranker uses.

Checks:
- `node tests/demo_parity.mjs`: blind() and fusion match Python exactly on three synthetic resumes.
- `tests/test_demo_parity.py` (pytest): the browser's BM25 matches rank_bm25 on the current demo data.
- In-browser check (23 Dec 2026): embedding scores within 0.013 of Python and the same top 10 jobs for all three resumes.

Run locally: `python3 -m http.server 5184 --directory demo`, then open http://localhost:5184.
Deploy: upload the `demo/` folder to any static host (Vercel, Netlify, GitHub Pages, a static Hugging Face Space).
