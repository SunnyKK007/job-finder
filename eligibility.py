"""Is this posting really open to a fresher?

Reads the full posting text and returns what it asks for: years of experience (required and
preferred, ranges included), a non-English language, a Master's or PhD, a graduation window,
senior wording, and positive fresher evidence. finder.py turns this into a group and a score.
"""
import re

GRAD_YEAR = 2027
STRETCH_MAX_YEARS = 3  # postings asking 2 or 3 years are shown as stretch, 4+ are dropped

WORD_NUM = {w: str(i) for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen".split())}

# Section headings that start a "nice to have" block, and ones that start a "must have" block.
PREF_HEAD = (r"preferred|nice[- ]to[- ]haves?|bonus( points)?|pluses|good to have|desirable|ideally|"
             r"would be (great|nice|a plus)|extra credit|it'?s a plus|not required but")
REQ_HEAD = (r"requirements|required|minimum qualifications|basic qualifications|must[- ]haves?|what you('ll)? need|"
            r"you have|you bring|you will have|qualifications|what we('re| are) looking for|about you|who you are|"
            r"your profile|your experience|skills (and|&) experience|we expect|you should have|key skills")
PREF_INLINE = r"preferred|is a plus|are a plus|a plus\b|nice to have|bonus|ideally|desirable|advantageous|beneficial"

YEARS = (r"(?<![\d.$€£¥,])(\d{1,2})\s*(?:\+|plus)?\s*(?:(?:-|–|—|to)\s*(\d{1,2}))?\s*\+?\s*(?:\(\d+\)\s*)?"
         r"(?:years?|yrs?)\b")
NOT_EXPERIENCE_BEFORE = (r"(last|past|ago|founded|over the|for the|degree|service|vest|anniversar|history|since|"
                         r"within|in the next|every|age|aged|under|first|next|in|after|by)\W*$")
NOT_EXPERIENCE_AFTER = (r"\W*(old|ago|degree|bachelor|program|programme|of (age|history|operation|growth|existence|study|"
                        r"studies|university|college)|in business|warranty|contract|term|anniversary|course|study|"
                        r"of (your|a) (degree|bachelor)|of (full[- ]time )?(education|schooling))")

LANGS = "french|german|dutch|italian|spanish|portuguese|polish|czech|swedish|danish|norwegian|finnish|hebrew|arabic|" \
        "korean|mandarin|chinese|cantonese|turkish|hungarian|romanian|greek|russian|serbian|vietnamese|thai|indonesian"
LANG_LEVEL = r"fluen\w*|native|proficien\w*|business[- ]level|professional[- ]level|working (knowledge|proficiency)|" \
             r"excellent|strong|good command|command of|c1|c2|b2|mother tongue|full professional|speak|written and (verbal|spoken)"
LANG_SOFT = r"\b(a plus|is a plus|are a plus|nice to have|preferred|advantage\w*|bonus|beneficial|desirable|helpful|ideally|not required|not necessary|optional)\b"

# Common short words, for spotting postings written in another language.
STOPWORDS = {
    "dutch": "de het een en van je jij wij we zijn voor met naar ook bij als niet wat hebt jouw onze".split(),
    "german": "der die das und ist wir sie ihr mit für bei auf eine einen zu von dein deine unser unsere".split(),
    "french": "le la les et est nous vous avec pour une des du au dans sur votre notre vos nos".split(),
    "spanish": "el la los las y es con para una del nuestro nuestra tu tus su sus que por".split(),
    "italian": "il lo gli le e con per una del della nostro nostra tuo tua che di sono".split(),
    "portuguese": "o os as e com para uma do da nosso nossa seu sua que de em são".split(),
    "english": "the and you we with for our your are to of in on as is will be this that".split(),
}

SENIOR = [r"senior profile", r"seasoned", r"extensive (professional |industry |hands-on )?experience",
          r"proven track record", r"solid (professional |industry )?experience", r"significant (professional |industry )?experience",
          r"several years", r"multiple years", r"many years", r"substantial experience", r"deep (industry )?experience",
          r"experienced (professional|engineer|scientist|manager|candidate)", r"mid[- ]level", r"senior[- ]level",
          r"lead (a|the) team", r"line management", r"people management", r"managed (a )?team",
          r"demonstrated (professional |work |industry )?experience working"]

FRESHER = [r"new grad", r"new graduate", r"recent grad\w*", r"fresh(er|ers)\b", r"fresh graduate", r"university grad\w*",
           r"college grad\w*", r"campus (hire|hiring|recruit\w*|program\w*)", r"graduate (program|programme|scheme|role|position|trainee)",
           r"early[- ]career", r"entry[- ]level", r"no (prior |previous )?(professional |work )?experience (is )?(required|needed|necessary)",
           r"\b0\s*(-|–|to)\s*[12]\s*(years|yrs)", r"\b0\+?\s*(years|yrs)", r"zero (to|-) (one|two|1|2) years?",
           r"internships? (count|counts|included|including)", r"(including|incl\.?) internships?",
           r"(academic|university|school|personal) projects? (count|counts|included)", r"class of 2027",
           r"graduat\w+ (in|by|between)[^.]{0,40}2027", r"2027 (graduates?|grads?|cohort|intake|start)", r"\b27卒",
           r"rotational program", r"trainee program", r"apprenticeship (program|programme|role|position)",
           r"(coursework|university|academic|research) projects?,? (or |and )?internships?", r"through (university|academic) (coursework|projects)",
           r"internships? or (personal |academic |university |research )?(project|research)s? experience",
           r"(project|research) or internship experience", r"\(?(e\.g\.,?|such as|incl\w*|including)\s*internships?",
           r"(it'?s|it is) (ok|okay|fine) if you (only )?(have )?(worked|experience)[^.]{0,60}(student|side project|universit|class)",
           r"student (clubs|projects|societies)", r"side projects? (count|are welcome|welcome)",
           r"level:?\s*(junior|entry|graduate)", r"open to (all )?(levels|juniors|graduates)"]

NEGATION = r"\b(no|not|non|never|unable|cannot|can't|isn't|aren't|won't|don't|without)\b"


def segments(text):
    """Bullets and sentences, in order. Headings like 'Preferred qualifications' come out as their own short segment."""
    t = re.sub(r"\s*[•·▪●◦]\s*", "\n", text)
    t = re.sub(r"(?<=[.!?;:])\s+", "\n", t)
    t = re.sub(r"\s{2,}", "\n", t)
    return [s.strip() for s in t.split("\n") if s.strip()]


def _is_heading(seg, pattern):
    """A short line like 'Preferred qualifications' or 'Nice to have:'; not a sentence like 'MBA preferred.'"""
    words = re.findall(r"\w+", seg)
    return (0 < len(words) <= 7 and not re.search(r"[.!?]$", seg) and re.match(r"\W*(" + pattern + r")", seg, re.I)
            and not re.search(r"\d+\s*\+?\s*years?", seg, re.I))


def walk(text):
    """(segment, 'required'|'preferred') for every non-heading segment, tracking which block it sits in.
    'Preferred: Master's degree' splits at the colon, so a segment ending in a heading word and ':' also switches mode."""
    mode = "required"
    for seg in segments(text):
        if _is_heading(seg, PREF_HEAD) or re.fullmatch(r"(" + PREF_HEAD + r")\W*:", seg, re.I):
            mode = "preferred"
            continue
        if _is_heading(seg, REQ_HEAD):
            mode = "required"
            continue
        yield seg, ("preferred" if mode == "preferred" or re.search(PREF_INLINE, seg) else "required"), mode == "preferred"


def experience_asks(text):
    """[(min_years, max_years_or_None, 'required'|'preferred', snippet)] for every experience demand."""
    t = text.lower()
    t = re.sub(r"\b(" + "|".join(WORD_NUM) + r")\b(?=[\s+()\d–-]{0,8}(years?|yrs?)\b)", lambda m: WORD_NUM[m.group(1)], t)
    out = []
    for seg, kind, _ in walk(t):
        for m in re.finditer(YEARS, seg):
            lo, hi = int(m.group(1)), int(m.group(2)) if m.group(2) else None
            if lo > 15 or (hi is not None and (hi > 20 or hi < lo)):
                continue
            before, after = seg[max(0, m.start() - 40):m.start()], seg[m.end():m.end() + 80]
            if re.search(NOT_EXPERIENCE_BEFORE, before) or re.match(NOT_EXPERIENCE_AFTER, after):
                continue
            bare = re.match(r"\W*(required|minimum|needed|mandatory|preferred|desired)\b", after)  # "Work experience: 3+ years required"
            if not (bare or re.search(r"experience|exp\b|working|work\b|building|shipping|hands-on|track record|professional|"
                                      r"industry|managing|leading|doing|developing|designing|delivering|background|"
                                      r"^\W*(in|of|as|on|with)\b", after) or "experience" in before):
                continue
            if bare:
                kind = "preferred" if bare.group(1) in ("preferred", "desired") else "required"
            elif kind == "preferred" and re.search(r"\b(minimum|required|at least|must)\b", seg):
                kind = "required"
            if re.search(r"\b(up ?to|or less|no more than|less than|maximum( of)?|max\.?|under|at most)\W*(around|about|approx\.?)?\W*$",
                         before):
                lo, hi = 0, (hi or lo)  # "up to around 1 year": a ceiling, open to people with none
            if lo == 0 and hi is None:
                continue
            out.append((lo, hi, kind, seg[:140]))
    return out


def required_years(asks):
    """(min, max) the posting insists on: the highest required minimum and the top of its range."""
    req = [(lo, hi) for lo, hi, k, _ in asks if k == "required"]
    if not req:
        return None, None
    lo = max(r[0] for r in req)
    hi = max((r[1] or r[0]) for r in req)
    return lo, hi


def language_required(text):
    """A non-English language the job needs, e.g. 'French'. None if not needed or only a plus."""
    for seg in segments(text.lower()):
        for m in re.finditer(r"\b(" + LANGS + r")\b", seg):
            near = seg[max(0, m.start() - 90):m.end() + 90]
            if not re.search(LANG_LEVEL + r"|\b(required|must|essential|mandatory|need)\b", near):
                continue
            if re.search(LANG_SOFT, near):
                continue
            if re.search(r"(customers|clients|markets?|teams?|offices?|users)\b[^.]{0,30}\b" + m.group(1), near) and \
                    not re.search(r"\b(you|your|candidate)\b", near):
                continue
            return m.group(1).title()
    return None


def posting_language(text):
    """'english', or the language most of the posting is written in."""
    words = re.findall(r"[a-zàâäçéèêëîïôöùûüßñ]+", text.lower()[:4000])
    if len(words) < 40:
        return "english"
    counts = {lang: sum(w in set(sw) for w in words) for lang, sw in STOPWORDS.items()}
    best = max(counts, key=counts.get)
    return best if best != "english" and counts[best] > counts["english"] * 1.2 else "english"


def advanced_degree_required(text):
    """'Master's' or 'PhD' if the posting insists on one, with no Bachelor's alternative."""
    for seg, kind, under_pref_heading in walk(text.lower()):
        if under_pref_heading:
            continue
        if re.search(r"\bbachelor|\bb\.?\s?(s|sc|tech|e|a)\b|undergraduate|\bbs/ms\b|\bbs or ms\b", seg):
            continue
        leads = re.match(r"\W*(a |an )?(ph\.?\s?d|doctorate|master|m\.?\s?sc|m\.?\s?tech|m\.?\s?s\.?\b|mba|advanced degree|graduate degree)", seg)  # bullet that starts with the degree
        if re.search(r"or equivalent (practical |work )?experience|currently (pursuing|enrolled)", seg):
            continue
        soft = re.search(PREF_INLINE, seg)
        # "Advanced degree, ideally a PhD": the soft word only softens the second, higher degree
        upgrade = leads and re.search(r"(" + PREF_INLINE + r")\W+(a |an )?(ph\.?\s?d|doctorate|master)", seg)
        if soft and not upgrade:  # "PhD is a plus"; but "Advanced degree, ideally a PhD" still requires the advanced degree
            continue
        m = re.search(r"\b(ph\.?\s?d|doctorate|doctoral)\b", seg)
        if m and soft:
            m = None
        if m and (leads or re.search(r"\b(required|must|minimum|need|hold|holding|completed|have a|with a)\b", seg)):
            return "PhD"
        m = re.search(r"\b(master(?:'s|’s|s| degree| of| in)|m\.?\s?sc|m\.?\s?tech|m\.?\s?s\.?|m\.?\s?e\.|mba|advanced degree|graduate degree|post[- ]?graduate degree)(?=\W)", seg)
        if m and (leads or re.search(r"\b(degree|required|must|minimum|hold|completed)\b", seg)) and \
                not re.search(r"pursuing|studying|enrolled|student", seg):
            return "MBA" if "mba" in m.group(0) else "Master's"
    return None


def grad_window(text):
    """True if the posting's graduation window includes GRAD_YEAR, False if it excludes it, None if not stated."""
    t = text.lower()
    verdicts = []
    for seg in segments(t):
        if not re.search(r"graduat|degree|class of|cohort|intake|complete(d)? your (studies|degree)|final[- ]year", seg):
            continue
        years = [int(y) for y in re.findall(r"\b(202[3-9])\b", seg)]
        if not years:
            continue
        lo, hi = min(years), max(years)
        by_deadline = re.search(r"\bby\b|\bbefore\b|no later than|or earlier", seg) and hi >= GRAD_YEAR
        verdicts.append(bool(lo <= GRAD_YEAR <= hi or by_deadline))
    if not verdicts:
        return None
    return any(verdicts)


def senior_wording(text):
    t = text.lower()
    hits = []
    for p in SENIOR:
        for m in re.finditer(p, t):
            if not re.search(NEGATION, t[max(0, m.start() - 40):m.start()]):
                hits.append(m.group(0))
                break
    return hits


def fresher_evidence(title, text):
    t = (title + ". " + text).lower()
    hits = []
    for p in FRESHER:
        for m in re.finditer(p, t):
            if not re.search(NEGATION, t[max(0, m.start() - 50):m.start()]):
                hits.append(m.group(0))
                break
    return hits


ANY_YEARS = re.compile(r"(degree with any (?:number of )?years of (?:relevant )?experience)[^.•\n]*", re.I)


def assess(title, text):
    text = ANY_YEARS.sub(r"\1", text)  # tiered "bachelor's with any years, or diploma with 6 years": a degree holder needs none
    asks = experience_asks(text)
    lo, hi = required_years(asks)
    pref = max((a[0] for a in asks if a[2] == "preferred"), default=None)
    return dict(asks=asks, req_min=lo, req_max=hi, pref_min=pref, language=language_required(text),
                written_in=posting_language(text), degree=advanced_degree_required(text), grad_ok=grad_window(text),
                senior=senior_wording(text), fresher=fresher_evidence(title, text))


def verdict(a, title):
    """('drop', reason) | ('fresher', reason) | ('likely', reason) | ('stretch', reason)."""
    tl = re.sub(r"[_|]+", " ", title.lower())
    entry_title = bool(re.search(r"\b(junior|jr\.?|graduate|grad|entry|associate|trainee|apprentice|analyst i\b|engineer i\b|"
                                 r"scientist i\b|level 1|l1\b|campus|fresher|new grad|early career|university|analyst)\b", tl))
    if re.search(r"\bph\.?\s?d\b|\bdoctoral\b|post[- ]?doc|\bmaster'?s\b|\bmba\b|\bm\.?\s?tech\b|\bms\b(?! office)", tl):
        return "drop", "Title is for Master's, PhD or MBA graduates"
    if a["written_in"] != "english":
        return "drop", f"Posting is in {a['written_in'].title()}"
    if a["language"]:
        return "drop", f"{a['language']} required"
    if a["degree"]:
        return "drop", f"{a['degree']} required"
    if a["grad_ok"] is False:
        return "drop", f"Graduation window excludes {GRAD_YEAR}"
    lo, hi = a["req_min"], a["req_max"]
    if lo is not None and lo > STRETCH_MAX_YEARS:
        return "drop", f"Asks {lo}+ years"
    if lo is not None and lo >= 2:  # freshers do apply to these (simulated students and a human spot-check both did)
        span = f"{lo}-{hi}" if hi and hi > lo else f"{lo}+"
        return "stretch", f"Stretch: asks {span} years"
    if lo == 1 and hi is not None and hi >= 3:
        return "stretch", f"Stretch: asks {lo}-{hi} years"
    if a["pref_min"] is not None and a["pref_min"] >= 3:
        return "drop", f"Prefers {a['pref_min']}+ years"
    strong_senior = [s for s in a["senior"] if re.search(r"senior|seasoned|extensive|track record|solid|significant|several|"
                                                         r"multiple|many|substantial|deep|mid", s)]
    if a["fresher"]:
        if lo == 1:
            counts = any(re.search(r"intern|project", f) for f in a["fresher"])
            return ("fresher", "Asks 1 year, internships count") if counts else ("stretch", "Stretch: asks 1 year")
        return "fresher", "Open to freshers: " + a["fresher"][0]
    if strong_senior:
        return "drop", f"Senior wording: \"{strong_senior[0]}\""
    if lo == 1:
        return "stretch", "Asks 1 year"
    if re.search(r"\b(specialist|level|grade|band|associate)\s*[2-9]\b|\b(ii|iii|iv)\b", tl):
        return "drop", "Title is a level above entry"
    if entry_title:
        return "likely", "Entry-level title, no years asked"
    return "drop", "No sign it is open to freshers"
