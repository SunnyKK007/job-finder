"""Settings for the job finder. Edit this file to change targets.

All patterns are regular expressions matched against lowercase text.
"""
import json
from pathlib import Path

# Personal details (name, contact, resume file names) live in profile.json, which is
# git-ignored. Copy profile.example.json to profile.json and fill it in.
_PROFILE_FILE = Path(__file__).with_name("profile.json")
PROFILE = json.loads(
    (_PROFILE_FILE if _PROFILE_FILE.exists() else _PROFILE_FILE.with_name("profile.example.json"))
    .read_text(encoding="utf-8")
)

# ---------------------------------------------------------------- sources
# Company job boards with public APIs (checked 2026-12-06).
# Removed because the slug belonged to a different company: navi, leap, slice, porter, Lever "fi".
BOARDS = {
    "greenhouse": [
        "adyen", "agoda", "airbnb", "airtable", "anthropic", "cabify", "celonis", "coinbase",
        "contentful", "databricks", "figma", "groww", "hellofresh", "helsing", "monzo", "n26",
        "paypay", "razorpaysoftwareprivatelimited", "scaleai", "stripe", "sumup", "vercel", "wise",
        "wolt", "glance", "inmobi", "observeai", "turing", "highradius", "druva",
        # big companies
        "affirm", "asana", "brex", "chime", "cloudflare", "coupang", "datadog", "discord", "doordashusa",
        "dropbox", "duolingo", "elastic", "gitlab", "gusto", "instacart", "intercom", "lyft", "mongodb",
        "okta", "pinterest", "reddit", "robinhood", "roblox", "samsara", "sofi", "toast", "twilio",
        "verkada", "waymo", "zscaler",
        # graduate hirers (verified Dec 2026)
        "imc", "deliveroo", "traderepublicbank", "raisin", "rubrik", "gleanwork", "sigmoid", "gravitonresearchcapital",
        # pharma / bio-AI abroad (verified Dec 2026, see scratchpad abroad/employers.md)
        "isomorphiclabs", "recursionpharmaceuticals", "altoslabs", "flohealth",
    ],
    "lever": ["cred", "meesho", "spotify", "woven-by-toyota", "zeta", "paytm", "mindtickle",
              "fampay", "pocketfm", "linkedin", "palantir", "finn", "healx"],
    "ashby": [
        "atlan", "cohere", "deepl", "elevenlabs", "getyourguide", "gorgias", "harvey", "linear",
        "miro", "mollie", "n8n", "notion", "nubank", "openai", "perplexity", "plaid", "ramp",
        "replit", "sarvam", "synthesia", "writer", "composio", "tekion", "bureau", "spotdraft",
        "smallest", "snowflake",
        "alan", "doctolib", "sierra", "pennylane", "marshmallow", "qonto", "wayve", "parloa", "enpal", "faculty",
        "owkin", "iambic-therapeutics", "cradlebio", "latentlabs", "basecamp-research", "relationrx", "lindus",
    ],
    # "id@in" reads only India postings: Bosch alone has about 600 there, mostly engineering roles.
    "smartrecruiters": ["swiggy", "freshworks", "ixigo", "mindtickle", "BoschGroup@in", "NielsenIQ", "deliveryhero",
                        "Experian", "grab", "genomicsengland", "Continental@in", "AveryDennison@in", "AbbVie@in"],
    "workable": ["mercari", "sakana-ai", "smartnews", "paidy", "lunit"],
    "gem": ["promptql"],
    # Workday: (tenant, wd number, site, display name). Searched by keyword, see WORKDAY_SEARCHES.
    "workday": [
        ("browserstack", 3, "External", "BrowserStack"),
        ("sprinklr", 1, "careers", "Sprinklr"),
        ("uniphore", 503, "uniphore", "Uniphore"),
        ("visa", 5, "Visa_Early_Careers", "Visa (Early Careers)"),
        ("adobe", 5, "external_experienced", "Adobe"),
        ("intel", 1, "External", "Intel"),
        ("nvidia", 5, "NVIDIAExternalCareerSite", "NVIDIA"),
        ("salesforce", 12, "External_Career_Site", "Salesforce"),
        ("mastercard", 1, "CorporateCareers", "Mastercard"),
        # big companies
        ("paypal", 1, "jobs", "PayPal"), ("target", 5, "targetcareers", "Target"),
        ("ms", 5, "External", "Morgan Stanley"), ("hp", 5, "ExternalCareerSite", "HP"),
        ("accenture", 103, "AccentureCareers", "Accenture"), ("micron", 1, "External", "Micron"),
        ("workday", 5, "Workday", "Workday"), ("cisco", 5, "Cisco_Careers", "Cisco"),
        ("citi", 5, "2", "Citi"), ("thomsonreuters", 5, "External_Career_Site", "Thomson Reuters"),
        ("kla", 1, "Search", "KLA"), ("analogdevices", 1, "External", "Analog Devices"),
        ("hpe", 5, "Jobsathpe", "HPE"), ("motorolasolutions", 5, "Careers", "Motorola Solutions"),
        ("philips", 3, "jobs-and-careers", "Philips"), ("pg", 5, "1000", "P&G"),
        ("capitalone", 12, "Capital_One", "Capital One"), ("blackrock", 1, "BlackRock_Professional", "BlackRock"),
        ("db", 3, "DBWebSite", "Deutsche Bank"), ("pwc", 3, "Global_Experienced_Careers", "PwC"),
        ("tiaa", 1, "Search", "TIAA"), ("athenahealth", 1, "External", "athenahealth"),
        # early-career heavy (verified Dec 2026)
        ("gartner", 5, "EXT", "Gartner"), ("gehc", 5, "GEHC_ExternalSite", "GE HealthCare"),
        ("geaerospace", 5, "GE_ExternalSite", "GE Aerospace"), ("lowes", 5, "LWS_External_CS", "Lowe's"),
        ("abbott", 5, "abbottcareers", "Abbott"), ("pfizer", 1, "PfizerCareers", "Pfizer"),
        ("bakerhughes", 5, "BakerHughes", "Baker Hughes"),
        # graduate programmes (verified Dec 2026)
        ("barclays", 3, "External_Career_Site_Barclays", "Barclays"), ("shell", 3, "ShellCareers", "Shell"),
        ("statestreet", 1, "Global", "State Street"), ("ntrs", 1, "northerntrust", "Northern Trust"),
        ("hitachi", 1, "hitachi", "Hitachi"), ("relx", 3, "relx", "RELX"), ("lseg", 3, "Careers", "LSEG"),
        ("astrazeneca", 3, "Careers", "AstraZeneca"), ("gsk", 5, "GSKCareers", "GSK"),
        ("novartis", 3, "Novartis_Careers", "Novartis"), ("sanofi", 3, "SanofiCareers", "Sanofi"),
        ("medtronic", 1, "MedtronicCareers", "Medtronic"), ("fmr", 1, "FidelityCareers", "Fidelity"),
        # pharma, genomics and research institutes abroad (verified Dec 2026)
        ("roche", 3, "roche-ext", "Roche"), ("bayer", 103, "Bayer_External_Career_Site", "Bayer"),
        ("msd", 5, "SearchJobs", "MSD"), ("argenx", 3, "External_Careers", "argenx"),
        ("illumina", 1, "illumina-careers", "Illumina"), ("qiagen", 502, "QIAGEN", "QIAGEN"),
        ("sanger", 103, "WellcomeSangerInstitute", "Wellcome Sanger Institute"),
        ("embl", 103, "EMBL", "EMBL"), ("crick", 3, "External", "Francis Crick Institute"),
    ],
    # SimplifyJobs' open new-grad list on GitHub: curated roles for new graduates (US, UK, Europe, India).
    "simplify_categories": ["AI/ML/Data", "Product", "Software", "Data Science, AI & Machine Learning"],
    # Amazon's public job search, by country (ISO-3 codes).
    "amazon_countries": ["IND", "JPN", "USA", "GBR", "DEU", "NLD", "IRL", "FRA", "ESP", "LUX", "POL"],
}

# Keywords used to search Workday sites (each search reads up to WORKDAY_PAGES x 20 jobs).
WORKDAY_SEARCHES = ["bioinformatics", "computational biology", "data science graduate",
                    "associate product manager", "product manager", "university graduate", "new grad",
                    "machine learning", "ai engineer", "data scientist", "product analyst", "chief of staff"]
WORKDAY_PAGES = 2

# Early-career searches run on these Workday sites without the title filter, so the history keeps
# fresher postings of every kind (the dashboard still applies the title filter when showing jobs).
WORKDAY_FRESHER_SEARCHES = ["graduate", "fresher", "new associate", "entry level", "trainee", "campus", "2026", "2027"]
WORKDAY_FRESHER_TENANTS = {"accenture", "citi", "barclays", "mastercard", "visa", "ms", "db", "pwc", "gartner",
                           "gehc", "geaerospace", "lowes", "abbott", "pfizer", "bakerhughes", "statestreet", "fmr"}

# Display names for slugs that read badly.
COMPANY_NAMES = {
    "razorpaysoftwareprivatelimited": "Razorpay", "woven-by-toyota": "Woven by Toyota",
    "scaleai": "Scale AI", "paypay": "PayPay", "n8n": "n8n", "elevenlabs": "ElevenLabs",
    "getyourguide": "GetYourGuide", "hellofresh": "HelloFresh", "openai": "OpenAI", "deepl": "DeepL",
    "inmobi": "InMobi", "observeai": "Observe.AI", "highradius": "HighRadius", "fampay": "FamPay",
    "pocketfm": "Pocket FM", "spotdraft": "SpotDraft", "sakana-ai": "Sakana AI",
    "smartnews": "SmartNews", "AveryDennison": "Avery Dennison", "BoschGroup": "Bosch", "AbbVie": "AbbVie", "Continental": "Continental", "promptql": "PromptQL", "ixigo": "ixigo", "swiggy": "Swiggy",
    "freshworks": "Freshworks", "mercari": "Mercari", "paidy": "Paidy", "mindtickle": "MindTickle",
    "doordashusa": "DoorDash", "isomorphiclabs": "Isomorphic Labs",
    "recursionpharmaceuticals": "Recursion", "altoslabs": "Altos Labs", "flohealth": "Flo Health",
    "healx": "Healx", "owkin": "Owkin", "iambic-therapeutics": "Iambic Therapeutics", "cradlebio": "Cradle",
    "latentlabs": "Latent Labs", "basecamp-research": "Basecamp Research", "relationrx": "Relation Therapeutics",
    "lindus": "Lindus Health", "genomicsengland": "Genomics England", "lunit": "Lunit", "mongodb": "MongoDB", "gitlab": "GitLab", "linkedin": "LinkedIn",
}

# Large, well-known employers (lowercase). Marked "Big company" on the dashboard.
BIG_COMPANIES = {
    "barclays", "shell", "state street", "northern trust", "hitachi", "relx", "lseg", "astrazeneca", "gsk",
    "novartis", "sanofi", "medtronic", "fidelity", "bosch group", "boschgroup", "nielseniq", "deliveryhero", "experian",
    "grab", "deliveroo", "rubrik", "imc",
    "amazon", "stripe", "airbnb", "databricks", "adobe", "intel", "nvidia", "salesforce", "mastercard",
    "visa (early careers)", "spotify", "coinbase", "agoda", "openai", "anthropic", "paytm", "swiggy",
    "freshworks", "mercari", "woven by toyota", "paypay", "razorpay", "meesho", "cred", "groww",
    "affirm", "asana", "brex", "chime financial, inc", "cloudflare", "coupang", "datadog", "discord",
    "doordash usa", "doordash", "dropbox", "duolingo", "elastic", "gitlab", "gusto, inc.", "instacart",
    "fin", "lyft", "mongodb", "okta", "pinterest", "reddit", "robinhood", "roblox", "samsara", "sofi",
    "toast", "twilio", "verkada", "waymo", "zscaler", "linkedin", "palantir", "snowflake", "paypal",
    "target", "morgan stanley", "hp", "accenture", "micron", "workday", "cisco", "citi", "thomson reuters",
    "kla", "analog devices", "hpe", "motorola solutions", "philips", "p&g", "capital one", "blackrock",
    "deutsche bank", "pwc", "tiaa", "athenahealth", "adyen", "wise", "celonis", "figma", "notion",
    "perplexity", "scale ai", "browserstack", "sprinklr", "hellofresh", "delivery hero", "n26", "monzo",
}

# ---------------------------------------------------------------- role tracks
# "strong" titles are made for early-career people and get the top title score.
TRACKS = {
    "Bio / Pharma AI": {
        "strong": [r"(graduate|new grad|early career|junior|entry).{0,40}(bioinformatic|computational biolog|"
                   r"data scien|\bai\b|machine learning|digital|r&d)",
                   r"(bioinformatic|computational biolog|data scien|\bai\b|machine learning).{0,40}(graduate|new grad)",
                   r"\b(junior|associate) (bioinformatic|computational biolog)"],
        # clearly biological titles: Bio track at any employer
        "bio_title": [r"bioinformatic", r"computational biolog", r"genomic data", r"\bomics\b",
                      r"cheminformatic", r"clinical data scien", r"biomedical (data|ai|ml)"],
        "title": [r"bioinformatic", r"computational biolog", r"computational scientist", r"genomic data",
                  r"\bomics\b", r"cheminformatic", r"clinical data scien", r"\bscientific (software|data)",
                  r"research (software|data) (engineer|scientist)", r"\bml scientist", r"machine learning scientist"],
        "resume": PROFILE["resume_ai"],
        "only_bio": True,  # other titles go here only at pharma/biotech employers (BIO_COMPANIES)
    },
    "Product (APM / PM)": {
        "strong": [r"associate product manager", r"\bapm\b", r"product manager.{0,20}(new grad|university|graduate|early career)",
                   r"rotational product", r"product (management )?(graduate|new grad)", r"junior product manager"],
        "title": [r"product manager", r"product owner"],
        "resume": PROFILE["resume_pm"],
    },
    "Founder's Office / Strategy": {
        "strong": [r"founder'?s office", r"chief of staff", r"strategy (associate|analyst)",
                   r"business operations (associate|analyst)", r"bizops (associate|analyst)"],
        "title": [r"strategy (and|&) operations", r"\bs&o\b", r"bizops", r"business operations",
                  r"\bgrowth (associate|analyst)", r"\bstrategy\b"],
        "resume": PROFILE["resume_pm"],
    },
    "AI / ML Engineer": {
        "strong": [r"(new grad|university grad|graduate|junior|early career|entry).{0,30}(ai|ml|machine learning|data scien)",
                   r"(\bai\b|\bml\b|machine learning|data scien).{0,30}(new grad|university grad|graduate)"],
        "title": [r"\bai engineer", r"\bml engineer", r"machine learning", r"applied (ai|ml|scientist)",
                  r"\bllm\b", r"genai|generative ai", r"forward deployed", r"\bai (developer|specialist|generalist)",
                  r"data scientist", r"\bnlp\b", r"member of technical staff"],
        "resume": PROFILE["resume_ai"],
    },
    "Product / Data Analyst": {
        "strong": [r"(junior|associate|graduate) (product|data|business) analyst"],
        "title": [r"product analyst", r"data analyst", r"business analyst", r"analytics (associate|analyst)",
                  r"decision scien", r"forward deployed analyst"],
        "resume": PROFILE["resume_pm"],
    },
}

# Titles to drop: too senior or not a full-time role for a 2027 graduate.
# "staff" is dropped except in "chief of staff" and "member of technical staff"; "lead" except "lead generation".
EXCLUDE_TITLE = [
    r"\b(senior|sr\.?|principal|director|vp|vice president|distinguished|architect|expert|phd|postdoc)\b",
    r"\bhead (of|,)", r"(?<!chief of )(?<!technical )\bstaff\b", r"\blead\b(?! generation)",
    r"\b(intern|internship|working student|werkstudent|praktikum|stagiaire|alternance|apprentice(ship)?|"
    r"freelance|contractor|contract|temporary|fixed[- ]term|part[- ]time)\b",
    r"engineering manager", r"manager,? (engineering|machine learning|data science)", r"group (digital )?product",
    r"assistant manager", r"\bam ?/", r"\b(ii|iii|iv)\b", r"\b(l[5-9]|e[5-9])\b",
]
# A "manager" title is dropped unless it is a product or program manager role.
MANAGER_OK = r"product manager|program manager|programme manager"

# Pay floor in lakh rupees a year, set per person as "min_ctc_lpa" in profile.json (0 = no floor).
# Jobs that state lower pay are dropped; most postings state none. The daily history keeps every posting.
MIN_CTC_LPA = float(PROFILE.get("min_ctc_lpa", 18))

# Fresher eligibility (years asked, languages, Master's/PhD, graduation window, senior wording) lives in
# eligibility.py. Groups: "fresher" = posting says it is open to new grads; "likely" = entry-level title
# and no experience asked; "stretch" = asks about 1 year. Everything else is dropped and listed in output/dropped.json.

# These phrases rule a job out for a new graduate.
NOT_FOR_FRESHERS = r"not (intended|suitable|open|meant|designed)\b[^.]{0,80}(new grad|entry[- ]level|graduate|junior)"
NEGATION = r"\b(no|not|non|never|unable|cannot|can't|isn't|aren't|won't|don't|without)\b"

# Your skills (regex keys, matched as whole words) and their weight.
SKILLS = {
    r"llms?": 3, r"large language models?": 3, r"rag": 3, r"retrieval": 2, r"agents?|agentic": 3,
    r"langgraph": 3, r"langchain": 2, r"prompt(ing| engineering)": 2, r"generative ai|genai": 3,
    r"embeddings?": 2, r"vector (database|db|search|store)s?": 2, r"python": 2, r"sql": 2, r"pytorch": 2,
    r"transformers?": 2, r"nlp|natural language": 2, r"machine learning": 2, r"fastapi": 1, r"react": 1,
    r"next\.js": 1, r"docker": 1, r"postgres(ql)?": 1, r"apis?": 1, r"a/b test(s|ing)?": 2,
    r"experiment(s|ation)": 1, r"analytics": 1, r"dashboards?": 1, r"tableau": 1, r"power bi": 1,
    r"product discovery": 2, r"user research": 2, r"roadmaps?": 1, r"prioriti[sz](e|ation)": 1,
    r"stakeholders?": 1, r"0 to 1|zero to one|0-to-1": 2, r"metrics": 1, r"kpis?": 1,
    r"retention": 1, r"economics": 1, r"startups?": 1, r"evals?|evaluations?": 2, r"guardrails?": 2,
    r"hallucinations?": 2,
}

# Healthcare words. The biotech degree is mentioned only for healthcare jobs: a title hit, or at
# least 3 different body hits outside benefits text and "industries such as ..." lists.
HEALTHCARE = [r"health ?care", r"health ?tech", r"digital health", r"clinical", r"\bpatients?\b",
              r"\bhospitals?\b", r"biotech", r"life scienc", r"genomic", r"drug discovery", r"medical device",
              r"bioinformatic", r"clinician", r"\behr\b", r"hipaa", r"pharmaceutical", r"molecular"]

# ---------------------------------------------------------------- regions
REGIONS = {
    "India": ["india", "bengaluru", "bangalore", "mumbai", "pune", "hyderabad", "gurgaon", "gurugram",
              "delhi", "new delhi", "noida", "chennai", "kolkata", "ahmedabad", "lucknow", "jaipur",
              "indore", "kochi", "coimbatore", "trivandrum", "thiruvananthapuram", "mohali", "chandigarh",
              "bhubaneswar", "nagpur", "vadodara", "gandhinagar", "goa", "mysore", "mysuru",
              "visakhapatnam"],
    "Japan": ["japan", "tokyo", "osaka", "kyoto", "fukuoka", "yokohama", "nagoya", "sapporo", "minato",
              "shibuya", "日本", "東京"],
    "Europe": ["germany", "deutschland", "berlin", "munich", "münchen", "hamburg", "frankfurt", "cologne",
               "köln", "stuttgart", "düsseldorf", "leipzig", "würzburg", "netherlands", "nederland",
               "amsterdam", "rotterdam", "utrecht", "eindhoven", "the hague", "france", "paris", "lyon",
               "lille", "ireland", "dublin", "united kingdom", "uk", "england", "london", "manchester",
               "edinburgh", "spain", "madrid", "barcelona", "portugal", "lisbon", "porto", "sweden",
               "stockholm", "denmark", "copenhagen", "finland", "helsinki", "estonia", "tallinn", "poland",
               "warsaw", "krakow", "kraków", "switzerland", "schweiz", "suisse", "zurich", "zürich",
               "geneva", "genève", "lausanne", "basel", "bern", "austria", "vienna", "wien", "belgium",
               "brussels", "italy", "milan", "rome", "czech", "prague", "norway", "oslo", "europe", "emea",
               "luxembourg", "greece", "athens", "romania", "bucharest", "hungary", "budapest", "lithuania",
               "vilnius", "latvia", "riga"],
    "Singapore": ["singapore"],
    "Middle East": ["united arab emirates", "uae", "dubai", "abu dhabi", "qatar", "doha", "saudi", "riyadh"],
    "US": ["united states", "usa", "new york", "nyc", "san francisco", "sf", "bay area", "seattle",
           "boston", "austin", "chicago", "los angeles", "denver", "atlanta", "dallas", "houston",
           "san jose", "san mateo", "palo alto", "mountain view", "menlo park", "sunnyvale", "redmond",
           "miami", "philadelphia", "pittsburgh", "salt lake", "california", "texas", "washington, d.c."],
}
# Case-sensitive patterns on the original location for "US" written as a code.
US_CODE = r"\bUS\b|\bU\.S\.|\bUSA\b|[Rr]emote[- ,(]*US\b|\bUS[- ]?[Rr]emote"
US_STATES = set(("AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ "
                 "NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY DC").split())
CA_PROVINCES = set("ON BC AB QC MB SK NS NB NL PE".split())
# ISO country codes and names from structured fields.
COUNTRY_CODES = {"IND": "India", "JPN": "Japan", "USA": "US", "GBR": "Europe", "DEU": "Europe", "NLD": "Europe",
                 "IRL": "Europe", "FRA": "Europe", "ESP": "Europe", "LUX": "Europe", "POL": "Europe",
                 "IN": "India", "JP": "Japan", "US": "US", "GB": "Europe", "UK": "Europe", "DE": "Europe",
                 "NL": "Europe", "FR": "Europe", "IE": "Europe", "ES": "Europe", "PT": "Europe", "SE": "Europe",
                 "DK": "Europe", "FI": "Europe", "EE": "Europe", "PL": "Europe", "CH": "Europe", "AT": "Europe",
                 "BE": "Europe", "IT": "Europe", "CZ": "Europe", "NO": "Europe", "LU": "Europe", "GR": "Europe",
                 "RO": "Europe", "HU": "Europe", "LT": "Europe", "LV": "Europe",
                 "SG": "Singapore", "SGP": "Singapore", "AE": "Middle East", "ARE": "Middle East",
                 "CHE": "Europe", "DNK": "Europe", "BEL": "Europe", "SWE": "Europe"}

# How realistic a work visa is for a 2027 Indian B.Tech hired straight from India (see
# ~/Downloads/reports/abroad notes). Matched against the location; the best match wins.
# Points are added to the score. Values checked December 2026.
VISA_EASE = [
    # (location pattern, points, label)
    (r"netherlands|amsterdam|rotterdam|utrecht|leiden|eindhoven|the hague|delft|groningen", 10,
     "Netherlands: skilled-migrant visa (about EUR 4,357/month under 30), recognised sponsors only"),
    (r"germany|berlin|munich|münchen|hamburg|frankfurt|heidelberg|mainz|darmstadt|cologne|köln|"
     r"stuttgart|düsseldorf|leverkusen|penzberg|biberach|ingelheim", 12,
     "Germany: EU Blue Card (about EUR 45.9k for recent grads), any employer can hire"),
    (r"ireland|dublin|cork|galway", 10,
     "Ireland: Critical Skills permit (about EUR 36.8k for recent grads) covers ICT and pharma"),
    (r"japan|tokyo|osaka|kyoto|yokohama|fukuoka", 8,
     "Japan: engineer visa is routine; the hard part is English-only roles"),
    (r"united arab emirates|uae|dubai|abu dhabi", 8,
     "UAE: employer-sponsored visa, no salary floor, quick"),
    (r"belgium|brussels|ghent|leuven|antwerp|mechelen|sweden|stockholm|gothenburg|austria|vienna|"
     r"luxembourg", 6, "EU country with a skilled-worker or Blue Card route"),
    (r"denmark|copenhagen|aarhus|bagsværd|måløv", 4,
     "Denmark: Pay Limit about DKK 552k, hard for new grads"),
    (r"singapore", 4, "Singapore: Employment Pass (S$6,000 from 2027) plus points test"),
    (r"united kingdom|\buk\b|england|london|cambridge|oxford|manchester|edinburgh|stevenage|macclesfield", 2,
     "UK: licensed sponsors only (new-entrant floor about GBP 33.4k); apply where sponsorship is stated"),
    (r"switzerland|zurich|zürich|basel|geneva|lausanne", -8, "Switzerland: non-EU quota, rarely for new grads"),
]
# Pharma, biotech and bio-AI employers (lowercase). Their generic AI/data titles go to the Bio track.
BIO_COMPANIES = {
    "astrazeneca", "gsk", "novartis", "sanofi", "roche", "genentech", "novo nordisk", "bayer",
    "boehringer ingelheim", "merck kgaa", "merck", "ucb", "lundbeck", "genmab", "argenx", "galapagos",
    "takeda", "pfizer", "eli lilly", "lilly", "amgen", "biontech", "illumina", "qiagen", "oxford nanopore",
    "isomorphic labs", "recursion", "benevolentai", "instadeep", "owkin", "cradle", "labgenius",
    "bioptimus", "insilico medicine", "medtronic", "philips", "athenahealth", "genomics england",
    "wellcome sanger institute", "embl", "embl-ebi", "basecamp research", "latent labs", "msd",
    "relation therapeutics", "healx", "altos labs", "iambic therapeutics", "lindus health", "lunit",
    "francis crick institute",
}

# ---------------------------------------------------------------- visa and language
VISA_DENIED = [
    r"\b(no|not|unable to|cannot|can't|can not|don't|do not|won't|will not|isn't|aren't|are not able to|"
    r"not able to|not in a position to)\b[^.]{0,60}(sponsor|visa|relocat|work permit)",
    r"without (the need for |requiring )?(visa )?sponsorship",
    r"must (already )?(have|hold|possess) (the |a valid |full )?(right|authori[sz]ation|permit) to work",
    r"authori[sz]ed to work in [^.]{0,40}(now and in the future|without)",
    r"not (be )?eligible for (visa|sponsorship)", r"sponsorship is not (available|offered|provided)",
]
VISA_OFFERED = [
    r"\b(we|will|can|able to|happy to|do)\b[^.]{0,30}(sponsor|support)[^.]{0,30}(visa|work permit|relocation)",
    r"visa (sponsorship|support) (is |will be )?(available|provided|offered|included)",
    r"relocation (package|support|assistance|bonus|allowance)", r"blue card", r"kennismigrant",
    r"highly skilled migrant", r"ビザ", r"visa sponsorship",
]
# Employers known to sponsor (public statements or registers). Unclear jobs here get no penalty.
KNOWN_SPONSORS = {"mercari", "paypay", "woven by toyota", "smartnews", "sakana ai", "rakuten", "adyen",
                  "mollie", "miro", "databricks", "wise", "spotify", "celonis", "deepl", "n26", "helsing",
                  "getyourguide", "hellofresh", "agoda", "pocket fm",
                  # UK Home Office or Dutch IND register, checked 2026-12-07
                  "isomorphic labs", "relation therapeutics", "healx", "astrazeneca", "gsk", "novartis", "roche",
                  "bayer", "msd", "illumina", "wellcome sanger institute", "embl", "qiagen", "genomics england",
                  "cradle", "latent labs", "basecamp research", "recursion", "francis crick institute", "sanofi"}
JAPANESE_REQUIRED = [r"\bjlpt\b", r"\bn[12]\b(?! ?-?\d)", r"(business|native|fluent|professional)[- ]level (of )?japanese",
                     r"fluen(t|cy) in japanese", r"japanese (fluency|proficiency) (is )?required",
                     r"日本語(ネイティブ|ビジネス)", r"japanese_level_(business|fluent|native)"]
JAPANESE_NOT_REQUIRED = (r"\b(no|not)\b[^.]{0,20}japanese[^.]{0,20}(required|necessary|needed)|"
                         r"japanese (is )?(not required|a plus|optional|nice to have)")

# ---------------------------------------------------------------- output
DRAFT_MIN_SCORE = 40     # drafts only for jobs at or above this score
DRAFTS_PER_COMPANY = 2   # and only for the best two roles per company
STALE_DAYS = 45          # older postings are flagged and lose points
MAKE_COVER_PDFS = False  # set to True to write a PDF cover letter for each top job again
