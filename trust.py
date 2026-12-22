"""Posting trust: provenance, days open, reposts and cross-source duplicates, built from the daily history.

Everything here is a plain fact with its evidence, not a verdict. The survival model in survival.py turns the history into
"how likely is this posting to still be open in 14 days".
"""
import re
from collections import defaultdict
from datetime import date
from urllib.parse import urlparse

import snapshot

OFFICIAL_ATS = ("greenhouse.io", "lever.co", "ashbyhq.com", "myworkdayjobs.com", "smartrecruiters.com", "workable.com",
                "gem.com", "amazon.jobs", "icims.com", "successfactors", "taleo.net", "oraclecloud.com", "eightfold.ai")
AGGREGATORS = ("remotive.com", "arbeitnow.com", "japan-dev.com", "simplify.jobs", "linkedin.com", "indeed.", "naukri.com",
               "glassdoor.", "foundit.", "monsterindia", "shine.com", "internshala", "unstop.com", "t.me", "telegram")


def provenance(url, company=""):
    """official_ats | company_site | aggregator | unknown, with the host as evidence."""
    host = (urlparse(url).hostname or "").lower()
    if not host:
        return "unknown", ""
    if any(a in host for a in AGGREGATORS):
        return "aggregator", host
    if any(a in host for a in OFFICIAL_ATS):
        return "official_ats", host
    slug = re.sub(r"[^a-z0-9]", "", company.lower())
    if slug and slug[:6] in host.replace("-", "").replace(".", ""):
        return "company_site", host
    return "unknown", host


def shingles(text, k=5):
    words = re.findall(r"[a-z0-9]+", (text or "").lower())
    return {" ".join(words[i:i + k]) for i in range(max(1, len(words) - k + 1))}


def minhash(text, num_perm=64):
    from datasketch import MinHash
    m = MinHash(num_perm=num_perm)
    for s in shingles(text):
        m.update(s.encode())
    return m


def near_duplicate_groups(items, threshold=0.85, num_perm=64):
    """items: [(key, text)]. Returns {key: group_id} where postings in one group have Jaccard >= threshold (approx.)."""
    from datasketch import MinHashLSH
    lsh = MinHashLSH(threshold=threshold, num_perm=num_perm)
    sigs = {}
    for key, text in items:
        if not text:
            continue
        sigs[key] = minhash(text, num_perm)
        lsh.insert(key, sigs[key])
    parent = {k: k for k in sigs}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for k, m in sigs.items():
        for other in lsh.query(m):
            a, b = find(k), find(other)
            if a != b:
                parent[b] = a
    return {k: find(k) for k in sigs}


def history_facts(days=None):
    """{posting_id: facts} over all snapshot days: first/last seen, days open, still listed, repost count, sources."""
    days = days or snapshot.days()
    if not days:
        return {}
    last_day = days[-1]
    seen = defaultdict(list)
    rows = {}
    source_last = {}  # last day each source returned anything: a broken connector must not look like closed jobs
    for d in days:
        for r in snapshot.load(d):
            seen[r["id"]].append(d)
            rows[r["id"]] = r
            source_last[r["source"] + "|" + r["company"]] = d
    # Near-identical text under a new id at the same company counts as a repost.
    texts = [(i, snapshot.text_of(r["text_hash"])) for i, r in rows.items()]
    groups = near_duplicate_groups(texts)
    members = defaultdict(list)
    for i, g in groups.items():
        members[(rows[i]["company"].lower(), g)].append(i)
    facts = {}
    for i, r in rows.items():
        ds = sorted(seen[i])
        first, last = date.fromisoformat(ds[0]), date.fromisoformat(ds[-1])
        posted = r.get("posted") or ""
        try:
            posted_d = date.fromisoformat(posted[:10])
        except ValueError:
            posted_d = None
        start = min(first, posted_d) if posted_d else first
        group = members.get((r["company"].lower(), groups.get(i)), [i])
        firsts = sorted(min(seen[j]) for j in group)
        reposts = len({f for f in firsts}) - 1
        prov, host = provenance(r["url"], r["company"])
        facts[i] = {"first_seen": ds[0], "last_seen": ds[-1],
                    "still_listed": ds[-1] >= source_last.get(r["source"] + "|" + r["company"], last_day),
                    "days_open": (last - start).days + 1, "posted": posted[:10] or None,
                    "reposts": max(0, reposts), "duplicates_across_sources": len({rows[j]["source"] for j in group}) - 1,
                    "provenance": prov, "host": host}
    return facts


def card_line(f):
    """One short line for the dashboard, e.g. 'Official careers site · open 41 days · reposted 3 times'."""
    parts = {"official_ats": "Official careers site", "company_site": "Company website",
             "aggregator": "Job board copy", "unknown": "Source unverified"}[f["provenance"]]
    out = [parts, f"open {f['days_open']} day{'s' if f['days_open'] != 1 else ''}"]
    if f["reposts"]:
        out.append(f"reposted {f['reposts']} time{'s' if f['reposts'] != 1 else ''}")
    if f["duplicates_across_sources"]:
        out.append(f"also on {f['duplicates_across_sources']} other source{'s' if f['duplicates_across_sources'] != 1 else ''}")
    return " · ".join(out)
