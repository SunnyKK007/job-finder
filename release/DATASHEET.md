# Entry-level eligibility requirements: datasheet

## What it is
800 job postings collected on 2026-12-23 from public company
career pages and job boards, each labelled with the eligibility requirements it states (14 fields: years of
experience, internships, degree level and field, equivalent experience, graduation window, language, location, work
authorization, CGPA, batch years, backlogs, service bond, fresher signal). Every label value carries a verbatim quote
(`span`) from the posting.

## Splits
- test: 300 postings (frozen, sha256 6858c48bbe41116b...)
- dev: 100 postings, train: 400 postings
- Split by company: no company in dev or train appears in test. Stratified by source. Seed 2027.

## Labels
- Gold (checked by a person): 23. Silver (written by an AI model, not yet checked): 777.
- Use `"verified": true` rows for evaluation claims. Silver rows are for training or for a first look only.
- Guideline: docs/labelling_guideline.md (v1.0, frozen before labelling).

## What is not included
- No posting text. Download it from the URL; `text_sha256` lets you check you have the same version. Postings close and
  change, so some links will stop working.
- No resumes or personal data.

## Known limits
- Mostly global tech and product roles; Indian fresher rules (CGPA, batch, backlogs, bond) are rare in this sample
  (4.8% of 500 postings in the kill test), so those fields are extracted but not benchmarked.
- Silver labels disagree among themselves in places (location inferred from salary currency by some labellers, not
  others; "desirable" years marked required by one, preferred by another).

## Licence
Labels: CC BY 4.0. Postings remain the property of the employers; only links are shared.
