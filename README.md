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
