"""Writes outreach drafts for each good job. Nothing is ever sent.

Drafts per job, in the order you should use them:
  1. referral      LinkedIn message to someone at the company (under 150 words)
  2. connect_note  LinkedIn connection note (300 characters max)
  3. follow_up     one follow-up, 5 to 7 days later
  4. cold_email    short email to a founder or hiring manager (one question)
  5. cover         cover note with 2-3 fit bullets

Rules:
  - The biotech degree is mentioned only when the job is healthcare-related.
  - Each proof point is real work from your resume, picked to match the job's skills.
  - Lines starting with VERIFY need your own words before sending. Recruiters reject
    applications with invented or generic specifics.
"""

GITHUB = "github.com/SunnyKK007"

# Proof points from your resume. Each is matched to job skills (labels from config.SKILLS).
EVIDENCE = [
    ({"rag", "retrieval", "agent", "langgraph", "langchain", "embedding", "vector", "llm", "large language model", "generative ai"},
     "Built, as a personal project, an agentic RAG assistant on LangGraph and Gemini with relevance grading, web-search fallback and hallucination checks, deployed on Hugging Face and Vercel"),
    ({"eval", "guardrail", "hallucination", "prompt"},
     "Built LLM tools with guardrails and evaluation; in one, a code validator caught 15 of 15 fabricated legal citations"),
    ({"product discovery", "user research", "0 to 1", "roadmap", "prioritis", "stakeholder", "retention", "kpi", "metrics"},
     "Helped take a diabetes prevention product from 0 to 1 during my AI Developer internship at 360 Technology Groups: found cost was the main sign-up barrier and designed an insurance-first billing flow that made it free for insured patients"),
    ({"sql", "analytics", "dashboard", "tableau", "power bi", "a/b test", "experiment", "economics"},
     "Analysed, as a personal project, a large restaurant dataset in SQL (joins, window functions, segmentation) to explain what drives ratings and pricing"),
    ({"pytorch", "transformer", "nlp", "machine learning", "python"},
     "Trained, in a Kaggle hackathon, a CNN + Transformer model in PyTorch that wins 63.5% of Hangman games on unseen words, using 30M generated training states"),
    ({"fastapi", "react", "next.js", "docker", "postgres", "api"},
     "Shipped full-stack AI features during my internship: React Native app, Next.js dashboard and FastAPI + PostgreSQL backend for a healthcare platform"),
]
HEALTH_EVIDENCE = ("Helped build a CDC-recognized diabetes prevention platform as an AI Developer Intern, "
                   "with HIPAA-aligned data handling and dietitian review of AI advice")

TRACK_DEFAULT = {
    "Product (APM / PM)": 2, "Founder's Office / Strategy": 2, "AI / ML Engineer": 0, "Product / Data Analyst": 3,
    "Bio / Pharma AI": 0,
}


def pick_evidence(job, n=3):
    skills = set(job.get("skills", []))
    ranked = sorted(range(len(EVIDENCE)), key=lambda i: -len(EVIDENCE[i][0] & skills))
    chosen = [EVIDENCE[i][1] for i in ranked if EVIDENCE[i][0] & skills][:n]
    if not chosen:
        chosen = [EVIDENCE[TRACK_DEFAULT[job["track"]]][1]]
    # Product and strategy roles always lead with the internship product story.
    if job["track"] in ("Product (APM / PM)", "Founder's Office / Strategy"):
        product = EVIDENCE[2][1]
        chosen = [product] + [e for e in chosen if e != product][: n - 1]
    if job["healthcare"]:
        chosen = [HEALTH_EVIDENCE] + chosen[: n - 1]
    return chosen


def background(job):
    if job["healthcare"]:
        return "a final-year B.Tech student in Biotechnology and Bioinformatics at IIT Hyderabad (graduating 2027)"
    return "a final-year B.Tech student at IIT Hyderabad (graduating 2027) with a Minor in Economics"


# You apply as a fresher: say so plainly, and present the internship as an internship.
FRESHER_LINE = "I'm applying as a fresher for a full-time role after I graduate in 2027, with one AI internship behind me."


# ---------------------------------------------------------------- cover letter (prose, business format)
# Each proof point written as a full sentence for the letter. Keys are EVIDENCE indexes.
LETTER_SENTENCES = {
    0: ("In a personal project, I built an agentic RAG assistant on LangGraph and Gemini that routes each question, "
        "grades the relevance of what it retrieves, falls back to web search when needed and checks its answer for "
        "hallucinations before replying."),
    1: ("I have also built LLM tools where evaluation came first: I tested them on cases the rules had never seen and "
        "used a deliberately unreliable model to prove the guardrails held. In one tool, a validator caught 15 of 15 "
        "fabricated legal citations."),
    3: ("In a personal analytics project, I used SQL joins, window functions and segmentation on a large restaurant "
        "dataset to explain what drives ratings and pricing."),
    4: ("In a Kaggle hackathon, I trained a CNN + Transformer model in PyTorch that wins 63.5% of Hangman games on "
        "words it has never seen."),
    5: ("I also shipped full-stack features across a React Native app, a Next.js dashboard and a FastAPI and "
        "PostgreSQL backend."),
}
INTERNSHIP = {
    "product": ("During my AI Developer internship at 360 Technology Groups, I worked on a diabetes prevention product "
                "from 0 to 1. I found that cost was the main barrier to patient sign-up and designed an insurance-first "
                "billing flow that made the program free for insured patients, and I helped scope an AI health coach "
                "with dietitian review to keep its advice safe."),
    "ai": ("During my AI Developer internship at 360 Technology Groups, I shipped a human-in-the-loop AI coach using "
           "GPT-4o and Gemini for 24/7 chat and meal-photo feedback, with dietitians reviewing the AI's advice, and "
           "built multi-modal food logging with GPT-4o Vision and wearable sync."),
    "health": ("During my AI Developer internship at 360 Technology Groups, I helped build a CDC-recognized diabetes "
               "prevention platform from 0 to 1, with HIPAA-aligned data handling, an insurance-first billing flow "
               "and an AI health coach whose advice is reviewed by dietitians."),
}
VALUE = {
    "Bio / Pharma AI": ("What I would bring to {co} is a mix that is still uncommon: a degree in biotechnology and "
                        "bioinformatics, so I can follow the science, together with hands-on experience building "
                        "ML and LLM software that works with biomedical data."),
    "AI / ML Engineer": ("What I would bring to {co} is a careful way of building with AI: start from the user's problem, "
                         "ship a small working version, and measure whether it really helps before scaling it."),
    "Product (APM / PM)": ("What I would bring to {co} is the habit of starting from the user's problem, shipping a "
                           "small version quickly and using data to decide what to build next."),
    "Founder's Office / Strategy": ("What I would bring to {co} is structured problem solving and the ability to turn an "
                                    "ambiguous problem into a plan and then execute it. At E-Cell IIT Hyderabad, I "
                                    "also helped students take startup ideas from problem discovery to pitch."),
    "Product / Data Analyst": ("What I would bring to {co} is strong SQL and Python and the habit of turning data into "
                               "a clear recommendation that a team can act on."),
}
PROJECT_DEFAULT = {"AI / ML Engineer": [0, 1], "Bio / Pharma AI": [0, 1], "Product (APM / PM)": [0, 3],
                   "Founder's Office / Strategy": [3, 0], "Product / Data Analyst": [3, 4]}


def cover_letter(job):
    """Business-format cover letter body (salutation to sign-off), 250-400 words, prose paragraphs."""
    co, title, track = job["company"], job["title"], job["track"]
    skills = set(job.get("skills", []))
    if job["healthcare"] or track == "Bio / Pharma AI":
        degree = ("a final-year B.Tech student in Biotechnology and Bioinformatics at IIT Hyderabad, "
                  "graduating in 2027")
        intern = INTERNSHIP["health"]
    else:
        degree = "a final-year B.Tech student at IIT Hyderabad, graduating in 2027 with a Minor in Economics"
        intern = INTERNSHIP["ai" if track == "AI / ML Engineer" else "product"]
    ranked = sorted(LETTER_SENTENCES, key=lambda i: -len(EVIDENCE[i][0] & skills))
    projects = [i for i in ranked if EVIDENCE[i][0] & skills][:2] or PROJECT_DEFAULT[track]
    if len(projects) < 2:
        projects += [i for i in PROJECT_DEFAULT[track] if i not in projects][: 2 - len(projects)]
    paras = [
        "Dear Hiring Manager,",
        f"I am writing to apply for the {title} position at {co}. I am {degree}, and I am applying as a fresher "
        f"for a full-time role, with one AI internship and several shipped projects behind me.",
        intern,
        " ".join(LETTER_SENTENCES[i] for i in projects),
        VALUE[track].format(co=co),
        f"Thank you for considering my application. My resume is attached and my projects are at {GITHUB}. "
        f"I would welcome the opportunity to discuss how I can contribute to your team.",
        "Sincerely,\nSunny Kant Kumar",
    ]
    return "\n\n".join(paras)


def lower_first(s):
    return s[0].lower() + s[1:]


def make(job):
    co, title, url = job["company"], job["title"], job["url"]
    ev = pick_evidence(job)
    top = ev[0]

    referral = (
        f"Hi [Name],\n\n"
        f"I'm Sunny, {background(job)}. I'm applying for the {title} role at {co}: {url}\n\n"
        f"{FRESHER_LINE}\n\n"
        f"Why I think I fit: I {lower_first(top)}.\n\n"
        f"Would you be comfortable referring me? I've attached my resume. If it's not a good fit or "
        f"you're not the right person, no worries at all, and thank you for reading."
    )

    connect = f"Hi [Name], I'm Sunny, a 2027 fresher from IIT Hyderabad, applying for {title} at {co}. I {lower_first(top)}. Could I ask you a quick question about the team?"
    if len(connect) > 300:
        connect = f"Hi [Name], I'm Sunny, a 2027 fresher from IIT Hyderabad, applying for {title} at {co}. I build and ship AI products ({GITHUB}). Could I ask you a quick question about the team?"
    connect = connect[:300]

    follow_up = (
        f"Hi [Name], just following up on my note about the {title} role at {co}. "
        f"Happy to share anything that helps, and completely fine if now isn't a good time. Thanks again."
    )

    subject = f"{title[:32]} at {co}"[:50]
    cold = (
        f"Subject: {subject}\n\n"
        f"Hi [Name],\n\n"
        f"I'm Sunny, {background(job)}. I {lower_first(top)}.\n\n"
        f"VERIFY: one sentence on what you like about {co}'s product, in your own words.\n\n"
        f"I'm looking for my first full-time role and would love it to be the {title} role. Would you be open to a 15-minute call?\n\n"
        f"Sunny\n{GITHUB}"
    )

    cover = cover_letter(job)
    return {"referral": referral, "connect_note": connect, "follow_up": follow_up,
            "cold_email": cold, "cover": cover}
