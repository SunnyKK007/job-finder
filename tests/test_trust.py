from trust import provenance, near_duplicate_groups, card_line
from pastecheck import check, verdict


def test_provenance():
    assert provenance("https://boards.greenhouse.io/acme/jobs/1", "Acme")[0] == "official_ats"
    assert provenance("https://remotive.com/remote-jobs/x", "Acme")[0] == "aggregator"
    assert provenance("https://careers.cognizant.com/india-en/jobs/1/x/", "Cognizant")[0] == "company_site"
    assert provenance("https://jobs-portal.xyz/1", "Acme")[0] == "unknown"


def test_near_duplicates_group_reworded_reposts():
    base = "We are hiring a data analyst to build dashboards in SQL and Python for our finance team in Bengaluru. " * 3
    g = near_duplicate_groups([("a", base), ("b", base + " Apply now."), ("c", "A completely different role about welding pipes in Pune." * 4)])
    assert g["a"] == g["b"] and g["c"] != g["a"]


def test_card_line():
    f = {"provenance": "official_ats", "days_open": 41, "reposts": 3, "duplicates_across_sources": 0}
    assert card_line(f) == "Official careers site · open 41 days · reposted 3 times"


def test_pastecheck_flags_fee_and_personal_mail():
    msg = ("Dear candidate, you are selected for Data Entry at TCS without interview. "
           "Pay a refundable registration fee of Rs 1500 to confirm. Contact hr.tcs.recruit@gmail.com on WhatsApp only.")
    fl = check(msg)
    names = {n for _, n, _ in fl}
    assert "Asks the candidate to pay a fee or deposit" in names
    assert "Uses a personal email address" in names
    assert "Promises a job without an interview" in names
    assert verdict(fl).startswith("Likely scam")


def test_pastecheck_official_link_is_clean():
    msg = "Infosys is hiring 2027 graduates. Apply at https://career.infosys.com/joblist before 30 Jan."
    assert check(msg, official_domains=["infosys.com"]) == []
    assert check(msg.replace("career.infosys.com", "infosys-careers.co.in"), official_domains=["infosys.com"])[0][0] == "high"
