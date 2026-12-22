# Labelling guideline: entry-level eligibility requirements

Version 1.0, frozen 2026-12-23. Change it only with a new version number, and re-label anything labelled under the old one.

## What you label

For each posting you record **what it asks for**, not whether a particular person qualifies. Eligibility for any candidate is
then computed by `eval/rules.py` from your labels and a profile. This keeps the benchmark reusable for every profile and for
the fairness audit.

Every field has three parts:

| Part | Meaning |
|---|---|
| `value` | The requirement in normalised form (see the field table). `null` if the posting does not state it. |
| `strictness` | `required` or `preferred`. Use `preferred` only when the text softens it ("preferred", "a plus", "ideally", "nice to have", or it sits under a preferred/bonus heading). |
| `span` | The shortest verbatim quote that proves the value, copied exactly from the posting text. Required whenever `value` is not null. |

## Fields

| Field | `value` format | Notes |
|---|---|---|
| `years_experience` | `{"min": 2, "max": 4}` (`max` may be null) | Full-time professional experience only. Ignore "2 years of coursework", company age, warranty terms. |
| `internships_count` | `true` / `false` / null | `true` only if the posting says internships or academic projects count toward the experience asked. |
| `degree_level` | list from `diploma, bachelor, master, phd, mba, any` | The lowest accepted level comes first. "Bachelor's or Master's" is `["bachelor", "master"]`. |
| `degree_field` | list of short field names, or `["any"]` | Use the posting's words, lower case ("computer science", "engineering", "stem"). "Relevant field" is `["relevant"]`. |
| `equivalent_experience_ok` | `true` / null | "Or equivalent practical experience" anywhere near the degree line. |
| `graduation_window` | `{"from": 2025, "to": 2027}` | Years of graduation accepted. "Class of 2027" is from 2027 to 2027. "Graduated in the last 12 months" is null, with the span recorded in notes. |
| `language` | list of languages other than English | Only if the candidate must speak or write it. A posting written in another language does not count by itself. If any one of several languages is enough ("Czech or Slovak"), keep the word "or" in the span; the rules then treat the list as one-of. |
| `location` | `{"countries": ["IN"], "remote": false}` | Where the job is done. Use ISO country codes. `remote: true` only if fully remote is allowed. |
| `work_authorization` | `{"country": "US", "sponsorship": false}` | Only if the posting states a right-to-work rule. `sponsorship: false` means "no visa sponsorship". |
| `cgpa_min` | `{"value": 7.0, "scale": 10}` | Scale is 10, 4 or 100 (percentage). Convert nothing; record it as written. |
| `batch_years` | list of years, e.g. `[2026, 2027]` | Indian "batch" or "year of passing". Different from `graduation_window` only in wording; record whichever the text uses. |
| `backlogs_allowed` | integer (0 for "no active backlogs") | "No active backlogs" is 0. "Max 1 backlog" is 1. |
| `bond` | `{"months": 24}` | Service agreement or bond length. Record amount in notes if given. |
| `fresher_signal` | `true` / null | The posting explicitly invites freshers, new grads, campus hires or early-career candidates. |

## Edge cases

1. **"2+ years preferred"**: `years_experience` = `{"min": 2}` with `strictness: preferred`. It does not hide the job.
2. **"2+ years of experience or a Master's degree"**: record `years_experience` min 2 as `required` and add `"alternative": "master"` in notes. The rules treat a stated alternative as `unknown`, never as `unmet`.
3. **"Or equivalent experience"** next to a degree: set `equivalent_experience_ok: true`. The degree stays `required`.
4. **"7.42 vs 74.2"**: record the number as written. "7.42 CGPA" is `{"value": 7.42, "scale": 10}`. "74.2%" is `{"value": 74.2, "scale": 100}`. Do not convert between scales; `eval/rules.py` does that with a documented formula.
5. **"60% throughout"** or "60% in 10th, 12th and graduation": record `{"value": 60, "scale": 100}` and note "throughout".
6. **Multiple roles in one posting** (levels I, II, III): label the lowest level the posting lets you apply for, and note it.
7. **Requirements in a different section** (benefits, about us, equal-opportunity text): ignore numbers there.
8. **Contradictions** ("entry level" in the title, "5+ years required" in the body): label what the body requires, set `fresher_signal: true`, and add the note "contradiction".
9. **Range of years for seniority bands** ("0-2 years"): `{"min": 0, "max": 2}`. A minimum of 0 means no experience needed.
10. **Unclear text**: leave the value null and write the reason in `notes`. Never guess. A null with a note is a valid label.

## Process

- Label in the order of `eval/goldset/test_ids.json`. Do not open the regex or model predictions while labelling.
- Spend at most 2 minutes per posting. If it takes longer, record what is clear and add a note.
- 50 postings (`double_ids` in the manifest) are labelled by a second person, independently, for Cohen's kappa.
- After two weeks, re-label 20% of your own postings without looking, for self-agreement.
- Labels written by an AI are stored with `"annotator": "llm:<model>"` and are **pre-labels**: they count as gold only after a human
  checks every field and sets `"verified": true`.
