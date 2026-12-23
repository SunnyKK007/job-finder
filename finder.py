"""Job finder: fetches jobs, filters and scores them against your profile,
writes drafts, and builds a dashboard. It never applies or sends anything.

Run:  python3 finder.py
Output: output/jobs.json and output/dashboard.html
"""
import html, json, re, sys, time, threading, concurrent.futures as cf
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import requests

import config as C
import eligibility as E
import pay as PAY
import drafts
import pdfs
import snapshot
import cards
import trust

ROOT = Path(__file__).parent
OUT = ROOT / "output"
CACHE = OUT / "cache"
SEEN_FILE = OUT / "seen.json"
UA = {"User-Agent": "personal-job-finder/2.0", "Accept-Encoding": "gzip, deflate"}
NOW = datetime.now(timezone.utc)

# Per-source health: jobs fetched and errors, printed at the end of each run.
HEALTH, _lock = {}, threading.Lock()


def note(source, jobs=0, error=None, scanned=None):
    """Record per-source results. 'scanned' is how many postings the source returned before filtering."""
    with _lock:
        h = HEALTH.setdefault(source, {"jobs": 0, "scanned": None, "errors": []})
        h["jobs"] += jobs
        if scanned is not None:
            h["scanned"] = (h["scanned"] or 0) + scanned
        if error and len(h["errors"]) < 3:
            h["errors"].append(error)


def http(method, url, source, **kw):
    try:
        r = requests.request(method, url, headers=UA, timeout=25, **kw)
        if not r.ok:
            note(source, error=f"HTTP {r.status_code} {url[:90]}")
            return None
        return r.json()
    except Exception as e:
        note(source, error=f"{type(e).__name__} {url[:90]}")
        return None


def strip_html(s, escaped=False):
    """Remove tags, keeping sentence breaks. Greenhouse sends escaped HTML, so unescape it first."""
    s = s or ""
    if escaped:
        s = html.unescape(s)
    s = re.sub(r"<(br|/p|/li|/div|/h\d|/ul|/tr)\b[^>]*>", ". ", s, flags=re.I)
    s = re.sub(r"<li\b[^>]*>", " • ", s, flags=re.I)
    s = re.sub(r"</?[a-zA-Z][^>]*>", " ", s)
    s = html.unescape(s)
    s = re.sub(r"(\.\s*){2,}", ". ", s)
    return re.sub(r"\s+", " ", s).strip()


def name(slug):
    return C.COMPANY_NAMES.get(slug, slug.replace("-", " ").title())


def any_re(patterns, text):
    return [p for p in patterns if re.search(p, text)]


# ---------------------------------------------------------------- title checks

def excluded_title(title):
    t = re.sub(r"[_|]+", " ", title.lower())
    if any_re(C.EXCLUDE_TITLE, t):
        return True
    if re.search(r"\bmanager\b", t) and not re.search(C.MANAGER_OK, t):
        return True
    return False


def is_bio_company(company):
    c = company.lower()
    return any(c == b or c.startswith(b + " ") for b in C.BIO_COMPANIES)


def track_of(title, company=""):
    """Track for a title. Pharma/biotech employers send their AI and data roles to the Bio track."""
    t = title.lower()
    bio_co = is_bio_company(company)
    usable = {k: v for k, v in C.TRACKS.items() if bio_co or not v.get("only_bio")}
    bio = C.TRACKS["Bio / Pharma AI"]
    if not bio_co and any_re(bio["bio_title"], t):
        return "Bio / Pharma AI", bool(any_re(bio["strong"], t))
    for key in ("strong", "title"):
        for track, spec in usable.items():
            if any_re(spec[key], t):
                return ("Bio / Pharma AI" if bio_co and track != "Product (APM / PM)"
                        and track != "Founder's Office / Strategy" else track), key == "strong"
    return None, False


def visa_ease(location):
    ll = location.lower()
    hits = [(pts, label) for pat, pts, label in C.VISA_EASE if re.search(pat, ll)]
    return max(hits) if hits else (None, None)


def title_ok(title):
    return bool(track_of(title)[0]) and not excluded_title(title)


# ---------------------------------------------------------------- sources

def from_greenhouse(slug):
    src = f"greenhouse:{slug}"
    d = http("GET", f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs", src, params={"content": "true"})
    for j in (d or {}).get("jobs", []):
        offices = [o.get("name", "") for o in j.get("offices") or []]
        yield dict(company=j.get("company_name") or name(slug), title=j.get("title", ""),
                   location=(j.get("location") or {}).get("name", ""), extra_loc=offices,
                   url=j.get("absolute_url", ""), text=strip_html(j.get("content"), escaped=True),
                   posted=j.get("first_published") or j.get("updated_at", ""), updated=j.get("updated_at", ""),
                   source="Greenhouse")


def from_lever(slug):
    src = f"lever:{slug}"
    for j in http("GET", f"https://api.lever.co/v0/postings/{slug}", src, params={"mode": "json"}) or []:
        cats = j.get("categories") or {}
        locs = cats.get("allLocations") or [cats.get("location", "")]
        text = " ".join([j.get("descriptionPlain", "")] +
                        [f"{l.get('text', '')}: {strip_html(l.get('content'))}" for l in j.get("lists", [])] +
                        [j.get("additionalPlain", "")])
        posted = datetime.fromtimestamp(j["createdAt"] / 1000, timezone.utc).isoformat() if j.get("createdAt") else ""
        yield dict(company=name(slug), title=j.get("text", ""), location=" / ".join(filter(None, locs)),
                   countries=[j.get("country") or ""], remote=j.get("workplaceType") == "remote",
                   url=j.get("hostedUrl", ""), text=text, posted=posted, source="Lever")


def from_ashby(slug):
    src = f"ashby:{slug}"
    d = http("GET", f"https://api.ashbyhq.com/posting-api/job-board/{slug}", src, params={"includeCompensation": "true"})
    for j in (d or {}).get("jobs", []):
        places = [j] + list(j.get("secondaryLocations") or [])
        locs = [p.get("location", "") for p in places]
        countries = [((p.get("address") or {}).get("postalAddress") or {}).get("addressCountry", "") for p in places]
        yield dict(company=name(slug), title=j.get("title", ""), location=" / ".join(filter(None, locs)),
                   countries=countries, remote=(j.get("workplaceType") or "").lower() == "remote",
                   url=j.get("jobUrl", ""), text=j.get("descriptionPlain", ""), posted=j.get("publishedAt", ""),
                   source="Ashby", pay=(j.get("compensation") or {}).get("compensationTierSummary", ""))


def from_smartrecruiters(entry):
    """entry is a company id, or "id@cc" to read only that country's postings (for example BoschGroup@in)."""
    slug, _, country = entry.partition("@")
    src = f"smartrecruiters:{entry}"
    offset, rows = 0, []
    while True:
        params = {"limit": 100, "offset": offset}
        if country:
            params["country"] = country
        d = http("GET", f"https://api.smartrecruiters.com/v1/companies/{slug}/postings", src, params=params)
        if not d:
            break
        rows += d.get("content", [])
        offset += 100
        if offset >= d.get("totalFound", 0) or offset > 1000:
            break
    note(src, scanned=len(rows))
    for j in rows:
        if re.search(r"\btest\b", j.get("name", "").lower()):
            continue
        fits = title_ok(j.get("name", ""))
        if not fits and not country:  # country-filtered (India) entries keep every role for the history
            continue
        det = http("GET", f"https://api.smartrecruiters.com/v1/companies/{slug}/postings/{j['id']}", src) or {}
        sections = (det.get("jobAd") or {}).get("sections") or {}
        text = " ".join(f"{s.get('title', '')}. {strip_html(s.get('text'))}" for s in sections.values() if isinstance(s, dict))
        loc = j.get("location") or {}
        yield dict(company=name(slug), title=j["name"], location=loc.get("fullLocation", ""),
                   countries=[(loc.get("country") or "").upper()], remote=bool(loc.get("remote")),
                   url=det.get("postingUrl") or f"https://jobs.smartrecruiters.com/{slug}/{j['id']}",
                   text=text, posted=j.get("releasedDate", ""), source="SmartRecruiters", history_only=not fits)


def from_workable(slug):
    src = f"workable:{slug}"
    rows, token = [], None
    for _ in range(30):
        body = {"query": "", "location": [], "department": [], "worktype": [], "remote": []}
        if token:
            body["token"] = token
        d = http("POST", f"https://apply.workable.com/api/v3/accounts/{slug}/jobs", src, json=body)
        if not d:
            break
        rows += d.get("results", [])
        token = d.get("nextPage")
        if not token:
            break
        time.sleep(0.3)
    note(src, scanned=len(rows))
    for j in rows:
        if not title_ok(j.get("title", "")):
            continue
        time.sleep(0.3)  # Workable rate-limits bursts
        det = http("GET", f"https://apply.workable.com/api/v2/accounts/{slug}/jobs/{j['shortcode']}", src) or {}
        text = strip_html(" ".join(det.get(k) or "" for k in ("description", "requirements", "benefits")))
        locs = j.get("locations") or [j.get("location") or {}]
        yield dict(company=name(slug), title=j["title"],
                   location=" / ".join(", ".join(filter(None, [l.get("city"), l.get("country")])) for l in locs),
                   countries=[l.get("countryCode", "") for l in locs], remote=j.get("workplace") == "remote",
                   url=f"https://apply.workable.com/{slug}/j/{j['shortcode']}/", text=text,
                   posted=j.get("published", ""), source="Workable")


def from_gem(slug):
    src = f"gem:{slug}"
    for j in http("GET", f"https://api.gem.com/job_board/v0/{slug}/job_posts/", src) or []:
        loc = j.get("location")
        loc = loc.get("name", "") if isinstance(loc, dict) else (loc or "")
        yield dict(company=name(slug), title=j.get("title") or j.get("name", ""), location=loc,
                   url=j.get("absolute_url", ""), text=strip_html(j.get("content")),
                   posted=j.get("first_published_at") or j.get("updated_at", ""), source="Gem")


def from_workday(entry):
    tenant, wd, site, display = entry
    src = f"workday:{tenant}"
    base = f"https://{tenant}.wd{wd}.myworkdayjobs.com/wday/cxs/{tenant}/{site}"
    paths, scanned = {}, set()
    searches = [(t, C.WORKDAY_PAGES, True) for t in C.WORKDAY_SEARCHES]
    if tenant in C.WORKDAY_FRESHER_TENANTS:
        searches += [(t, 1, False) for t in C.WORKDAY_FRESHER_SEARCHES]
    for term, pages, filtered in searches:
        for page in range(pages):
            d = http("POST", base + "/jobs", src,
                     json={"appliedFacets": {}, "limit": 20, "offset": page * 20, "searchText": term})
            posts = (d or {}).get("jobPostings", [])
            for p in posts:
                scanned.add(p.get("externalPath"))
                if p.get("externalPath") and (not filtered or title_ok(p.get("title", ""))):
                    paths[p["externalPath"]] = p
            if len(posts) < 20:
                break
    note(src, scanned=len(scanned))
    for path, p in paths.items():
        info = (http("GET", base + path, src) or {}).get("jobPostingInfo") or {}
        if not info:
            continue
        req = info.get("jobRequisitionLocation") or {}
        code = ((req.get("country") or {}).get("alpha2Code")) or ""
        loc = info.get("location") or p.get("locationsText", "")
        title = info.get("title", p.get("title", ""))
        yield dict(company=display, title=title, location=loc, history_only=not title_ok(title),
                   countries=[code, (info.get("country") or {}).get("descriptor", "")],
                   url=info.get("externalUrl", ""), text=strip_html(info.get("jobDescription")),
                   posted=info.get("startDate", ""), source="Workday")


def from_amazon(country):
    """Amazon's public job search, one country at a time, searched by role keyword."""
    src = f"amazon:{country}"
    seen, scanned = set(), 0
    for term in C.WORKDAY_SEARCHES + ["business analyst", "applied scientist"]:
        d = http("GET", "https://www.amazon.jobs/en/search.json", src,
                 params={"base_query": term, "country": country, "result_limit": 100})
        rows = (d or {}).get("jobs", [])
        scanned += len(rows)
        for j in rows:
            if j.get("id_icims") in seen or not title_ok(j.get("title", "")) or j.get("is_intern"):
                continue
            seen.add(j.get("id_icims"))
            text = strip_html(f"{j.get('description', '')}<br>Basic qualifications: {j.get('basic_qualifications', '')}"
                              f"<br>Preferred qualifications: {j.get('preferred_qualifications', '')}")
            try:
                posted = datetime.strptime(re.sub(r"\s+", " ", j.get("posted_date", "")), "%B %d, %Y").replace(tzinfo=timezone.utc).isoformat()
            except ValueError:
                posted = ""
            yield dict(company="Amazon", title=j["title"], location=j.get("normalized_location") or j.get("location", ""),
                       countries=[j.get("country_code", "")], url="https://www.amazon.jobs" + j.get("job_path", ""),
                       text=text, posted=posted, source="Amazon")
    note(src, scanned=scanned)


def from_remotive():
    """One call per 6 hours (Remotive asks for at most 4 calls a day)."""
    cache = CACHE / "remotive.json"
    if cache.exists() and time.time() - cache.stat().st_mtime < 6 * 3600:
        d = json.loads(cache.read_text())
    else:
        d = http("GET", "https://remotive.com/api/remote-jobs", "remotive")
        if d:
            cache.write_text(json.dumps(d))
    for j in (d or {}).get("jobs", []):
        yield dict(company=j.get("company_name", ""), title=j.get("title", ""),
                   location="Remote: " + (j.get("candidate_required_location") or "Anywhere"), remote=True,
                   url=j.get("url", ""), text=strip_html(j.get("description")), posted=j.get("publication_date", ""),
                   source="Remotive", pay=j.get("salary", ""))


def from_arbeitnow():
    for page in range(1, 6):
        d = http("GET", "https://www.arbeitnow.com/api/job-board-api", "arbeitnow", params={"page": page})
        for j in (d or {}).get("data", []):
            yield dict(company=j.get("company_name", ""), title=j.get("title", ""),
                       location=j.get("location") or "", remote=bool(j.get("remote")),
                       url=j.get("url", ""), text=strip_html(j.get("description")),
                       posted=datetime.fromtimestamp(j.get("created_at", 0), timezone.utc).isoformat(),
                       source="Arbeitnow", visa_flag=bool(j.get("visa_sponsorship")))


def from_japandev():
    d = http("GET", "https://api.japan-dev.com/api/v1/jobs", "japandev", params={"limit": 2000})
    for row in (d or {}).get("data", []):
        a = row.get("attributes") or {}
        if a.get("is_internship") or a.get("is_japanese_only"):
            continue
        co = a.get("company") or {}
        lo, hi = a.get("salary_min"), a.get("salary_max")
        pay = f"¥{lo / 1e6:.1f}M – ¥{hi / 1e6:.1f}M" if lo and hi else ""
        skills = ", ".join(s.get("name", "") for s in a.get("skills") or [])
        jp = a.get("japanese_level_enum") or ""
        full = ""
        if title_ok(a.get("title", "")) and a.get("slug"):
            # the list only has a one-line intro; the detail call has the whole posting
            det = http("GET", f"https://api.japan-dev.com/api/v1/jobs/{a['slug']}", "japandev") or {}
            full = strip_html(((det.get("data") or {}).get("attributes") or {}).get("raw_content") or "")
        yield dict(company=co.get("name", ""), title=a.get("title", ""), location=(a.get("location") or "Japan") + ", Japan",
                   countries=["JP"], remote=a.get("remote_level") not in (None, "remote_level_none"),
                   url=f"https://japan-dev.com/jobs/{co.get('slug', '')}/{a.get('slug', '')}",
                   text=f"{full or a.get('intro') or ''} Skills: {skills}. {jp}. {a.get('candidate_location') or ''}",
                   posted=a.get("published_at", ""), source="Japan Dev", pay=pay,
                   japanese=("required" if re.search(r"business|fluent|native", jp) else
                             "not required" if re.search(r"not_required|none|basic", jp) else None))


def from_simplify():
    """SimplifyJobs' New-Grad list: every row is a curated new-grad role. No description, so the
    text is built from its fields (degrees accepted, sponsorship) for the eligibility checks."""
    d = http("GET", "https://raw.githubusercontent.com/SimplifyJobs/New-Grad-Positions/dev/.github/scripts/listings.json",
             "simplify") or []
    note("simplify", scanned=len(d))
    city = {"NYC": "New York, NY", "SF": "San Francisco, CA", "Remote in USA": "Remote, United States"}
    rows = []
    for x in d:
        if not (x.get("active") and x.get("is_visible")) or x.get("category") not in C.BOARDS["simplify_categories"]:
            continue
        if not title_ok(x.get("title", "")):
            continue
        degrees = x.get("degrees") or []
        if degrees and "Bachelor's" not in degrees:
            continue  # Master's or PhD only
        spons = x.get("sponsorship") or ""
        text = (f"New grad role for recent graduates, from the SimplifyJobs New-Grad list. "
                f"Degrees accepted: {', '.join(degrees) or 'not stated'}. "
                + ("We do not offer visa sponsorship. " if re.search(r"not offer|citizenship", spons, re.I) else ""))
        locs = [city.get(l, l) for l in x.get("locations") or []]
        posted = datetime.fromtimestamp(x["date_posted"], timezone.utc).isoformat() if x.get("date_posted") else ""
        rows.append(dict(company=x.get("company_name", ""), title=x.get("title", ""), location=" / ".join(locs),
                         url=x.get("url", ""), text=text, posted=posted, source="SimplifyJobs"))

    def full_text(row):
        """The list has no description: read the live posting page so the same checks (years, degree,
        language) apply. Pages built by JavaScript return little text; those keep the list's fields only."""
        try:
            r = requests.get(row["url"], headers=UA, timeout=15)
            page = re.sub(r"<(script|style|noscript)\b.*?</\1>", " ", r.text, flags=re.S | re.I) if r.ok else ""
            body = strip_html(page)
            if len(body) > 800 and re.search(r"qualification|requirement|experience|you have|about you", body, re.I):
                row["text"] += " " + body[:20000]
        except requests.RequestException:
            pass
        return row

    with cf.ThreadPoolExecutor(8) as ex:
        yield from ex.map(full_text, rows)


def fetch_all():
    B = C.BOARDS
    # Company boards first, aggregators last, so duplicates keep the company's own posting.
    tasks = [(from_greenhouse, s) for s in B["greenhouse"]] + [(from_lever, s) for s in B["lever"]] + \
            [(from_ashby, s) for s in B["ashby"]] + [(from_smartrecruiters, s) for s in B["smartrecruiters"]] + \
            [(from_workable, s) for s in B["workable"]] + [(from_gem, s) for s in B["gem"]] + \
            [(from_workday, s) for s in B["workday"]] + [(from_amazon, c) for c in B["amazon_countries"]] + \
            [(from_remotive, None), (from_arbeitnow, None), (from_japandev, None), (from_simplify, None)]

    def run(t):
        fn, arg = t
        label = fn.__name__[5:] + (f":{arg[0] if isinstance(arg, tuple) else arg}" if arg else "")
        try:
            rows = list(fn(arg) if arg else fn())
        except Exception as e:
            note(label, error=f"{type(e).__name__}: {e}")
            rows = []
        note(label, jobs=len(rows))
        return rows

    with cf.ThreadPoolExecutor(12) as ex:
        return [j for batch in ex.map(run, tasks) for j in batch]


# ---------------------------------------------------------------- text analysis

def sentences(text):
    return [s for s in re.split(r"(?<=[.!?;])\s+|\s[•·▪]\s|\s-\s", text) if s.strip()]


def positive_hits(patterns, text):
    """Patterns that match in a sentence without a negation just before the match."""
    hits = set()
    for s in sentences(text):
        for p in patterns:
            m = re.search(p, s)
            if m and not re.search(C.NEGATION, s[max(0, m.start() - 60):m.start()]):
                hits.add(p)
    return sorted(hits)


def region_of(location, countries, text, remote):
    found = set()
    parts = [p.strip() for p in re.split(r"[/;|]| or |\n", location) if p.strip()]
    for part in parts:
        m = re.search(r",\s*([A-Z]{2})\b(?!\w)", part)
        if m and m.group(1) in C.US_STATES and not re.search(r"india|japan|germany|spain|italy", part.lower()):
            found.add("US")
            continue
        if (m and m.group(1) in C.CA_PROVINCES) or re.search(r"canada|ontario|british columbia", part.lower()):
            continue
        if re.search(C.US_CODE, part):
            found.add("US")
        pl = part.lower()
        for region, words in C.REGIONS.items():
            if any(re.search(r"(?<![a-z])" + re.escape(w) + r"(?![a-z])", pl) for w in words):
                found.add(region)
    for c in countries or []:
        c = (c or "").strip()
        r = C.COUNTRY_CODES.get(c.upper()) or next((reg for reg, ws in C.REGIONS.items() if c.lower() in ws), None)
        if r:
            found.add(r)
    ll = location.lower()
    if not found and (remote or "remote" in ll) and re.search(r"anywhere|worldwide|global", ll):
        found.add("Remote (global)")
    if not found and not re.search(r"canada|americas|latam|apac|singapore|australia|brazil|mexico", ll):
        head = text[:500].lower()  # e.g. "Hybrid" locations: look in the opening of the description
        for region, words in C.REGIONS.items():
            if any(len(w) > 3 and re.search(r"(?<![a-z])" + re.escape(w) + r"(?![a-z])", head) for w in words):
                found.add(region)
    return sorted(found)


BENEFITS = (r"(health|medical|dental|vision|life)\s*(,|and|&)?\s*(insurance|benefits?|coverage|plans?|care benefits)"
            r"|wellness|well-being|wellbeing|mental health|healthcare (coverage|benefits|plans?|insurance)|"
            r"health and safety|private health|health,? dental|parental|care leave|medical conditions?")
INDUSTRY_LIST = r"(industries|sectors|verticals|customers|clients|domains)\b[^.]{0,25}(like|such as|including|across|from)[^.]{0,160}"


def is_healthcare(title, text):
    if any_re(C.HEALTHCARE, title.lower()):
        return True
    clean = re.sub(INDUSTRY_LIST, " ", re.sub(BENEFITS, " ", text))
    return len(any_re(C.HEALTHCARE, clean)) >= 3


def visa_state(text, company, arbeitnow_flag=False):
    if any_re(C.VISA_DENIED, text):
        return "denied"
    if arbeitnow_flag or positive_hits(C.VISA_OFFERED, text):
        return "offered"
    if company.lower() in C.KNOWN_SPONSORS:
        return "known sponsor"
    return "unclear"


def japanese_needed(text):
    if re.search(C.JAPANESE_NOT_REQUIRED, text):
        return "not required"
    return "required" if positive_hits(C.JAPANESE_REQUIRED, text) else None


def age_days(posted):
    if not posted:
        return None
    try:
        dt = datetime.fromisoformat(posted.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return max(0, (NOW - dt).days)
    except ValueError:
        return None


# ---------------------------------------------------------------- scoring

def skill_label(pattern):
    """Readable name for a skill regex, e.g. 'a/b test(s|ing)?' -> 'a/b test'."""
    s = re.sub(r"\([^)]*\)\??", "", pattern).split("|")[0]
    s = re.sub(r"\[(\w)\w*\]", r"\1", s)
    return re.sub(r"s\?$", "", s).replace("\\", "").replace("?", "").strip()


def score(job, strong_title, text_l):
    s, why = (20, ["Early-career title"]) if strong_title else (15, [f"Title fits {job['track']}"])

    g = job["group"]
    if g == "fresher":
        s += 30
        why.append(job["fit"])
    elif g == "likely":
        s += 12
        why.append("Entry-level title, no experience asked: likely open to freshers")
    else:
        s -= 10
        fit = job["fit"] if job["fit"].startswith("Stretch") else f"Stretch: {job['fit'].lower()}"
        why.append(f"{fit}. Apply with a referral")

    hits = [k for k in C.SKILLS if re.search(r"\b(" + k + r")\b", text_l)]
    job["skill_pts"] = min(30, sum(C.SKILLS[k] for k in hits))  # replaced by resume fit when a resume is found
    s += job["skill_pts"]
    job["skills"] = [skill_label(k) for k in hits]
    if hits:
        why.append("Skills match: " + ", ".join(job["skills"][:6]))

    if "India" in job["regions"]:
        s += 8
    elif job.get("visa_ease") is not None:
        s += job["visa_ease"]
        why.append(job["visa_note"])
    if job["track"] == "Bio / Pharma AI":
        s += 12
        why.append("Pharma / biotech: your Biotech + Bioinformatics degree is an advantage here")
    v = job["visa"]
    if v == "offered":
        s += 10
        why.append("Visa or relocation support offered")
    elif v == "known sponsor":
        why.append("Company is a known visa sponsor")
    elif v == "unclear":
        if job["regions"] == ["US"]:
            s -= 10
            why.append("US role, visa not mentioned: H-1B odds are low for entry level")
        else:
            s -= 5
            why.append("Abroad, visa not mentioned: ask before applying")

    if job["japanese"] == "required":
        s -= 25
        why.append("Japanese required")
    elif job["japanese"] == "not required":
        why.append("Japanese not required")
    if job["healthcare"]:
        s += 5
        why.append("Healthcare: your 360 Technology experience fits")
    if job["age"] is not None and job["age"] > C.STALE_DAYS:
        s -= 10
        why.append(f"Posted {job['age']} days ago")
    return max(0, min(100, s)), why


LOC_WORDS = re.compile(r"\b(us|usa|uk|india|remote|hybrid|onsite|on-site|emea|apac|europe|germany|france|spain|"
                       r"sweden|poland|ireland|canada|japan|singapore|netherlands|switzerland|belgium)\b", re.I)


def title_core(title, location):
    """The title without trailing location parts, so "Graduate - Data & AI - US - Cambridge, MA" and the same role
    in Gothenburg share a key. A dash-separated tail is dropped when its words are place words or appear in the
    posting's location."""
    loc = set(re.findall(r"[a-z]{2,}", (location or "").lower()))
    parts = re.split(r"\s+[-–|]\s+", title)
    while len(parts) > 1:
        words = re.findall(r"[a-z]{2,}", parts[-1].lower())
        if words and all(w in loc or LOC_WORDS.fullmatch(w) for w in words):
            parts.pop()
        else:
            break
    return " - ".join(parts)


REQ_ID = re.compile(r"(?:^|[^a-z0-9])((?:r|jr|req)[-_]?\d{5,})(?:$|[^0-9])", re.I)


def norm(s):
    s = re.sub(r"\b(inc|llc|ltd|gmbh|bv|b\.v|se|ag|plc|pvt|private|limited|technologies|co)\b\.?", "", s.lower())
    return re.sub(r"[^a-z0-9]+", "", s)


DROPPED, DROP_LOG = Counter(), []


def process(raw):
    jobs, by_key, by_text, by_req, seen_urls = [], {}, {}, {}, set()
    for j in raw:
        if not j.get("url") or not re.match(r"^https?://", j["url"]) or j["url"] in seen_urls:
            continue
        seen_urls.add(j["url"])
        title = re.sub(r"\s+", " ", j["title"]).strip()
        j["title"] = title
        track, strong = track_of(title, j["company"])
        if not track or excluded_title(title):
            continue
        text_l = (title + ". " + j["text"]).lower()
        if re.search(C.NOT_FOR_FRESHERS, text_l):
            DROPPED["Says not for new graduates"] += 1
            continue
        regions = region_of(j["location"] + " / " + " / ".join(j.get("extra_loc") or []),
                            j.get("countries"), j["text"], j.get("remote"))
        if not regions:
            continue
        if len(j["text"]) < 300 and j["source"] != "SimplifyJobs":
            DROPPED["Posting text missing"] += 1
            continue
        a = E.assess(title, j["text"])
        group, reason = E.verdict(a, title)
        if group == "drop":
            DROPPED[re.sub(r"\d+", "N", reason.split(":")[0].split('"')[0]).strip()] += 1
            DROP_LOG.append(dict(company=j["company"], title=title, url=j["url"], reason=reason))
            continue
        y = a["req_min"]
        ctc = PAY.lpa(j.get("pay", ""), j["text"])
        if ctc and C.MIN_CTC_LPA and ctc[1] < C.MIN_CTC_LPA:
            DROPPED[f"Pay below {C.MIN_CTC_LPA} LPA"] += 1
            DROP_LOG.append(dict(company=j["company"], title=title, url=j["url"], reason=f"Pay {ctc[0]}-{ctc[1]} LPA"))
            continue
        abroad = "India" not in regions and "Remote (global)" not in regions
        visa = visa_state(text_l, j["company"], j.pop("visa_flag", False)) if abroad else "n/a"
        if visa == "denied":
            continue
        jp = j.pop("japanese", None) or (japanese_needed(text_l) if "Japan" in regions else None)

        key = norm(j["company"]) + "|" + norm(title_core(title, j["location"]))
        req = REQ_ID.search(j["url"].rsplit("/", 1)[-1])
        rkey = norm(j["company"]) + "|req|" + req.group(1).lower().replace("-", "").replace("_", "") if req else None
        if key not in by_key and rkey in by_req:  # same requisition number from another source
            key = by_req[rkey]
        tkey = norm(j["company"]) + "|" + str(hash(re.sub(r"\W+", " ", j["text"].lower())[:3000]))
        if len(j["text"]) < 300:  # short or missing texts would collide across different roles
            tkey = None
        if key not in by_key and tkey in by_text:  # same text under a slightly different title: same role
            key = by_text[tkey]
        if key in by_key:  # same role from another source or city: merge locations
            first = by_key[key]
            first["copies"] = first.get("copies", 1) + 1
            city = re.split(r"[,(]", j["location"] or "")[0].strip().lower()
            if city and city not in first["location"].lower():  # "London, UK" and "London, United Kingdom" are one place
                first["location"] += " / " + j["location"]
                first["n_locations"] = first.get("n_locations", 1) + 1
            first["regions"] = sorted(set(first["regions"]) | set(regions))
            continue

        j.update(group=group, fit=reason, big=j["company"].lower() in C.BIG_COMPANIES,
                 ctc=(f"{ctc[0]:.0f} LPA" if ctc[0] == ctc[1] else f"{ctc[0]:.0f}-{ctc[1]:.0f} LPA") if ctc else "")
        j.update(track=track, regions=regions, remote=bool(j.get("remote")), min_years=y, visa=visa,
                 japanese=jp, healthcare=is_healthcare(title, text_l) or track == "Bio / Pharma AI", resume=C.TRACKS[track]["resume"],
                 age=min(filter(lambda x: x is not None, [age_days(j.get("posted", "")), age_days(j.get("updated", ""))]),
                         default=None), pay=j.get("pay", ""))
        j["visa_ease"], j["visa_note"] = visa_ease(j["location"]) if abroad else (None, None)
        j["score"], j["why"] = score(j, strong, text_l)
        try:
            j["reqs"] = cards.requirements(title, j["text"])
        except Exception:
            j["reqs"] = []
        j["id"] = re.sub(r"\W+", "", j["url"])[-48:]
        by_key[key] = j
        if tkey:
            by_text.setdefault(tkey, key)
        if rkey:
            by_req.setdefault(rkey, key)
        jobs.append(j)
    jobs.sort(key=lambda x: -x["score"])
    return jobs


# ---------------------------------------------------------------- main

def make_cover_pdfs(jobs):
    """PDF + editable .txt cover letter per drafted job. Letters you edited are never overwritten:
    their PDF is rebuilt from your text instead. Unedited letters for closed jobs are removed."""
    import hashlib
    folder = OUT / "cover_letters"
    folder.mkdir(exist_ok=True)
    reg_file = folder / ".generated.json"
    reg = json.loads(reg_file.read_text()) if reg_file.exists() else {}
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    edited = {s for s in reg if (folder / f"{s}.txt").exists() and sha(folder / f"{s}.txt") != reg[s]}
    keep, made = set(), 0
    for j in jobs:
        stem = f"{pdfs.safe_name(j['company'])}_{pdfs.safe_name(j['title'])}"
        keep.add(stem)
        txt = folder / f"{stem}.txt"
        try:
            if stem in edited:
                pdfs.render(txt.read_text(), folder / f"{stem}.pdf", f"Cover Letter - {pdfs.NAME}")
            else:
                pdfs.write_for_job(j, folder)
                reg[stem] = sha(txt)
                made += 1
            j["pdf"] = f"cover_letters/{stem}.pdf"
            j["pdf_edited"] = stem in edited
        except Exception as e:
            note("cover-letter-pdf", error=f"{stem}: {type(e).__name__}: {e}")
    for stem in list(reg):
        if stem not in keep and stem not in edited:
            for ext in (".txt", ".pdf"):
                (folder / f"{stem}{ext}").unlink(missing_ok=True)
            del reg[stem]
    reg_file.write_text(json.dumps(reg, indent=1))
    print(f"  {made} cover letter PDFs written, {len(edited & keep)} edited by you kept")


def main():
    OUT.mkdir(exist_ok=True)
    CACHE.mkdir(exist_ok=True)
    t0 = time.time()
    print("Fetching jobs...")
    raw = fetch_all()
    print(f"  {len(raw)} jobs fetched")
    bad = [k for k, v in HEALTH.items() if v["errors"] or not (v["scanned"] if v["scanned"] is not None else v["jobs"])]
    if HEALTH and len(bad) > 0.5 * len(HEALTH):
        # Most sources failed (no internet, VPN, rate limit): keep yesterday's dashboard and history untouched.
        print(f"  {len(bad)} of {len(HEALTH)} sources failed. Looks like a network problem: dashboard and history "
              f"left as they were. Run again when online.")
        sys.exit(1)
    try:  # the history must never break the daily run
        n, new = snapshot.save(raw)
        print(f"  History: {n} postings saved for today, {new} new texts")
    except Exception as e:
        print(f"  History not saved: {type(e).__name__}: {e}")
    raw = [j for j in raw if not j.pop("history_only", False)]  # kept for the history, not shown on the dashboard
    jobs = process(raw)
    try:  # facts from the history: provenance, days open, reposts
        facts = trust.history_facts()
        for j in jobs:
            f = facts.get(snapshot.posting_id(j["url"]))
            j["trust"] = trust.card_line(f) if f else ""
    except Exception as e:
        print(f"  Trust facts skipped: {type(e).__name__}: {e}")
    if getattr(C, "RESUME_FIT", True):
        try:
            import resume_fit
            used = resume_fit.apply(jobs)
            jobs.sort(key=lambda x: -x["score"])
            print(f"  Ranked by resume fit (hybrid_blind) for: {', '.join(used) or 'no resume file found, kept skill points'}")
        except Exception as e:
            print(f"  Resume fit skipped, kept skill points: {type(e).__name__}: {e}")
    print(f"  {len(jobs)} open to a fresher ({sum(j['group'] == 'fresher' for j in jobs)} confirmed, "
          f"{sum(j['group'] == 'likely' for j in jobs)} likely, {sum(j['group'] == 'stretch' for j in jobs)} stretch)")
    print("  Dropped as not for freshers: " + ", ".join(f"{k} {v}" for k, v in DROPPED.most_common(8)))
    (OUT / "dropped.json").write_text(json.dumps(DROP_LOG, indent=1, ensure_ascii=False))

    seen = set(json.loads(SEEN_FILE.read_text())) if SEEN_FILE.exists() else set()
    first_run = not seen
    per_company = {}
    for j in jobs:
        j["new"] = (not first_run) and j["url"] not in seen
        n = per_company.get(j["company"], 0)
        if j["score"] >= C.DRAFT_MIN_SCORE and n < C.DRAFTS_PER_COMPANY:
            j["drafts"] = drafts.make(j)
            per_company[j["company"]] = n + 1
        j.pop("text", None)
        j.pop("extra_loc", None)
        j.pop("countries", None)
        j.pop("updated", None)
    if C.MAKE_COVER_PDFS:
        make_cover_pdfs([j for j in jobs if "drafts" in j])
    # Keep only URLs still open, so the file does not grow forever.
    SEEN_FILE.write_text(json.dumps(sorted({j["url"] for j in jobs} | (seen & {j["url"] for j in raw}))))

    health = {k: HEALTH[k] for k in sorted(HEALTH)}
    for v in health.values():
        if v["scanned"] is None:
            v["scanned"] = v["jobs"]
    failed = {k: v for k, v in health.items() if v["errors"] or v["scanned"] == 0}
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    payload = {"updated": stamp, "jobs": jobs, "sources": health}
    (OUT / "jobs.json").write_text(json.dumps(payload, indent=1, ensure_ascii=False))
    write_dashboard(payload)

    print(f"  {sum('drafts' in j for j in jobs)} with drafts, {sum(j['new'] for j in jobs)} new since last run")
    print(f"  Sources: {len(health) - len(failed)} OK, {len(failed)} with problems")
    for k, v in failed.items():
        print(f"    {k}: {v['scanned']} postings; {'; '.join(v['errors']) or 'returned no postings'}")
    print(f"Done in {time.time() - t0:.0f}s. Open output/dashboard.html")


def write_dashboard(payload=None):
    """Render output/dashboard.html from the template; with no payload, from the last output/jobs.json (design changes need no new run)."""
    payload = payload or json.loads((OUT / "jobs.json").read_text())
    tpl = (ROOT / "dashboard_template.html").read_text().replace("/*__CSS__*/", (ROOT / "ui.css").read_text())
    data = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    (OUT / "dashboard.html").write_text(tpl.replace("/*__DATA__*/null", data))


if __name__ == "__main__":
    import sys
    write_dashboard() if sys.argv[1:] == ["--render"] else main()
