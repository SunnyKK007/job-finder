// Browser ports of rank.tokens, rank.blind, rank_bm25.BM25Okapi and rank.rrf. tests/demo_parity.mjs checks them against Python.

export function tokens(text) {
  return (String(text || "").toLowerCase().match(/[a-z0-9+#.]+/g)) || [];
}

const INSTITUTION = /\b(institute|university|college|iit|nit|iiit|school|academy|vidyalaya|polytechnic)\b/i;

export function blind(resume) {
  const lines = resume.split(/\r\n|\r|\n/);
  if (lines.length && lines[lines.length - 1] === "") lines.pop();  // Python's splitlines() drops the trailing empty line
  while (lines.length && !lines[0].trim()) lines.shift();
  lines.shift();
  const kept = [];
  for (const l of lines) {
    const parts = l.split(" | ").filter(x => !INSTITUTION.test(x) && !x.includes("@") && !x.toLowerCase().includes("github.com"));
    if (parts.length) kept.push(parts.join(" | "));
  }
  return kept.join("\n");
}

// BM25Okapi from rank_bm25 0.2.2: k1 1.5, b 0.75, negative idf floored at 0.25 * mean idf.
export function bm25Scores(queryTokens, data, k1 = 1.5, b = 0.75, epsilon = 0.25) {
  const N = data.jobs.length;
  if (!data._idf) {
    const idf = new Float64Array(data.df.length);
    let sum = 0;
    const neg = [];
    data.df.forEach((f, t) => { idf[t] = Math.log(N - f + 0.5) - Math.log(f + 0.5); sum += idf[t]; if (idf[t] < 0) neg.push(t); });
    const eps = epsilon * (sum / data.df.length);
    for (const t of neg) idf[t] = eps;
    data._idf = idf;
    data._index = new Map(data.vocab.map((w, i) => [w, i]));
    data._avgdl = data.jobs.reduce((s, j) => s + j.len, 0) / N;
    data._tf = data.jobs.map(j => new Map(j.tf));
  }
  const scores = new Array(N).fill(0);
  for (const w of queryTokens) {
    const t = data._index.get(w);
    if (t === undefined) continue;  // rank_bm25 treats an unseen word as frequency 0, so it adds nothing
    for (let i = 0; i < N; i++) {
      const f = data._tf[i].get(t) || 0;
      if (!f) continue;
      scores[i] += data._idf[t] * (f * (k1 + 1)) / (f + k1 * (1 - b + b * data.jobs[i].len / data._avgdl));
    }
  }
  return scores;
}

function order(scores) {
  return scores.map((s, i) => [s, i]).sort((a, b) => b[0] - a[0] || a[1] - b[1]).map(x => x[1]);
}

export function rrf(...lists) {
  const out = new Array(lists[0].length).fill(0);
  for (const s of lists) order(s).forEach((i, r) => { out[i] += 1 / (60 + r + 1); });
  return out;
}

export function percentiles(scores) {
  const o = scores.map((s, i) => [s, i]).sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const out = new Array(scores.length).fill(0);
  o.forEach(([, i], r) => { out[i] = r / Math.max(scores.length - 1, 1); });
  return out;
}
