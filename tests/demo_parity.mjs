// node tests/demo_parity.mjs: the browser matcher must reproduce Python's blind(), and RRF given the same inputs (ties broken by job order; numpy quicksort breaks ties arbitrarily).
// BM25 is checked against the current demo data by tests/test_demo_parity.py, since the daily run rebuilds that data.
import { readFileSync } from "fs";
import { blind, rrf } from "../demo/match.js";
const cases = JSON.parse(readFileSync(new URL("./fixtures/demo_parity.json", import.meta.url)));
let fail = 0;
for (const [n, c] of cases.entries()) {
  if (blind(c.resume) !== c.blind) { console.log(`case ${n}: blind() differs`); fail++; }
  const hy = rrf(c.bm25, c.emb);
  const herr = Math.max(...hy.map((s, i) => Math.abs(s - c.hybrid[i])));
  if (herr > 1e-9) { console.log(`case ${n}: RRF max error ${herr}`); fail++; }
  console.log(`case ${n}: blind() matches, RRF max error ${herr.toExponential(1)}`);
}
process.exit(fail ? 1 : 0);
