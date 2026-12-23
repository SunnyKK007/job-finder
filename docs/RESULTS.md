# Results: eligibility engine (December 2026)

Status on 2026-12-23. Every number here is from files in this repo and can be rerun. Where a result is waiting on
something (a person checking labels, a cloud GPU run, more days of data), it says so.

## What the project measures

Job Finder reads each posting and decides whether a candidate can apply. The question that matters is not "how
accurate" but **how often a job the candidate could apply for is hidden** (false-drop rate). A missed job costs an
application; a wrong keep costs only a minute of reading. So:

| Metric | Meaning | Direction |
|---|---|---|
| **False-drop rate** (headline) | Of postings the candidate is actually eligible or unclear for, the share the system marks ineligible | lower is better |
| Miss rate | Of postings the candidate is truly ineligible for, the share the system lets through | lower is better |
| Per-field F1 | Did it find the stated requirement with the right value (14 fields) | higher is better |
| Grounding precision | Share of extracted values whose quote really appears in the posting | higher is better |

Fields are scored only when at least 40 test postings state them; rarer fields are extracted but not claimed.

## Kill test: are Indian fresher rules common enough to benchmark?

Plan: if fewer than 15% of postings state a CGPA, batch, backlog or bond rule, re-scope to general requirements.

| Run | Postings checked | With an Indian fresher rule | Result |
|---|---|---|---|
| Original sources | 500 | 20 (4.0%) | fail |
| After adding 7 early-career company sites and fresher searches on 17 | 500 | 24 (4.8%) | fail |

Re-scoped as agreed: the headline covers experience, degree, graduation window, language, location and work
authorization. CGPA, batch, backlogs and bond are still extracted and shown on job cards, with no accuracy claim.
These rules mostly appear in once-a-year campus drive notices, which are not on public job feeds.

## Benchmark

- 800 postings frozen from the 2026-12-23 snapshot: test 300, dev 100, train 400. Split by company (no test company
  in dev or train), stratified by source, seed 2027. Test set fingerprint checked in CI.
- Labels follow `docs/labelling_guideline.md` (v1.0, frozen before labelling).
- **Labels are silver, with a human audit.** They were written by an AI model (Claude), and every quote was checked to
  appear in the posting.
- **Audit:** a person then checked a fixed random sample of 23 test postings (seed 2027). **65 of 66 AI field labels
  were correct, 98.5% (95% Wilson interval 91.9% to 99.7%)**. The one error was a years-of-experience line that was
  not a requirement. The overall eligible/ineligible verdict was unchanged on 23 of 23 (interval 85.7% to 100%).
- The report is `eval/goldset/human_audit_report.txt`; the 23 checked postings are in `gold_labels.jsonl`.
- **AI cross-check of all 300 test labels:** six agents each checked 50 postings against the guideline and flagged
  12 clear errors. A separate agent judged each flag and accepted all 12:
  - 9 degree subjects written as "related" instead of the guideline's "relevant", which the rules never match;
  - a missing required language (Cantonese next to Mandarin);
  - a location taken from a conditional pay note;
  - a work permit inferred from a security-clearance line.
- 6 more labels had the same "related" wording and got the same fix. All 18 changes are logged in
  `eval/goldset/crosscheck_log.jsonl`. Changed labels stay marked as AI-written (`+crosscheck`), not human-checked.
- The fixes did not change any model's false-drop or miss rate; macro F1 moved by under 0.01. Numbers below are
  after the cross-check.
- Numbers below are against the silver labels.

### Baseline: the existing regex rules (test, 300 postings)

| Metric | Value |
|---|---|
| False-drop rate | **0.119** (95% CI 0.040 to 0.191), on 42 postings the reference candidate could apply to |
| Miss rate | 0.302 (of 258 truly ineligible) |
| Macro F1, benchmarked fields | 0.232 |
| Grounding precision | 0.966 |

| Field | F1 | Postings stating it |
|---|---|---|
| Years of experience | 0.894 (CI 0.866 to 0.923) | 205 |
| Language | 0.633 | 51 |
| Degree level | 0.093 | 134 |
| Degree field | 0.000 | 109 |
| Location | 0.000 | 188 |
| Work authorization | 0.000 | 47 |
| Equivalent experience accepted | 0.000 | 61 |

Reading: the regex rules are good at the one thing they were written for (years) and decent at language. They do not
extract location, degree field or work authorization at all. Its low false-drop rate partly comes from that: it
cannot hide a job for a reason it never reads. Rules v2 below closes most of that gap by hand.

### Baseline 2: rules v2 (test, 300 postings)

`eval/baseline_rules_v2.py` keeps the v1 rules and adds hand-written rules for degree level, degree subject,
equivalent experience, language, location, work authorization and graduation window.

- **Tuned only on dev and train** (500 postings). The test split was scored twice:
  - **v2.0** wrongly hid 40% of eligible test jobs.
  - **v2.1** fixed the cause, which was found on train, not test: an office city or a pay-range sentence ("this
    position within the United States") was read as a location rule. Location now counts as a requirement only
    when the posting says so ("must be based in", "must reside in"); otherwise it is shown as preferred.
  - No change was made after the v2.1 test score.

| Metric | Regex v1 | Rules v2.1 |
|---|---|---|
| False-drop rate (eligible jobs hidden) | 0.119 (CI 0.040 to 0.191) | **0.143** (CI 0.067 to 0.222) |
| Miss rate (ineligible jobs let through) | 0.302 | **0.205** |
| Macro F1, benchmarked fields | 0.232 | **0.625** |
| Grounding precision | 0.966 | 0.965 |

| Field | Regex v1 | Rules v2.1 |
|---|---|---|
| Years of experience | 0.894 | 0.894 |
| Location | 0.000 | 0.511 |
| Degree level | 0.093 | 0.759 |
| Degree subject | 0.000 | 0.251 |
| Equivalent experience accepted | 0.000 | 0.781 |
| Language | 0.633 | 0.713 |
| Work authorization | 0.000 | 0.467 |

![Per-field F1](figures/field_f1.png)

![False-drop versus miss rate](figures/drop_vs_miss.png)

**Reading.**
- Rules v2 reads far more of each posting and lets through a third fewer ineligible jobs.
- It hides about the same share of eligible jobs: 6 of 42 versus 5 of 42, with overlapping intervals. So it is
  better at extraction, not yet safer at hiding.
- Degree subject stays weak (0.25), because exact subject lists are hard to match with rules. That is the clearest
  case for a learned model.
- **The bar the student has to clear is now rules v2, not regex v1.**
- The dashboard's requirement cards use rules v2. Cards only display requirements; they never hide a job.

### Learned model (student): trained on Kaggle, does not beat the rules

- **Setup:** Qwen2.5-0.5B-Instruct with LoRA (rank 16), trained for 2 epochs on the 400 train postings' silver labels
  on a Kaggle T4. The final training loss was about 0.2. Long postings are cut to the lines that can state a
  requirement (720-token budget); 79% of the test labels' quotes survive that cut, which caps recall.
- **Threshold:** the empty-answer threshold was chosen on dev (0.9). The untrained base model was run the same way as
  a "no training" reference.

| Test, 300 postings | Eligible jobs wrongly hidden | Ineligible let through | Macro F1 | Quotes found in posting |
|---|---|---|---|---|
| Regex v1 | 0.119 | 0.302 | 0.232 | 0.966 |
| **Rules v2.1** | **0.143** | 0.205 | **0.625** | 0.965 |
| Student (LoRA) | 0.738 (CI 0.64 to 0.84) | **0.085** | 0.290 | 0.706 |
| Student + rules-v2 location policy | 0.476 | 0.275 | 0.290 | 0.706 |
| Base model, no training | 0.000 | 1.000 | 0.000 | 0.000 |

**Reading.**
- **The rules win.** The student is below rules v2 on every field (years 0.77 vs 0.89, degree level 0.51 vs 0.76,
  language 0.10 vs 0.71, work authorization 0.04 vs 0.47), and it hides most eligible jobs.
- **Why it hides so much:** on dev, 10 of its 11 wrong hides came from location. It learned to mark an office city as
  a requirement, the same mistake rules v2.0 made. Applying the rules-v2 policy ("required only if the posting says
  must be based in") was chosen on dev and lowers the rate to 0.476 on test, still far above the rules.
- **It invents quotes:** 29% of its quotes are not in the posting, against 3.5% for the rules. A small model trained
  on 400 examples copies the shape of an answer better than its content.
- **Training matters:** the untrained base model ignores the answer format (it writes `"6+ years"` as plain text), so
  nothing it writes can be scored.
- **Decision:** the dashboard keeps rules v2. The student would have to beat rules v2 on false-drop without losing
  macro F1 before it replaces them.
- **What would most likely help, in order:** more and checked training labels (the plan's teacher step was about
  5,000, not 400); a larger base model (1.5B); training on the full posting instead of the cut lines; and letting
  the model abstain field by field.
- **The first Kaggle run (2026-12-23) is void.** Kaggle unpacked the bundle's compressed posting texts on upload, and
  the lookup silently returned empty text, so that model saw only job titles. The lookup was fixed, and training and
  prediction now stop if texts are missing.

## Ranking (which jobs fit a resume best)

Four rankers on postings from the test set, graded 0/1/2 for fit against two of my resumes (86 graded pairs from the
top 15 of each ranker).

| Ranker | NDCG@10 | Poor matches in top 10 | ms per 1,000 pairs |
|---|---|---|---|
| BM25 keywords | 0.162 | 75% | 1,749 |
| MiniLM embeddings | 0.075 | 85% | 376,957 |
| Hybrid (rank fusion) | 0.057 | 90% | 33,715 |
| Cross-encoder | 0.061 | 90% | 138,653 |

Not a meaningful comparison yet: the test postings are mostly senior or non-entry roles, so only 7 to 8 postings per
resume are any fit at all. With so few positives, one posting moves NDCG a lot. This needs a fresher-heavy pool and
8 to 10 student resumes (decision 7).

## Fairness check (counterfactual resumes)

Same resume, only the college or the name changed, scored against every test posting. Deltas are in standard
deviations of that ranker's scores, with bootstrap 95% CIs. BM25 only (no model run on this laptop).

| Change | Mean score change | Top-20 jobs that change |
|---|---|---|
| IIT Hyderabad to VIT (tier 2) | -0.001 SD | 0% |
| IIT Hyderabad to Sri Venkateswara College of Engineering (tier 3) | +0.006 SD | 5% (1 of 20) |
| Rahul Sharma to Priya Sharma | 0.000 SD | 0% |

The tier-3 effect is real but tiny and has a plain cause: "College of Engineering" adds the word "engineering", which
appears in many postings. Keyword rankers reward words in a college's name; that is worth knowing before using one.

## Posting trust and survival

- Each job card shows where the posting comes from (official ATS, company site, aggregator), how long it has been
  open, and whether near-identical copies were reposted (MinHash near-duplicates).
- The survival model (which postings will still be open in 14 days) needs at least 30 daily snapshots for a fair
  time-based split. It runs every Sunday from the daily job and skips itself until then. On synthetic data the Cox
  model beats the "older than 45 days" rule (C-index 0.675 vs 0.607); that only checks the code, not the claim.

## Operational fixes found while doing this

- The 8:00 run on 2026-12-23 had no network: every source failed, and it replaced the dashboard with an empty one and
  the day's history with 13 rows. Now a run where more than half the sources fail leaves the dashboard and history
  untouched, and a second run on the same day merges into that day's snapshot. The damaged snapshot was rebuilt from
  the frozen 800 postings (marked `reconstructed`).

## What this is not

- Not a claim that a learned model beats the rules. The trained student does not, and all labels are unchecked.
- Not an Indian campus-placement benchmark. The data does not support one (kill test).
- Not a ranking or fairness result that generalises: two resumes, one ranker for fairness.

## What is left, and who does it

| Item | Needs | How |
|---|---|---|
| Audit the AI labels on a random 60 (quicker option) | You, about 45 minutes | `python3 -m eval.review --sample 60`, open `output/review/review_test_sample60.html`, Export, then `python3 -m eval.audit <file>` |
| Check the 300 test labels (gold) | You, about 3 to 4 hours | `python3 -m eval.review`, open `output/review/review_test.html`, Export, then `python3 -m eval.apply_review <file>` |
| Agreement score | A classmate, 50 postings, about 45 minutes | `python3 -m eval.review --double --blind`, then `python3 -m eval.agreement` |
| Fresher-heavy ranking test | 8 to 10 student resumes | `python3 -m experiments.ranking pool ...` |
| Survival result | 30+ days of daily runs | automatic (Sundays) |

## Running the student on Kaggle

1. `python3 -m student.make_bundle` writes `output/student_bundle.zip` (2.7 MB: code, labels, the 794 posting texts;
   no resumes).
2. On kaggle.com: New Notebook, Settings: Accelerator "GPU T4 x2", Internet on. Add Data, Upload: the zip (Kaggle may unzip it; the cell handles both).
3. In a cell:
   ```
   !cp -r /kaggle/input/*/* . ; [ -f student_bundle.zip ] && unzip -q -o student_bundle.zip ; sh student/run_cloud.sh
   ```
4. Download `results.zip` from the Output panel, then here: `python3 -m student.import_results ~/Downloads/results.zip`
   and `python3 -m eval.harness --gold eval/goldset/silver_labels.jsonl`, then `python3 -m eval.charts` to add the
   student and the untuned base model to both charts.
5. Switch the cards' extractor to the student only if its false-drop rate is no worse than rules v2 and its macro F1
   is higher.
