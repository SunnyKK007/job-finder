// node tests/demo_parity.mjs: the browser matcher must reproduce Python's blind() and BM25 scores, and RRF given the same inputs (ties broken by job order; numpy quicksort breaks ties arbitrarily).
import { readFileSync } from "fs";
import { tokens, blind, bm25Scores, rrf } from "../demo/match.js";
const data = JSON.parse(readFileSync(new URL("../demo/data/jobs.json", import.meta.url)));
const cases = JSON.parse(readFileSync(new URL("./fixtures/demo_parity.json", import.meta.url)));
let fail = 0;
for (const [n, c] of cases.entries()) {
  if (blind(c.resume) !== c.blind) { console.log(`case ${n}: blind() differs`); fail++; }
  const bm = bm25Scores(tokens(c.blind), data);
  const err = Math.max(...bm.map((s, i) => Math.abs(s - c.bm25[i])));
  if (err > 1e-6) { console.log(`case ${n}: BM25 max error ${err}`); fail++; }
  const hy = rrf(c.bm25, c.emb);
  const herr = Math.max(...hy.map((s, i) => Math.abs(s - c.hybrid[i])));
  if (herr > 1e-9) { console.log(`case ${n}: RRF max error ${herr}`); fail++; }
  console.log(`case ${n}: BM25 max error ${err.toExponential(1)}, RRF max error ${herr.toExponential(1)}`);
}
process.exit(fail ? 1 : 0);
