import json
from pathlib import Path
from eval import metrics as M
from eval.rules import judge, to_scale10
from eval.schema import empty_label, validate
from eval.baseline_regex import predict

PROFILE = json.loads((Path(__file__).parent.parent / "eval" / "reference_profile.json").read_text())


def lab(**fields):
    l = empty_label("x")
    for k, (v, s) in fields.items():
        l["fields"][k] = {"value": v, "strictness": s, "span": "span"}
    return l


def test_unstated_requirements_are_met():
    assert judge(empty_label("x"), PROFILE)["overall"] == "eligible"


def test_required_years_hide_preferred_years_do_not():
    assert judge(lab(years_experience=({"min": 3}, "required")), PROFILE)["overall"] == "ineligible"
    assert judge(lab(years_experience=({"min": 3}, "preferred")), PROFILE)["overall"] == "eligible"


def test_one_year_with_internships_counting_is_met():
    l = lab(years_experience=({"min": 1}, "required"), internships_count=(True, "required"))
    assert judge(l, PROFILE)["fields"]["years_experience"] == "met"


def test_cgpa_scales():
    assert abs(to_scale10({"value": 76, "scale": 100}) - 8.0) < 1e-9
    assert to_scale10({"value": 3.2, "scale": 4}) == 8.0
    assert judge(lab(cgpa_min=({"value": 7.42, "scale": 10}, "required")), PROFILE)["overall"] == "eligible"
    assert judge(lab(cgpa_min=({"value": 85, "scale": 100}, "required")), PROFILE)["overall"] == "ineligible"


def test_degree_alternatives_are_unknown_not_unmet():
    l = lab(degree_level=(["master"], "required"), equivalent_experience_ok=(True, "required"))
    assert judge(l, PROFILE)["overall"] == "unclear"
    assert judge(lab(degree_level=(["master"], "required")), PROFILE)["overall"] == "ineligible"


def test_validate_catches_missing_and_ungrounded_spans():
    l = lab(backlogs_allowed=(0, "required"))
    assert validate(l, "No active backlogs at the time of joining.") == ["backlogs_allowed: span not found in the posting"]
    l["fields"]["backlogs_allowed"]["span"] = "no active backlogs"
    assert validate(l, "No active  Backlogs at the time of joining.") == []


def test_false_drop_and_miss():
    gold = {"a": "eligible", "b": "unclear", "c": "ineligible", "d": "ineligible"}
    pred = {"a": "ineligible", "b": "eligible", "c": "ineligible", "d": "eligible"}
    fdr, miss, keep, bad = M.drop_rates(gold, pred)
    assert (fdr, miss, keep, bad) == (0.5, 0.5, 2, 2)


def test_field_f1_counts_wrong_values_as_both_errors():
    gold = {"a": lab(cgpa_min=({"value": 7, "scale": 10}, "required")), "b": empty_label("b")}
    pred = {"a": lab(cgpa_min=({"value": 6, "scale": 10}, "required")), "b": lab(cgpa_min=({"value": 6, "scale": 10}, "required"))}
    assert M.field_counts(gold, pred, "cgpa_min") == (0, 2, 1)


def test_calibration_perfect_and_wrong():
    ece, brier = M.calibration([1.0, 0.0], [1, 0])
    assert ece == 0 and brier == 0
    ece, brier = M.calibration([1.0, 1.0], [0, 0])
    assert ece == 1 and brier == 1


def test_regex_baseline_reads_india_rules():
    p = predict("Graduate Engineer Trainee", "B.Tech 2026 batch, minimum 7.5 CGPA, no active backlogs, 2 years service agreement.")
    f = p["fields"]
    assert f["cgpa_min"]["value"] == {"value": 7.5, "scale": 10}
    assert f["batch_years"]["value"] == [2026]
    assert f["backlogs_allowed"]["value"] == 0
    assert f["bond"]["value"] == {"months": 24}
    assert judge(p, PROFILE)["overall"] == "ineligible"  # 2026 batch only, profile graduates 2027


def test_language_either_or():
    lab = {"fields": {"language": {"value": ["czech", "slovak"], "strictness": "required",
                                    "span": "Fluent Czech or Slovak"}}}
    assert judge(lab, {"languages": ["slovak", "english"]})["fields"]["language"] == "met"
    lab["fields"]["language"]["span"] = "Fluent Czech and Slovak"
    assert judge(lab, {"languages": ["slovak", "english"]})["fields"]["language"] == "unmet"


def test_up_to_years_is_a_ceiling():
    import eligibility as E
    asks = E.experience_asks("Requirements: an internship, a thesis project or up to around 1 year of full-time work.")
    assert asks and asks[0][:2] == (0, 1)
    assert E.experience_asks("Requirements: at least 3 years of experience in Python.")[0][:2] == (3, None)


def test_rules_v2_reads_fields_v1_missed():
    from eval.baseline_rules_v2 import predict
    text = ("Requirements: Bachelor's degree in Computer Science, Statistics or a related field, or equivalent practical "
            "experience. Fluency in German is required. This role is based in Berlin. "
            "You must have the right to work in Germany; we are unable to provide visa sponsorship.")
    F = predict("Data Analyst", text)["fields"]
    assert F["degree_level"]["value"] == ["bachelor"]
    assert {"computer science", "statistics", "relevant"} <= set(F["degree_field"]["value"])
    assert F["equivalent_experience_ok"]["value"] is True
    assert F["language"]["value"] == ["german"]
    assert F["location"]["value"]["countries"] == ["DE"]
    assert F["work_authorization"]["value"] == {"country": "DE", "sponsorship": False}


def test_rules_v2_office_city_is_not_a_requirement():
    from eval.baseline_rules_v2 import predict
    F = predict("Engineer", "Our office is in San Francisco. You will build APIs.")["fields"]
    assert F["location"]["value"]["countries"] == ["US"] and F["location"]["strictness"] == "preferred"
    F = predict("Engineer", "Candidates must be based in San Francisco.")["fields"]
    assert F["location"]["strictness"] == "required"


def test_rules_v2_ignores_non_degree_master_and_promotion():
    from eval.baseline_rules_v2 import predict
    F = predict("PM", "You will master our tools and own Master Data. As part of the hiring and promotion process we "
                      "use tooling.")["fields"]
    assert not F.get("degree_level")


def test_blind_resume_drops_name_email_and_college():
    import rank
    text = "PRIYA SHARMA\nEmail: priya@example.com | Location: Pune\n\nEDUCATION\nB.Tech in Mechanical Engineering\nVellore Institute of Technology | Expected graduation: May 2026\nSKILLS\nSolidWorks, ANSYS"
    out = rank.blind(text)
    assert "PRIYA" not in out and "@" not in out and "Vellore" not in out
    assert "Mechanical Engineering" in out and "SolidWorks" in out and "May 2026" in out


def test_any_years_and_master_production_are_not_requirements():
    import eligibility as E
    t = "Applicant must have a bachelor's degree with any years of experience, or an associate's degree with 4 years of relevant experience, or a high school diploma and 6 years of relevant experience."
    assert E.assess("Associate", t)["req_min"] is None
    assert E.advanced_degree_required("You will own the Master Production Schedule. Bachelor's degree in Mechanical engineering.") is None


def test_two_or_three_years_is_stretch_not_dropped():
    import eligibility as E
    v = lambda t: E.verdict(E.assess("Data Analyst", t), "Data Analyst")
    assert v("We need 2+ years of Python experience.") == ("stretch", "Stretch: asks 2+ years")
    assert v("Requires 1-3 years of experience in data analysis.")[0] == "stretch"
    assert v("Minimum 5 years of experience.")[0] == "drop"


def test_resume_fit_percentiles_and_score_swap(monkeypatch):
    import resume_fit
    import rank
    assert resume_fit.percentiles([0.2, 0.9, 0.5]) == [0.0, 1.0, 0.5]
    jobs = [{"resume": "x.txt", "title": "A", "text": "", "score": 50, "skill_pts": 10, "why": ["t"]}]
    monkeypatch.setattr(resume_fit, "resume_text", lambda name: "NAME\nPython SQL")
    monkeypatch.setattr(rank, "hybrid_blind_scores", lambda q, d: [1.0])
    resume_fit.apply(jobs)
    assert jobs[0]["fit_pct"] == 0 and jobs[0]["score"] == 40 and jobs[0]["why"][1].startswith("Resume fit")


def test_title_core_drops_location_tails_only():
    import finder as F
    a = F.title_core("R&D Graduate programme – Data Sciences & AI – US - Cambridge, MA", "US - Cambridge Kendall SQ - MA")
    b = F.title_core("R&D Graduate programme – Data Sciences & AI – US - Gaithersburg, MD", "US - Gaithersburg - MD")
    assert a == b == "R&D Graduate programme - Data Sciences & AI"
    assert F.title_core("Associate - Data Science - AI", "Pune") == "Associate - Data Science - AI"
    assert F.REQ_ID.search("Data-Sciences---AI---US---Cambridge--MA_R-265958").group(1) == "R-265958"
