# Job Finder

Finds PM / APM, Founder's Office / Chief of Staff, AI/ML and analyst jobs in India, Japan, Europe and the US, scores them against your resume, and writes outreach drafts. It never applies or sends anything; you review and click Apply.

## Run

```
cd job-finder
pip install requests reportlab
cp profile.example.json profile.json   # then fill in your name, contact and resume files
python3 finder.py
open output/dashboard.html
```

`profile.json` and `output/` are git-ignored, so personal details and scraped postings stay local.
`run_daily.sh` runs it every morning from launchd and posts a macOS notification.

A run takes about 90 seconds.

## Sources (213 across 12 connectors)

- Company boards: Greenhouse, Lever, Ashby, SmartRecruiters (Swiggy, Freshworks, ixigo, MindTickle), Workable (Mercari, Sakana AI, SmartNews), Gem, and Workday (Adobe, NVIDIA, Intel, Salesforce, Mastercard, Visa, BrowserStack, Sprinklr, Uniphore).
- Aggregators: Japan Dev (Japan, English-friendly), Arbeitnow (Germany and EU), Remotive (remote, fetched at most every 6 hours).
- The bottom of the dashboard shows which sources failed in the last run.

## How jobs are scored

- Early-career title (APM, Chief of Staff, University Graduate) scores higher than a general title.
- New-grad wording counts only when it is not negated ("not intended for new graduates" removes the job).
- Years of experience are read from the requirements, not from "preferred" lines. Jobs asking for more than 2 years are dropped.
- Skills match whole words only.
- Visa: jobs abroad that refuse sponsorship are dropped. "Offered" scores up; "not mentioned" scores down, more for US roles because of the H-1B lottery rules.
- Japan roles that require business-level Japanese are marked and score down.
- Postings older than 45 days are flagged.

## Drafts (for the best 2 roles per company)

1. Referral request (under 150 words) - use this first; referrals get far more interviews.
2. LinkedIn connect note (300 characters max).
3. Follow-up after 5 to 7 days.
4. Cold email (one question).
5. Cover note with fit bullets from your real projects.

The biotech degree is mentioned only for healthcare roles. Lines starting with VERIFY need your own words before you send.

## Cover letter PDFs

Every job with drafts also gets a one-page PDF cover letter in `output/cover_letters/`, linked from its card ("Cover letter PDF"). Next to each PDF is an editable `.txt`.

To personalise one: edit the `.txt`, then run
```
python3 pdfs.py "output/cover_letters/<file>.txt"
```
Your edited letters are never overwritten by the daily run; their PDF is rebuilt from your text.

## Tracker

Set a status on each job (Saved, Referral asked, Applied, Interview, ...). The dashboard reminds you to follow up 6 days after a referral ask and 14 days after applying. Status is saved in your browser; use Export to back it up.

## Files

- `config.py`: companies, tracks, regions, skills, visa and language rules.
- `finder.py`: fetching, filtering and scoring.
- `drafts.py`: draft templates and proof points.
- `dashboard_template.html`: the dashboard.

## Not covered

LinkedIn, Naukri, Wellfound and YC Work at a Startup block automated access; check them by hand. Flipkart's APM page and Google's APM posting have no feed.

## Eligibility engine: measured (December 2026)

Each job card now lists the requirements the posting states (experience, degree, graduation window, language,
location, work authorization, and CGPA / batch / backlogs / bond when present), each with the quote it came from and
whether it fits your profile, plus where the posting comes from and how long it has been open.

The extraction is measured on a frozen benchmark of 800 postings (300 test, split by company). The headline is the
**false-drop rate**: how often a job you could apply for gets hidden. Current numbers, method, the Kaggle steps for the
learned model, and what is still open: **[docs/RESULTS.md](docs/RESULTS.md)**.

| | |
|---|---|
| Check AI labels (they count only after a person checks them) | `python3 -m eval.review`, open `output/review/review_test.html` |
| Score every model | `python3 -m eval.harness --gold eval/goldset/silver_labels.jsonl` |
| Re-run a rules baseline on a split | `python3 -m eval.run_baseline test rules_v2` |
| Redraw the results charts | `python3 -m eval.charts` |
| Check a WhatsApp / Telegram job message for scam signs | `python3 pastecheck.py "<message>"` |
| Health of sources and data | `python3 monitor.py`, open `output/monitor.html` |
| Dataset release (links and labels, no posting text) | `python3 -m eval.release` |

## Fresher filter (December 2026)

Every posting is read in full and checked by `eligibility.py`. A job is **dropped** if it:
- asks 2+ years, or a 1-N year range that tops out at 3+, or prefers 3+ years
- requires a Master's, PhD, MBA, M.Tech or MS (Bachelor's / B.Tech must be enough), or has one in the title
- needs a non-English language (French, German, Dutch, ...) or is written in one
- has a graduation window that excludes 2027
- uses senior wording ("proven track record", "senior profile", ...) with no sign it is open to new grads
- states pay below `MIN_CTC_LPA` (18 LPA, other currencies converted). Postings with no pay stated are kept.

Kept jobs are grouped: **Confirmed** (the posting says new grads / freshers are welcome),
**Likely** (entry-level title, no experience asked), **Stretch** (asks about 1 year).
Every dropped job and its reason is listed in `output/dropped.json`.

New sources: the SimplifyJobs New-Grad list (live postings are read for each role) and about 50
company boards that run graduate programmes (see `config.py`).

## Internship screener (semester internships)

`intern_finder.py` looks for **paid, remote internships of about 6 months that someone in India can take alongside classes**. It reuses every source above and adds Himalayas' public remote-jobs API (internships open to India).

```
python3 intern_finder.py
open output/internships.html
```

A run takes about 3 to 4 minutes. `run_daily.sh` runs it after `finder.py`.

**Dropped** (reasons are counted on the page; the full list is in `output/internships_dropped.json`):
- the job is not an internship, or is outside data / AI / software / product / research (marketing, sales, HR, content and data entry are dropped)
- it is on-site or hybrid, or remote only inside another country (US work authorisation, "must be based in the UK", and so on)
- it is unpaid
- it is shorter than 3 months, or a summer-only internship
- it is for Master's or PhD students, for graduates only, or its graduation window excludes 2027
- it needs a language other than English

**Scored** (0 to 100):
- field fit
- pay: an amount stated scores highest, and a stipend of ₹8k a month or less is flagged
- length: about 6 months scores highest
- remote in India, then remote anywhere
- part-time or flexible hours that fit around classes
- open to current students
- skills match
- older postings lose points

"Paid, amount not stated" counts as paid. "Potential stipend based on performance" is marked *not guaranteed* and never counts as a best fit.

**Groups:**
- **Best fit:** pay is stated or the posting says it is paid, and the length is 4 to 12 months.
- **Check details:** everything else that passed.

Only AI/ML, data science and software engineering internships are kept. Stated stipends under ₹18k a month (`MIN_STIPEND`) are dropped, and the rest are grouped as **Pays ₹20k+** or **Stipend not stated**.

Both pages share one design (`ui.css`, inlined at build time): Jobs and Internships tabs, light and dark theme, a sticky filter bar with result counts and sorting, and `/` to search.

The top of the Internships page lists **trusted companies and programs**, each checked by hand on its own page. They come from `research/startups.json`, `research/global.json` and `research/programs.json`; past deadlines are hidden automatically. `research/boards.json` adds about 120 more company job boards (ClickHouse, Mozilla, Grafana, Supabase, Cerebras, SambaNova and others) to the daily internship scan. After editing a research file, run `python3 intern_finder.py --render` to rebuild the page in seconds.

Internshala, LinkedIn, Wellfound and Unstop carry most Indian work-from-home internships but block automated access, so the page links to filtered searches you can check by hand.
