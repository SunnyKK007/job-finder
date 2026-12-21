"""Internship screener: paid, remote, about 6 months, open to a student in India, so it can run
alongside the semester. Reuses finder.py's sources; never applies or sends anything.

Run:  python3 intern_finder.py
Output: output/internships.json and output/internships.html
"""
import json, re, time
from collections import Counter
from datetime import datetime

import config as C
import drafts
import eligibility as E
import finder as F
import pay as PAY

OUT = F.OUT
INTERN = r"\b(intern|interns|internship|trainee|co-?op)\b"
# Roles that fit the profile. Titles outside these are dropped.
FIELD = [r"\bdata\b", r"analy(st|tics)", r"machine learning", r"\bml\b", r"\bai\b", r"artificial intelligence",
         r"\bllm", r"genai|generative", r"\bnlp\b", r"research", r"scien(ce|tist)", r"bioinformatic",
         r"computational", r"software", r"engineer", r"developer", r"backend|back-end|full[- ]?stack",
         r"\bpython\b", r"product", r"strategy", r"founder'?s office", r"quant", r"\bsde\b", r"\bswe\b",
         r"business intelligence|\bbi\b", r"automation", r"cloud|devops|platform|azure|\baws\b|\bgcp\b",
         r"\bweb\b", r"\bjava\b", r"founder.s office", r"\bqa\b|quality assurance|testing", r"cyber ?security|security analyst"]
OFF_FIELD = [r"marketing", r"\bsales\b", r"human resources|\bhr\b|recruit|talent", r"graphic|visual design|ui/ux|ux",
             r"content|copywrit|social media|community", r"\blegal\b|\blaw\b", r"account(ing|ant)|finance|audit|tax",
             r"business development|\bbd\b", r"customer|support|success", r"video|editor|photograph", r"\bsenior\b|\bsr\b|\blead\b", r"data entry"]
# An off-field word is ignored when the title also names a core technical field ("AI & Growth Engineering").
CORE = r"\bai\b|\bml\b|machine learning|\bdata (scien|engineer|analy)|software|engineer|developer"
SENIOR_TITLE = r"\b(senior|sr\.?|principal|staff|lead|manager|director|phd|postdoc)\b"

# Location words that mean someone in India can take the role.
ANYWHERE = r"anywhere|worldwide|global|international|\bapac\b|asia|any location|work from anywhere"
REMOTE = r"\bremote\b|work from home|\bwfh\b|distributed|virtual"
ONSITE_ONLY = (r"\bnot (a )?remote\b|on-?site (only|required|presence|internship|role)|in[- ]office (only|required|internship|role)|"
               r"(work|working) from (the|our) office|\d+ days a week (in|from|at) (the )?office|"
               r"must (be able to )?(work|be) (from|in) (our|the) office|relocat(e|ion) (is )?required")  # a hybrid *location* is checked separately
OTHER_COUNTRY_ONLY = (r"(must|need to|required to|should) (be )?(currently )?(based|located|reside|residing|live|living) "
                      r"in (the )?(us\b|u\.s\.|united states|usa|canada|uk\b|united kingdom|europe|eu\b|germany|"
                      r"france|netherlands|australia|brazil|latam|latin america|mexico|philippines|nigeria|kenya)|"
                      r"(authori[sz]ed|eligible|permission) to work in (the )?(us\b|u\.s\.|united states|usa|canada|uk\b|"
                      r"united kingdom|eu\b|europe|australia)|\b(us|u\.s\.) citizens?( only|ship (is )?required)|"
                      r"\b(cpt|opt)\b|security clearance")

UNPAID = (r"\bunpaid\b|\bno stipend\b|without (a )?stipend|\bvolunteer (role|position|internship|opportunity)\b|"
          r"equity[- ]only|no (monetary |financial )?(compensation|remuneration)|not (a )?paid")
MAYBE_PAID = (r"potential (for )?(a )?(paid )?stipend|stipend (may|might|could) be|(performance|merit)[- ]based stipend|"
              r"stipend based on (your )?performance|(paid|stipend) after (the )?(first|initial|successful)|unpaid (initially|at first|for the first)")
PAID_WORDS = (r"\bpaid internship|\bstipend|\bsalary|\bcompensation|\bremuneration|\bper (month|hour)|/\s*(month|mo|hr|hour)\b|"
              r"\bhourly (rate|wage|pay)|\bcompetitive pay|\bmonthly pay")

WORDNUM = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
           "nine": 9, "ten": 10, "eleven": 11, "twelve": 12}
DURATION = re.compile(r"\b(\d{1,2}|" + "|".join(WORDNUM) + r")(?:\s*(?:-|–|to)\s*(\d{1,2}|"
                      + "|".join(WORDNUM) + r"))?[\s-]*(\+\s*)?(months?|mos?|weeks?|wks?)\b")
FLEXIBLE = (r"part[- ]time|flexible (work(ing)? )?(hours|schedule|timings?)|\b\d{1,2}\s*(?:-|–|to)?\s*\d{0,2}\s*hours?"
            r" (a|per|/) ?week|alongside (your )?(studies|classes|coursework|degree|college)|"
            r"while (you are |you're )?(studying|in (college|school|university))|academic (schedule|calendar)")
STUDENT_OK = (r"\b(current(ly)? (enrolled|pursuing|a student)|students?|undergraduate|pursuing (a |your )?"
              r"(bachelor|b\.?tech|b\.?e|degree)|final[- ]year|pre-final|class of 2027|graduating in 2027)\b")
GRADUATED_ONLY = (r"(must|should) have (already )?(graduated|completed (your|a|their) degree)|"
                  r"recent graduates? only|not open to (current )?students|completed (a )?bachelor'?s degree (is )?required")
SUMMER_ONLY = r"\bsummer\b"

MIN_STIPEND = 18000  # rupees a month; "around ₹20k". Stated stipends below this are dropped.

# Reputable remote, paid options checked by hand. The base list is below; research/*.json files (written by
# hand-checked research runs) are merged in at render time. Fields: company, role, kind, pay, pay_monthly_inr,
# duration, mode, eligibility, fit, deadline (YYYY-MM-DD), link, backing, verified.
TRUSTED = [
    # Fallback entries go here; the research files currently cover every hand-checked option.
]
RESEARCH = F.ROOT / "research"


# Trusted entries outside AI/ML and mainstream software (blockchain, kernels, browsers, GTM roles).
OFF_FIELD_TRUSTED = (r"\bgtm\b|founders? office|bitcoin|ethereum|decentralized|hyperledger|summer of nix|nixos|"
                     r"kernel|igalia|openeuler|\bospp\b")


def load_trusted():
    """Base list plus hand-checked research files, newest facts first, one entry per link; past deadlines dropped."""
    rows = []
    for name in ("startups.json", "global.json", "programs.json"):
        f = RESEARCH / name
        if not f.exists():
            continue
        d = json.loads(f.read_text())
        items = d.get("remote", []) if isinstance(d, dict) else d
        if name == "global.json":  # programs are covered by programs.json; MLH is closed to India
            items = [t for t in items if not re.search(r"summer of code|lfx|outreachy|mlh", (t.get("company", "") + t.get("role", "")).lower())]
        rows += items
    seen, out = set(), []
    today = datetime.now().strftime("%Y-%m-%d")
    for t in rows + TRUSTED:
        link = (t.get("link") or "").strip()
        key = link.rstrip("/").lower() or (t.get("company", "") + t.get("role", "")).lower()
        if not link.startswith("http") or key in seen:
            continue
        if t.get("deadline") and str(t["deadline"]) < today:
            continue
        if re.search(OFF_FIELD_TRUSTED, (t.get("company", "") + " " + t.get("role", "")).lower()):
            continue
        seen.add(key)
        out.append({k: t.get(k) for k in ("company", "role", "kind", "pay", "pay_monthly_inr", "duration", "mode",
                                          "eligibility", "fit", "deadline", "apply_window", "link", "backing", "verified")})
    return out


DROPPED, DROP_LOG = Counter(), []

# Hand-check searches for sites that block automated access (no scraping; these open in your browser).
MANUAL = [
    ("insiderOne: paid remote software internships (stipend listed; verify on the company's own page)",
     "https://www.insiderone.in/internships/remote/paid/for/software"),
    ("Internshala: work from home, data science", "https://internshala.com/internships/work-from-home-data-science-internships/"),
    ("Internshala: work from home, machine learning", "https://internshala.com/internships/work-from-home-machine-learning-internships/"),
    ("Internshala: work from home, Python", "https://internshala.com/internships/work-from-home-python-django-internships/"),
    ("LinkedIn: remote data / ML internships in India",
     "https://www.linkedin.com/jobs/search/?keywords=data%20science%20OR%20machine%20learning%20intern&location=India&f_E=1&f_WT=2"),
    ("LinkedIn: remote AI internships in India",
     "https://www.linkedin.com/jobs/search/?keywords=AI%20intern&location=India&f_E=1&f_WT=2"),
    ("Wellfound: remote internships", "https://wellfound.com/role/r/intern"),
    ("Unstop: internships", "https://unstop.com/internships"),
]


def from_himalayas():
    """Himalayas' public remote-jobs API: internships open to India (including worldwide ones). About 7 calls."""
    rows = []
    for scope in ({"country": "India"}, {"worldwide": "true"}):
        rows += _himalayas_pages(scope)
    F.note("himalayas", jobs=len(rows))
    return rows


def _himalayas_pages(scope):
    rows, page = [], 1
    while page <= 15:
        d = F.http("GET", "https://himalayas.app/jobs/api/search", "himalayas",
                   params={"employment_type": "Intern", "page": page, **scope})
        jobs = (d or {}).get("jobs") or []
        for j in jobs:
            places = j.get("locationRestrictions") or []
            cur, lo, hi = j.get("currency") or "", j.get("minSalary"), j.get("maxSalary")
            period = {"monthly": "per month", "hourly": "per hour"}.get(j.get("salaryPeriod") or "", "per year")
            if period == "per year" and lo:  # interns think in monthly stipends
                lo, hi, period = lo / 12, (hi or lo) / 12, "per month"
            sym = {"INR": "₹", "USD": "$", "EUR": "€", "GBP": "£"}.get(cur, cur + " ")
            pay = (f"{sym}{lo:,.0f}" + (f" to {sym}{hi:,.0f}" if hi and hi != lo else "") + f" {period}") if cur and lo else ""
            posted = datetime.fromtimestamp(j["pubDate"]).isoformat() if j.get("pubDate") else ""
            rows.append(dict(company=j.get("companyName", ""), title=j.get("title", ""),
                             location="Remote: " + (", ".join(places) if places else "Anywhere"), remote=True,
                             countries=[], url=j.get("applicationLink") or j.get("guid") or "",
                             text=F.strip_html(j.get("description") or j.get("excerpt") or ""), posted=posted,
                             source="Himalayas", pay=pay))
        F.note("himalayas", scanned=len(jobs))
        if len(jobs) < 20:
            break
        page += 1
        time.sleep(1)
    return rows


def drop(job, reason):
    DROPPED[reason] += 1
    DROP_LOG.append({"company": job.get("company"), "title": job.get("title"), "url": job.get("url"), "reason": reason})


def is_intern(title):
    return bool(re.search(INTERN, title.lower()))


def strip_intern(title):
    return re.sub(INTERN + r"s?|\bsummer\b|\bwinter\b|\bfall\b|\bspring\b|\b20\d\d\b|[()\-–:|,]", " ", title.lower())


# Only AI/ML, data science / data engineering and software engineering internships are kept.
AI_ML = (r"\bai\b|\bml\b|a\.i\.|artificial intelligence|machine learning|deep learning|\bllms?\b|genai|gen ai|generative|"
         r"\bnlp\b|computer vision|\bcv\b|chatbot|\bagent(ic|s)?\b|\brag\b|applied scien|research (engineer|scientist)|"
         r"bioinformatic|computational")
DATA = r"data scien|data engineer|\bdata\b.{0,20}\b(ai|ml|engineer|scien)|\bquant(itative)? (developer|research)|analytics engineer"
SWE = (r"software|\bsde\b|\bswe\b|back[- ]?end|full[- ]?stack|front[- ]?end|web develop|\bpython\b|\bjava\b|\breact\b|"
       r"\bnode|developer|engineer|engineering|platform|cloud|devops|\bapi\b")
NOT_SWE = (r"\bqa\b|quality assurance|\btest(ing|er)?\b|cyber|security|compliance|network|wordpress|electrical|mechanical|"
           r"civil|hardware|embedded|\bdesign|sales|support|salesforce|\bsap\b|growth hack|seo|marketing|data entry|scraping")


# Titles that are not AI/ML or software work even when they mention AI or data.
OFF_TOPIC = (r"creative|content|copywrit|monitoring|\bm&e\b|analytics|analyst|business|operations|founder|\bgtm\b|"
             r"go-to-market|growth|community|tinker")
# Companies that post many near-identical 'internships' that are really training programmes.
BULK_POSTERS = r"cloud counselage|marketscope|internshiphub|corporate web solutions"


def track(title, company=""):
    core = strip_intern(title)
    if re.search(AI_ML, core):
        return "AI / ML"
    if re.search(DATA, core):
        return "Data Science / Data Engineering"
    if re.search(SWE, core) and not re.search(NOT_SWE, core):
        return "Software Engineering"
    return None


def _unused_track(title, company):
    core = strip_intern(title)
    if re.search(r"research|scien|quant", core):
        return "Research"
    return "Other tech"


def title_ok(title):
    t = title.lower()
    if not is_intern(title) or re.search(SENIOR_TITLE, t):
        return False
    core = strip_intern(title)
    if re.search(r"data entry|marketing|sales|\bhr\b|recruit|content|social media|\blegal\b", core) and not re.search(AI_ML, core):
        return False
    if re.search(OFF_TOPIC, core):
        return False
    return track(title) is not None


def _num(s):
    return WORDNUM.get(s, None) if s and not s.isdigit() else (int(s) if s else None)


def duration_months(text):
    """Internship length in months, from sentences that talk about the internship or its duration."""
    best = None
    for sent in F.sentences(text):
        sl = sent.lower()
        if not re.search(r"intern|duration|period|program|length|tenure|month|commit|starting|start date", sl):
            continue
        if re.search(r"experience|years? of|benefit|leave|notice|probation|vesting|ago|every \d", sl):
            continue
        for m in DURATION.finditer(sl):
            a, b = _num(m.group(1)), _num(m.group(2))
            if a is None:
                continue
            hi = b or a
            months = hi if m.group(4).startswith("mo") else round(hi / 4.33, 1)
            if 1 <= months <= 12 and (best is None or months > best):
                best = months
    return best


def remote_state(job, text_l):
    """'remote' when the role is remote, else None."""
    loc = (job.get("location") or "").lower()
    if re.search(r"\bhybrid\b|on-?site|in[- ]office", loc):
        return None
    if re.search(ONSITE_ONLY, text_l):
        return None
    if job.get("remote") or re.search(REMOTE, loc):
        return "remote"
    if re.search(r"(fully|100%|completely|entirely) remote|remote (internship|position|role|opportunity|work)|"
                 r"work from home internship|this (internship|role|position) is remote", text_l):
        return "remote"
    return None


def india_access(job, text_l):
    """How clearly someone in India can take the role: 'India', 'Anywhere', 'Remote (no region)', or None if another
    country is required."""
    loc = " / ".join([job.get("location") or ""] + list(job.get("extra_loc") or []))
    ll = loc.lower()
    if any(re.search(r"\b" + re.escape(w) + r"\b", ll) for w in C.REGIONS["India"]):
        return "India"
    if re.search(OTHER_COUNTRY_ONLY, text_l):
        return None
    if re.search(ANYWHERE, ll):
        return "Anywhere"
    other = [r for r, words in C.REGIONS.items() if r != "India" and any(re.search(r"\b" + re.escape(w) + r"\b", ll) for w in words)]
    if other or re.search(C.US_CODE, loc) or re.search(r"\b(canada|australia|brazil|mexico|latam|americas|"
                                                       r"philippines|nigeria|kenya|south africa|israel)\b", ll):
        return None
    countries = [c for c in job.get("countries") or [] if c]
    if countries and not any(c.upper() in ("IN", "IND", "INDIA") for c in countries):
        return None
    if re.search(r"\bindia\b|\bindian\b", text_l) and re.search(r"remote|work from home", text_l):
        return "India"
    return "Remote (no region)"


def pay_info(job, text):
    """(state, label, top monthly pay in rupees or None). state: 'stated' (an amount), 'paid' (says paid, no amount), 'none' (not mentioned)."""
    rng = PAY.lpa(job.get("pay") or "", text)
    monthly = round(rng[1] * 1e5 / 12) if rng else None  # PAY ignores amounts under 1 LPA (about ₹8k a month)
    if job.get("pay"):
        return "stated", job["pay"], monthly
    if re.search(MAYBE_PAID, text.lower()):
        return "maybe", "Not guaranteed (performance-based)", None
    if rng:
        lo, hi = rng
        label = f"about ₹{lo * 1e5 / 12 / 1000:,.0f}k" + (f" to ₹{hi * 1e5 / 12 / 1000:,.0f}k" if hi != lo else "")
        return "stated", label + " a month (converted)", monthly
    if re.search(PAID_WORDS, text.lower()):
        return "paid", "Paid, amount not stated", None
    return "none", "Not stated", None


def screen(job):
    title, company = job.get("title", ""), job.get("company", "")
    text = job.get("text") or ""
    tl = text.lower()
    full_l = (title + ". " + text).lower()
    if not title_ok(title):
        return None  # not an internship in a relevant field; not logged, there are thousands
    if re.search(BULK_POSTERS, company.lower()):
        return drop(job, "Bulk-posted training programme")
    if E.posting_language(text) != "english":
        return drop(job, "Not written in English")
    lang = E.language_required(text)
    if lang:
        return drop(job, f"Needs {lang}")
    if re.search(UNPAID, full_l):
        return drop(job, "Unpaid")
    if not remote_state(job, tl):
        return drop(job, "Not remote (on-site or hybrid)")
    access = india_access(job, tl)
    if not access:
        return drop(job, "Remote only inside another country")
    deg = E.advanced_degree_required(text)
    if deg or re.search(r"(pursuing|enrolled in) (a |an )?(master'?s|ms\b|m\.s\.|mba|ph\.?d)(?![^.]{0,40}bachelor)", tl):
        return drop(job, "For Master's / PhD students")
    if re.search(GRADUATED_ONLY, tl):
        return drop(job, "Graduates only")
    if E.grad_window(text) is False:
        return drop(job, "Graduation window excludes 2027")
    lo, _ = E.required_years(E.experience_asks(text))
    if lo is not None and lo >= 1:
        return drop(job, f"Asks {lo}+ years of experience")
    if re.search(C.NOT_FOR_FRESHERS, full_l):
        return drop(job, "Says not for freshers")
    months = duration_months(text)
    if months is not None and months < 3:
        return drop(job, "Shorter than 3 months")
    summer = bool(re.search(SUMMER_ONLY, title.lower())) and (months is None or months < 5)
    if summer:
        return drop(job, "Summer-only internship")
    pay_state, pay_label, monthly = pay_info(job, text)
    if pay_state == "maybe":
        return drop(job, "Stipend not guaranteed")
    if pay_state == "stated" and (monthly is None or monthly < MIN_STIPEND):
        return drop(job, f"Stipend under ₹{MIN_STIPEND // 1000}k a month")
    age = F.age_days(job.get("posted", ""))

    s, why = 0, []
    t = track(title, company)
    s += {"AI / ML": 30, "Data Science / Data Engineering": 24, "Software Engineering": 20}[t]
    why.append(f"Field: {t}")
    if pay_state == "stated":
        s += 30 if monthly >= 30000 else 25
        why.append(f"Pays up to ₹{monthly / 1000:.0f}k a month")
    else:
        s += 8 if pay_state == "paid" else 0
        why.append("Says paid, amount not stated: ask before applying" if pay_state == "paid"
                   else "Stipend not stated: ask before applying")
    if months is None:
        s += 5
        dur = "Not stated"
        why.append("Duration not stated")
    else:
        dur = f"{months:g} months"
        s += 20 if 5 <= months <= 7 else 12 if months >= 4 else 6
        why.append("About 6 months" if 5 <= months <= 7 else f"{months:g} months")
    s += {"India": 15, "Anywhere": 10, "Remote (no region)": 6}[access]
    why.append({"India": "Remote in India", "Anywhere": "Remote, any country",
                "Remote (no region)": "Remote, region not stated: check India is allowed"}[access])
    flexible = bool(re.search(FLEXIBLE, tl))
    if flexible:
        s += 10
        why.append("Part-time or flexible hours: fits around classes")
    if re.search(STUDENT_OK, tl):
        s += 5
        why.append("Open to current students")
    hits = [p for p in C.SKILLS if re.search(r"\b(" + p + r")\b", tl)]
    skill_pts = min(25, 2 * sum(C.SKILLS[p] for p in hits))  # your skills count double here
    s += skill_pts
    if hits:
        why.append("Skills: " + ", ".join(F.skill_label(p) for p in hits[:6]))
    stale = age is not None and age > C.STALE_DAYS
    if stale:
        s -= 10
        why.append(f"Posted {age} days ago: may be closed")

    group = "Pays ₹20k+" if pay_state == "stated" else "Stipend not stated"
    student = bool(re.search(STUDENT_OK, tl))
    fresher = E.fresher_evidence(title, text)
    fit = ("Open to students" if student else "Open to freshers: " + fresher[0] if fresher
           else "No experience asked")
    draft_track = "AI / ML Engineer"
    return dict(company=company, title=title, url=job.get("url", ""), location=job.get("location", ""),
                track=t, draft_track=draft_track, pay=pay_label, pay_state=pay_state, duration=dur, access=access,
                regions=["India" if access == "India" else "Worldwide"], flexible=flexible, fit=fit,
                score=max(0, min(100, s)), why=why, group=group, posted=(job.get("posted") or "")[:10],
                age=age, stale=stale, source=job.get("source", ""), skills=[F.skill_label(p) for p in hits],
                healthcare=F.is_healthcare(title, full_l), resume=C.PROFILE["resume_ai"])


# The shared drafts are written for full-time jobs; these lines make them about a semester internship.
INTERN_WORDING = [
    (drafts.FRESHER_LINE, "I'm looking for a remote internship I can do alongside my final-year classes, "
                          "and I have already completed one AI internship."),
    ("I'm looking for my first full-time role and would love it to be the",
     "I'm looking for a remote internship alongside my final year and would love it to be the"),
    ("applying as a fresher for a full-time role, with", "applying for a remote internship alongside my final-year classes, with"),
]


def intern_drafts(j):
    d = drafts.make({**j, "track": j["draft_track"]})
    for k, v in d.items():
        for a, b in INTERN_WORDING:
            v = v.replace(a, b)
        d[k] = v
    return d


def render(payload):
    """Write the HTML page. `python3 intern_finder.py --render` rebuilds it from the last run without fetching."""
    jobs = [j for j in payload.get("jobs", []) if title_ok(j["title"]) and not re.search(BULK_POSTERS, j["company"].lower())]
    payload = {**payload, "jobs": jobs, "trusted": load_trusted(), "manual": MANUAL}
    tpl = (F.ROOT / "internships_template.html").read_text().replace("/*__CSS__*/", (F.ROOT / "ui.css").read_text())
    data = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    (OUT / "internships.html").write_text(tpl.replace("/*__DATA__*/null", data))


def extra_boards():
    """Company job boards found by research (research/boards.json, research/global.json), added to this scan only."""
    added = 0
    for name in ("boards.json", "global.json"):
        f = RESEARCH / name
        if not f.exists():
            continue
        d = json.loads(f.read_text())
        for b in (d.get("boards", []) if isinstance(d, dict) else d):
            ats, slug = b.get("ats"), b.get("slug")
            if ats in ("greenhouse", "lever", "ashby", "smartrecruiters") and slug and slug not in C.BOARDS[ats]:
                C.BOARDS[ats] = list(C.BOARDS[ats]) + [slug]
                added += 1
    return added


def main():
    OUT.mkdir(exist_ok=True)
    print(f"  {extra_boards()} extra company boards from research")
    F.CACHE.mkdir(exist_ok=True)
    F.title_ok = title_ok  # the sources that pre-filter titles now keep internships
    t0 = time.time()
    print("Fetching postings...")
    raw = from_himalayas() + F.fetch_all()  # Himalayas first: dedup keeps its pay and remote fields
    print(f"  {len(raw)} postings fetched")
    seen, jobs = set(), []
    for job in raw:
        key = (F.norm(job.get("company", "")), F.norm(job.get("title", "")))
        if key in seen:
            continue
        r = screen(job)
        if r:
            seen.add(key)
            jobs.append(r)
    jobs.sort(key=lambda j: (j["group"] != "Pays ₹20k+", -j["score"]))
    seen_file = OUT / "internships_seen.json"
    old = set(json.loads(seen_file.read_text())) if seen_file.exists() else set()
    for j in jobs:
        j["new"] = bool(old) and j["url"] not in old
        if j["score"] >= 40:
            j["drafts"] = intern_drafts(j)
    seen_file.write_text(json.dumps(sorted(old | {j["url"] for j in jobs})))
    interns = sum(1 for j in raw if title_ok(j.get("title", "")))
    print(f"  {interns} relevant internship postings, {len(jobs)} pass the screen "
          f"({sum(j['group'] == 'Pays ₹20k+' for j in jobs)} pay ₹20k+)")
    print("  Dropped: " + ", ".join(f"{k} {v}" for k, v in DROPPED.most_common()))
    payload = {"updated": datetime.now().strftime("%Y-%m-%d %H:%M"), "jobs": jobs, "manual": MANUAL,
               "dropped": dict(DROPPED.most_common()), "scanned": len(raw), "interns": interns,
               "sources": {k: F.HEALTH[k] for k in sorted(F.HEALTH)}}
    (OUT / "internships.json").write_text(json.dumps(payload, indent=1, ensure_ascii=False))
    (OUT / "internships_dropped.json").write_text(json.dumps(DROP_LOG, indent=1, ensure_ascii=False))
    render(payload)
    print(f"Done in {time.time() - t0:.0f}s. Open output/internships.html")


if __name__ == "__main__":
    import sys
    if "--render" in sys.argv:
        render(json.loads((OUT / "internships.json").read_text()))
        print("Rebuilt output/internships.html")
    else:
        main()
