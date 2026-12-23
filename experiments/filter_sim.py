"""Would the eligibility filter have hidden the jobs the simulated students rejected?

    python3 -m experiments.filter_sim experiments/relevance_fresher_round1.jsonl [country,lenient]

Variants: "country" also hides jobs located outside the countries the student can work in (remote jobs stay);
"lenient" treats "up to 1 year of experience" as met for a fresher.

Each synthetic student gets an India-fresher profile (the reference profile with their own degree field and a 2026
graduation year). Rules v2 reads each posting's requirements; eval.rules.judge decides eligible / ineligible / unknown.
Reported: of the jobs a student rated 0, how many the filter hides (useful hides), and of the jobs rated 1 or 2, how many
it hides (wrong hides). The ratings come from AI persona agents, so these numbers are simulated, not user evidence."""
import collections
import json
import re
import sys
from pathlib import Path

import snapshot
from eval import rules
from eval.baseline_rules_v2 import predict
from experiments.fresher_pool import INDIA

REMOTE = re.compile(r"\bremote\b|anywhere|work from home", re.I)

ROOT = Path(__file__).resolve().parent
FIELD = {"synth_01": "computer science", "synth_02": "computer science", "synth_03": "electronics",
         "synth_04": "mechanical", "synth_05": "biotechnology", "synth_06": "statistics", "synth_07": "electrical",
         "synth_08": "business administration", "synth_09": "chemical", "synth_10": "computer science"}


def profile(resume):
    p = json.loads((ROOT.parent / "eval/reference_profile.json").read_text())
    p.pop("_comment", None)
    p.update(degree_field=FIELD[resume[:8]], graduation_year=2026)
    return p


def postings():
    out = {}
    for name in ("fresher_corpus.jsonl", "fresher_india_corpus.jsonl"):
        f = ROOT / name
        if f.exists():
            for l in f.read_text().splitlines():
                if l.strip():
                    r = json.loads(l)
                    out[r["id"]] = r
    return out


def in_reach(post, prof):
    """Country gate: the job's own location is in a country the student can work in, or the job is remote."""
    loc = post.get("location") or ""
    if not loc.strip() or REMOTE.search(loc):
        return True
    return "IN" not in prof["work_authorization"] or bool(INDIA.search(loc))


def verdict(post, label, prof, variant):
    if "country" in variant and not in_reach(post, prof):
        return "ineligible"
    if "lenient" in variant:
        ye = (label.get("fields") or {}).get("years_experience")
        if ye and isinstance(ye.get("value"), dict) and (ye["value"].get("min") or 0) <= 1:
            label = {**label, "fields": {**label["fields"], "years_experience": None}}
    return rules.judge(label, prof)["overall"]


def main(path, variant=""):
    P = postings()
    cache, c = {}, collections.Counter()
    for l in Path(path).read_text().splitlines():
        r = json.loads(l)
        post = P[r["posting"]]
        if post["id"] not in cache:
            cache[post["id"]] = predict(post["title"], snapshot.text_of(post["text_hash"]) or "")
        v = verdict(post, cache[post["id"]], profile(r["resume"]), variant)
        bucket = "rejected" if r["relevance"] == 0 else "wanted"
        c[(bucket, v)] += 1
    for b in ("rejected", "wanted"):
        tot = sum(n for (x, _), n in c.items() if x == b)
        hid = c[(b, "ineligible")]
        print(f"{b:9s} {tot:4d} jobs, filter hides {hid:4d} ({hid / max(tot, 1):.0%})  "
              f"eligible {c[(b, 'eligible')]}, unclear {c[(b, 'unclear')]}")
    return c


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "")
