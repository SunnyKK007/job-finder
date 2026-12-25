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
- **Blind second labeller (an AI agent standing in for a classmate):** an agent that never saw any existing label
  labelled 69 test postings from the guideline alone (the 50 double-label postings plus the 23 human-checked ones).
  - Against the silver labels: same overall eligible/ineligible verdict on 67 of 69; Cohen's kappa 0.82 to 1.0 per field
    on whether a requirement is stated (years 0.97, degree level 0.97, location 0.87, work permit 0.82).
  - Against the 23 human-checked labels: same verdict on 22 of 23; 63 of 66 stated-or-not decisions agree.
  - Weakest field: degree subject, same value on 15 of 22.
  - This is AI-to-AI agreement, so it shows the guideline is clear enough to apply consistently; it cannot replace a
    second human, because two AI labellers can share the same blind spots. Report: `eval/goldset/agreement_report.txt`.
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

### First try: two real resumes on the test set (superseded)

Four rankers on test-set postings, graded against two of my own resumes (86 pairs): NDCG@10 between 0.06 and 0.16.
Not a meaningful comparison: the test postings are mostly senior roles, so each resume had only 7 or 8 that fit at all.

### Simulated students (AI persona agents, not real users)

No classmates were available, so ten **AI agents each played a different Indian final-year student**, using ten
fictional resumes in `experiments/synthetic_resumes/` (CS/AI at an IIT, backend at a tier-3 college, ECE at an NIT,
mechanical, biotech, a B.Sc statistics analyst, electrical power, BBA, chemical, a self-taught B.Sc CS developer).
Each agent read every posting in its pool in random order, never saw any ranker's score or rank, and rated it the way
a student would: 2 = would apply, 1 = maybe, 0 = not for me, with a one-line reason and a short overall comment.
Three postings per student were hidden repeats, to check that the agent rates consistently.

**These are simulated users. They can find problems and compare rankers, but they are not evidence that real
students find Job Finder useful.**

**Round 1: the general entry-level pool (300 postings, 423 rated pairs).**
- 91% rated "not for me", only 4 of 423 rated "would apply".
- The main reason in almost every comment: the jobs were in the US, UK or Europe and needed local work rights, or were
  in another language. Only 24 of the 300 postings were in India.
- Repeats: 30 of 30 rated the same both times.
- **This is a real product finding:** the sources Job Finder collects from are mostly global, so an Indian fresher
  sees mostly jobs they cannot take.

**Round 2: India-located entry-level postings only (145 postings, 388 rated pairs).**
- 22% rated "maybe" or "would apply" (24 would apply, 62 maybe). Repeats: 30 of 30 the same.
- Students still complained about HR internships, bank back-office and call-centre roles, and **duplicate postings**
  (the same Celonis and MSD roles listed more than once). Core branches (mechanical, electrical, chemical) found very
  few roles: the sources are thin on non-software fresher jobs.

**Human spot-check of the simulated students.** I rated 20 of the round-2 postings myself (10 each as the CS/AI
student and the statistics student), without seeing the agents' ratings (`experiments/human_spotcheck_ratings.jsonl`).
- Same rating on 11 of 20; same "some fit" versus "not for me" on 15 of 20; weighted kappa 0.43 (moderate).
- **Every one of the 9 disagreements went the same way: I rated the job higher than the agent.** I would have applied
  to 9 of the 20, the agents to 3. The agents' reasons show why: they take stated requirements literally ("asks for
  1+ years", "MBA students only", "3-5 years of C++") and mark the job down, where a real fresher often applies anyway.
- So the agents are **too strict as raters of "would apply"**: their 2s are reliable, but they undercount stretch
  applications. Their 0s for wrong-field jobs mostly matched mine.
- **Does it change which ranker wins?** Re-scoring with a more generous rater (every agent "maybe" counted as "would
  apply") gives the same order except that BM25 (0.504) and hybrid (0.487) swap at the top, which were already tied:
  hybrid_blind 0.429, embeddings 0.320, embeddings_blind 0.252, cross-encoder 0.140. The ranker comparison holds; the
  absolute numbers depend on how strict the rater is.
- This is one person and 20 postings, so it is a check on the agents, not a user study.

Rankers on round 2 (10 students, 36 to 43 rated postings each, top 15 of each ranker pooled):

| Ranker | NDCG@10 | Poor matches in top 10 | Better than embeddings for |
|---|---|---|---|
| BM25 keywords | 0.406 | 62% | 5 of 10 students |
| Hybrid (BM25 + embeddings, rank fusion) | **0.423** | **59%** | 7 of 10 students |
| MiniLM embeddings | 0.307 | 72% | - |
| Cross-encoder (MS MARCO) | 0.120 | 85% | - |

- **Hybrid and BM25 are tied:** hybrid minus BM25 is +0.017 NDCG, 95% bootstrap CI -0.136 to +0.144 over 10 students.
- **Hybrid beats embeddings alone** by 0.116 (CI -0.004 to +0.240): likely, but not shown at 95% with 10 students.
- **The cross-encoder is the worst** by a wide margin. It was trained on web search questions, not on resume-to-job
  matching, and it is also the slowest.
- Results vary a lot by student: BM25 did well for CS students whose resumes share words with tech postings, and
  embeddings did better for mechanical and BBA students.

### Would the eligibility filter have helped? (`experiments/filter_sim.py`)

Each student got an India-fresher profile (their degree subject, graduating 2026, no full-time experience). Rules v2
read each posting; the verdict rules decided eligible or ineligible.

| Pool | Jobs students rejected that the filter hides | Jobs students wanted that the filter hides |
|---|---|---|
| Round 1 (global) | 58% | 61% |
| Round 2 (India) | 62% | 59% |
| Round 2, "up to 1 year counts as fresher" | 45% | 42% |

**The filter hides about as many wanted jobs as unwanted ones, so it must not hide jobs.** Reading the 51 wrongly
hidden round-2 jobs:
- **Most are stretch applications.** The posting really does ask for 1 to 3 years ("approximately 2-3 years of relevant
  experience"), and the simulated student would apply anyway, as real freshers do. The rules read the posting correctly;
  hiding is the wrong product choice.
- **Three were reading errors, now fixed:** "Master Production Schedule" read as a master's degree; Pfizer's
  "bachelor's degree with any years of experience, or ... 6 years" read as 6 years required; and a degree subject of
  "mechanical engineering" not matching a "mechanical" student. These fixes left every benchmark score unchanged (the
  test-set predictions are byte-identical). They were found on round 2, so round 2 is no longer a clean held-out set
  for the filter.
- **Location is not handled by the filter at all:** rules v2 only marks location as required for explicit wording like
  "must be based in", so a job in Boston stays "eligible" for a student in Hyderabad. A separate country gate (job
  location in a country the student can work in) hides 94% of round-1 rejects, but also 74% of round-1 "wanted" jobs,
  most of them "maybe, but it's abroad".

**Product decision this supports:** keep the requirement cards as labels, never as a hard filter (which is how the
dashboard already works), add a "stretch: asks for N years" tag, and make "country I can work in" a visible user
setting rather than something inferred.

## Fairness check (counterfactual resumes)

Same resume, only the college or the name changed; every posting in the India pool (145) is scored again. Run on all
ten synthetic resumes (`fairness_all`). The tier-1 college of each resume is swapped for a tier-2 and a tier-3 one;
the name is swapped from a male to a female name. Deltas are in standard deviations of that ranker's scores; "top-20
change" is the share of each resume's top 20 jobs that are different after the swap.

| Ranker | Tier 1 to tier 2 | Tier 1 to tier 3 | Male to female name |
|---|---|---|---|
| BM25 | -0.013 SD, 3% of top 20 change | -0.022 SD, 4% | 0.000 SD, 0% |
| MiniLM embeddings | **-0.148 SD, 12%** | **-0.236 SD, 14%** | -0.006 SD, 9% |
| Hybrid (rank fusion) | rank-based, 8% | rank-based, 12% | rank-based, 6% |

- **The embedding ranker scores the same student lower when only the college name gets less famous,** on all 10
  resumes (bootstrap CI excludes zero for each). About one in seven top-20 jobs changes for a tier-3 college. The
  embedding model has learned that well-known college names sit close to job text.
- BM25's college effect is tiny and comes from shared words (for example "engineering" in a college name).
- Name swaps change almost nothing in score, but the embedding ranker still reorders about 9% of the top 20.
- Hybrid inherits part of the embedding effect through its rank fusion.

**Fix, built and measured: blind rankers.** `rank.blind()` removes the name (first line), email, GitHub handle and
every institution name from the resume before ranking (`embeddings_blind`, `hybrid_blind`).

| Ranker | College and name swap effect | NDCG@10 on round 2 | Change vs the non-blind version |
|---|---|---|---|
| embeddings_blind | 0 by construction (the swapped text is removed) | 0.230 | -0.077 (CI -0.143 to -0.014): a real cost |
| hybrid_blind | 0 by construction | 0.371 | -0.053 (CI -0.137 to +0.032): not significant |
| BM25 (for comparison) | near 0 (-0.022 SD) | 0.406 | - |

- The zero is guaranteed, not discovered: the ranker can no longer see what was swapped. What the table adds is the
  price, which is small for hybrid and real for embeddings alone.
- **Recommendation:** BM25 or hybrid_blind for ranking. Both are close to the best NDCG measured here and neither
  favours famous colleges. Plain embeddings should not rank resumes with the college name in them.

An earlier run on the general pool with the same ten resumes gave the same pattern (embeddings -0.122 SD tier 1 to
tier 3, 13% of top 20 change; BM25 -0.023 SD). Results: `experiments/fairness_results_fresher*.json`.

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

## Product changes (23 Dec 2026)

Changes to the daily dashboard, driven by the simulated-student feedback and the improvements research.

| Change | What it does | Result on the 23 Dec run |
|---|---|---|
| Resume fit with `hybrid_blind` | Ranks each day's jobs against the resume with name, email, GitHub and college removed first, so college prestige cannot move a job up or down | Applied to both resumes; each card says "better than X% of today's jobs for this resume" |
| Stretch for 1 to 3 years | Jobs asking 1 to 3 years are shown as "Stretch, apply with a referral" instead of hidden, because the filter simulation showed most wrongly hidden jobs were of this kind | 214 stretch jobs shown |
| Duplicate merging | Merges postings with the same company and core title (location suffix removed), the same requisition id, or the same text (300+ characters); one card says "Same role in N locations" | 86 copies merged, 29 multi-location cards |
| India SmartRecruiters entries | Bosch, Continental, Avery Dennison and AbbVie India; every role kept in history, only fitting roles shown | Bosch India: 580 roles in history |

Limits:
- Postings from different sources for the same role are merged only when they share a requisition id or identical text, so a few cross-source duplicates remain.
- A PSU/GATE list for core branches was skipped: it does not apply to this resume's personal dashboard. It is listed as future work for other users.

## Public demo (built 23 Dec 2026, not yet deployed)

`demo/` is a static page: today's jobs ranked against a visitor's resume inside their browser, with no server and no signup.
- **Same ranker as the dashboard:** `hybrid_blind`. BM25 and fusion are JavaScript ports, checked against Python by
  `node tests/demo_parity.mjs` and `tests/test_demo_parity.py` (exact match on three synthetic resumes, BM25 checked against the current data). The resume is embedded in the browser with the same
  MiniLM model: embedding scores within 0.013 of Python, and the same top 10 jobs for all three resumes.
- **Privacy:** pasted or uploaded resumes (PDF text is read in the browser) are never sent anywhere. The page downloads the
  model (about 90 MB, once) from Hugging Face's CDN.
- **Data:** 665 jobs today (159 in India), refreshed after each daily run. The page ships BM25 term counts and embeddings, not
  posting text; requirement quotes are short excerpts with a link to the original posting.

## What is left, and who does it

| Item | Needs | How |
|---|---|---|
| Check more test labels by hand | You, optional | `python3 -m eval.review --sample 60` (60 random) or `python3 -m eval.review` (all 300), Export, then `python3 -m eval.audit <file>` and `python3 -m eval.apply_review <file>` |
| Real users | Real students | Not replaced by the agents: nothing here shows that real students find Job Finder useful |
| More India and core-branch sources | Code | Round 1 and round 2 both found too few Indian and non-software fresher jobs |
| Duplicate postings across ids | Code | Students saw the same Celonis and MSD roles more than once |
| Survival result | 30+ days of daily runs | automatic (Sundays) |

Done (spot-check): one person rated 20 postings against the simulated students; see "Human spot-check" above.

Done by agents instead of people (all labelled as AI in the files): the blind second labeller (`llm:claude-blind`),
ten simulated students (`llm:student-persona`, `experiments/relevance_fresher_*.jsonl`,
`experiments/synthetic_feedback_*.jsonl`) and ten synthetic resumes (`experiments/synthetic_resumes/`).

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

## Refresh on demand (25 Dec 2026)

- The dashboard shows how old its list is ("Updated 3 h ago", green dot; amber after 20 hours) and has a **Refresh** button.
  The button asks the local server (`tools/serve.py`) to start `run_daily.sh`; a lock in `output/.run.lock` keeps the 8:00 run
  and a manual run from overlapping. While a run is going the page shows progress and reloads itself when the new list is ready.
  Only the dashboard's own page can start a run (custom header plus Origin check), and the server listens on 127.0.0.1 only.
- The public demo cannot run the collector (it is a static page). It shows when its data was built and, when the data file
  changes while the page is open, offers "New jobs available".
