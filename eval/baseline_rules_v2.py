"""Baseline 1: v1 regex rules plus hand-written rules for degree, field, location, work authorization, language,
equivalent experience and graduation window. Tuned on dev and train only; the test split is scored once."""
import re
from eval import baseline_regex as v1

PREF = re.compile(r"\b(?:preferred|a plus|plus\b|nice to have|bonus|ideally|advantage|desirable|wünschenswert|von vorteil)", re.I)

COUNTRY = {
    "germany": "DE", "deutschland": "DE", "united kingdom": "GB", "uk": "GB", "england": "GB", "switzerland": "CH",
    "schweiz": "CH", "austria": "AT", "österreich": "AT", "france": "FR", "netherlands": "NL", "spain": "ES",
    "portugal": "PT", "italy": "IT", "ireland": "IE", "poland": "PL", "sweden": "SE", "denmark": "DK", "norway": "NO",
    "finland": "FI", "belgium": "BE", "czech republic": "CZ", "romania": "RO", "greece": "GR", "estonia": "EE",
    "united states": "US", "usa": "US", "u.s.": "US", "canada": "CA", "mexico": "MX", "brazil": "BR",
    "argentina": "AR", "colombia": "CO", "india": "IN", "japan": "JP", "singapore": "SG", "australia": "AU",
    "new zealand": "NZ", "israel": "IL", "united arab emirates": "AE", "uae": "AE", "south korea": "KR",
    "china": "CN", "hong kong": "HK", "philippines": "PH", "vietnam": "VN", "indonesia": "ID", "south africa": "ZA",
    "london": "GB", "manchester": "GB", "edinburgh": "GB", "farringdon": "GB", "berlin": "DE", "munich": "DE",
    "münchen": "DE", "hamburg": "DE", "frankfurt": "DE", "cologne": "DE", "köln": "DE", "stuttgart": "DE",
    "düsseldorf": "DE", "leipzig": "DE", "zürich": "CH", "zurich": "CH", "basel": "CH", "geneva": "CH", "bern": "CH",
    "vienna": "AT", "wien": "AT", "paris": "FR", "amsterdam": "NL", "rotterdam": "NL", "madrid": "ES",
    "barcelona": "ES", "lisbon": "PT", "milan": "IT", "dublin": "IE", "warsaw": "PL", "krakow": "PL",
    "stockholm": "SE", "copenhagen": "DK", "oslo": "NO", "helsinki": "FI", "brussels": "BE", "prague": "CZ",
    "new york": "US", "nyc": "US", "san francisco": "US", "seattle": "US", "boston": "US", "austin": "US",
    "chicago": "US", "los angeles": "US", "denver": "US", "atlanta": "US", "washington, dc": "US",
    "toronto": "CA", "vancouver": "CA", "montreal": "CA", "bangalore": "IN", "bengaluru": "IN", "hyderabad": "IN",
    "pune": "IN", "mumbai": "IN", "chennai": "IN", "gurugram": "IN", "gurgaon": "IN", "noida": "IN",
    "new delhi": "IN", "delhi": "IN", "belgrade": "RS", "belgrad": "RS", "serbia": "RS", "serbien": "RS",
    "ontario": "CA", "palo alto": "US", "mountain view": "US", "menlo park": "US", "sunnyvale": "US", "san jose": "US",
    "san mateo": "US", "oakland": "US", "redwood city": "US", "brooklyn": "US", "miami": "US", "dallas": "US",
    "houston": "US", "philadelphia": "US", "pittsburgh": "US", "salt lake city": "US", "phoenix": "US", "portland": "US",
    "san diego": "US", "detroit": "US", "minneapolis": "US", "nashville": "US", "raleigh": "US", "washington": "US", "tokyo": "JP", "sydney": "AU", "melbourne": "AU", "tel aviv": "IL", "são paulo": "BR", "greece": "GR", "日本": "JP", "uk&i": "GB",
}
_CNAMES = sorted(COUNTRY, key=len, reverse=True)
_CRX = re.compile(r"(?<![\w-])(" + "|".join(re.escape(c) for c in _CNAMES) + r")(?!\w)", re.I)
_ONLY_COUNTRY = {k: v for k, v in COUNTRY.items() if k in (
    "germany", "deutschland", "united kingdom", "uk", "switzerland", "austria", "france", "netherlands", "spain",
    "portugal", "italy", "ireland", "poland", "sweden", "denmark", "norway", "finland", "belgium", "united states",
    "usa", "u.s.", "canada", "india", "japan", "singapore", "australia", "new zealand", "israel", "mexico", "brazil")}

LOC_CUE = re.compile(r"\b(?:location|located|based (?:in|out of)|office|hybrid|on-?site|in-office|standort|arbeitsort|"
                     r"headquarter\w*|hq|relocat\w*|work(?:ing)? from|拠点)\b", re.I)
JOBS_IN = re.compile(r"(?:Find (?:more )?(?:English Speaking )?Jobs in|Jobs in) ([A-Z][\w ]+?) on Arbeitnow", re.I)
REMOTE = re.compile(r"(?:\bfully[- ]remote|100\s?% remote|remote[- ]first|remote position|remote role|work from anywhere|"
                    r"all of our roles are remote|completely remote|remote-only|this (?:role|position) is remote|remote-friendly|#li-remote|"
                    r"remote working|remote within|remote \(|open to remote|can be remote|"
                    r"work(?:ing)? remotely from anywhere|arbeitest (?:flexibel|komplett) (?:von wo|remote))", re.I)

DEGREE = [
    ("phd", re.compile(r"\bph\.?\s?d\b|doctoral degree|doctorate|abgeschlossene promotion", re.I)),
    ("mba", re.compile(r"\bmba\b", re.I)),
    ("master", re.compile(r"\bmaster(?:'s|’s|s)\b|\bmaster (?:degree|in|of)\b|\bmaster\s?/|/\s?master|masterstudium|\bm\.?sc\b|\bm\.?s\.? (?:in|degree)|\bm\.?tech\b|\bm\.?e\.? in\b", re.I)),
    ("bachelor", re.compile(r"\bbachelor'?s?\b|\bbachelor’s\b|\bb\.?sc\b|\bb\.?s\.? (?:in|degree)|\bb\.?tech\b|\bb\.?e\.? in\b|"
                            r"undergraduate degree|university degree|college degree|academic degree|(?:a|an|relevant|"
                            r"technical|completed|four[- ]year|4[- ]year) degree\b|degree in\b|degree or equivalent|"
                            r"studium|hochschulabschluss|diplôme|学士", re.I)),
]
DEG_NOISE = re.compile(r"\b(?:360|high|some|certain|large|great) degree|degrees? of (?:freedom|autonomy|ownership|"
                       r"ambiguity|independence)|tuition|scholarship|stipend", re.I)

FIELD_RX = re.compile(r"\b(?:degree|studium|bachelor'?s?|bachelor’s|master'?s?|master’s|ph\.?d\.?|b\.?sc?|m\.?sc?|bs|ms|"
                      r"b\.?tech|m\.?tech)\s*(?:\([^)]{0,40}\)\s*)?(?:,\s*)?(?:degree\s*)?(?:in|of)\s+(?:a\s+|the\s+)?"
                      r"([^.;:\n]{3,200})", re.I)
RELEVANT = re.compile(r"\b(?:related|relevant|similar|comparable|equivalent|associated|adjacent)\b", re.I)
FIELD_STOP = re.compile(r"\b(?:or equivalent|with|and \d|from|at a|plus|preferred|required|is required|and/or "
                        r"equivalent|and experience|and \w+ years|experience|\(|preferably)\b", re.I)

EQUIV = re.compile(r"or (?:an? )?(?:equivalent|comparable) (?:combination|practical|work|professional|amount|level|"
                   r"industry|relevant|hands-on|\w+ )?(?:of )?(?:education and )?(?:work |practical |professional )?"
                   r"experience|equivalent (?:practical |work |professional |industry )?experience|"
                   r"or equivalent combination|それに相当する実務経験|oder vergleichbare (?:berufserfahrung|qualifikation)",
                   re.I)

AUTH_COUNTRY = re.compile(r"(?:right to work|authori[sz]ed to work|eligible to work|eligibility to work|work authori[sz]ation|"
                          r"work permit|legally (?:able|permitted) to work)\s+(?:full[- ]time\s+)?(?:in|for)\s+(?:the\s+)?"
                          r"([A-Z][\w.]+(?:\s+[A-Z][\w.]+)?)", re.I)
NO_SPONSOR = re.compile(r"(?:unable|not able|cannot|can't|can not|do not|does not|don't|will not|won't|are not|is not|not)\s+"
                        r"(?:to\s+)?(?:be\s+)?(?:able to\s+)?(?:provide|offer|sponsor|support|in a position to sponsor)\w*\s+"
                        r"(?:\w+\s+){0,3}?(?:sponsorship|visas?)|sponsorship (?:is )?not (?:available|provided|offered)|"
                        r"without (?:the need for |requiring )?(?:current or future )?(?:visa |employer )?sponsorship|"
                        r"no (?:visa )?sponsorship", re.I)
YES_SPONSOR = re.compile(r"(?:we|they)\s+(?:can|will|are happy to|do|offer to)\s+sponsor|visa sponsorship (?:is )?"
                         r"(?:available|provided|offered|possible)|sponsorship (?:is )?available|relocation and visa support|"
                         r"happy to sponsor|offer visa sponsorship", re.I)

LANGS = {"german": r"german|deutsch", "french": r"french|français|französisch", "dutch": r"dutch|niederländisch",
         "spanish": r"spanish|español|spanisch", "italian": r"italian|italienisch", "portuguese": r"portuguese",
         "japanese": r"japanese|日本語", "polish": r"polish", "swedish": r"swedish", "danish": r"danish",
         "norwegian": r"norwegian", "finnish": r"finnish", "mandarin": r"mandarin|chinese", "korean": r"korean",
         "arabic": r"arabic", "hindi": r"hindi", "czech": r"czech", "hebrew": r"hebrew", "turkish": r"turkish"}
LANG_CTX = re.compile(r"(?:fluent|fluency|proficien\w+|native|bilingual|business[- ]level|working knowledge|"
                      r"(?:very )?good|excellent|strong|written and spoken|spoken and written|c1|c2|b2|speak|"
                      r"kenntnisse|sprachkenntnisse|auf\s|kommuni\w+|level|command of|skills in|stilsicher)", re.I)
GRAD = re.compile(r"(?:graduat\w*|complete your \w+(?:’s|'s)? degree|degree completion|expected graduation date|"
                  r"class of)[^.\n]{0,60}?((?:19|20)\d\d)(?:[^.\n\d]{0,30}?((?:19|20)\d\d))?", re.I)


def _f(value, span, strict="required"):
    return {"value": value, "strictness": strict, "span": span.strip()}


def _sentence(text, a, b):
    s = max(text.rfind(".", 0, a), text.rfind("\n", 0, a)) + 1
    e = min([x for x in (text.find(".", b), text.find("\n", b)) if x != -1] or [len(text)])
    return text[s:e]


def _strict(sent):
    return "preferred" if PREF.search(sent) else "required"


GENERIC = re.compile(r"undergraduate degree|university degree|college degree|academic degree|(?:a|an|relevant|technical|"
                     r"completed|four[- ]year|4[- ]year) degree\b|degree in\b|degree or equivalent|studium|hochschulabschluss|"
                     r"diplôme|学士", re.I)


def degree(text):
    hits = []
    for level, rx in DEGREE:
        for m in rx.finditer(text):
            hits.append((m.start(), m.end()))
    for a, b in sorted(hits):
        sent = _sentence(text, a, b)
        if DEG_NOISE.search(sent) and not re.search(r"bachelor|master|ph\.?d", sent, re.I):
            continue
        if len(sent) > 400 or re.search(r"\b(?:she|he|they) (?:has|holds)|sie hat|er hat|our (?:team|founders)", sent, re.I):
            continue
        named = [l for l, r in DEGREE if l != "bachelor" and r.search(sent)]
        if DEGREE[3][1].search(sent) and re.search(r"bachelor|b\.?sc|b\.?s\.? |b\.?tech|学士", sent, re.I):
            named.append("bachelor")
        level = min(named) if named else "bachelor"
        return _f([level], sent[:240], _strict(sent))
    return None


ANY_FIELD = re.compile(r"all (?:academic )?backgrounds|any (?:degree|discipline|field of study)|regardless of (?:your )?"
                       r"(?:degree|major|background)", re.I)
REL_ONLY = re.compile(r"\b(?:a|an)\s+(?:relevant|related|technical|quantitative)\s+(?:degree|field|discipline)", re.I)


def degree_field(text):
    m = ANY_FIELD.search(text)
    if m:
        return _f(["any"], m.group(0))
    v = _degree_field(text)
    if v:
        return v
    m = REL_ONLY.search(text)
    if m:
        return _f(["quantitative"] if "quantitative" in m.group(0).lower() else ["relevant"], m.group(0),
                  _strict(_sentence(text, m.start(), m.end())))
    return None


def _degree_field(text):
    for m in FIELD_RX.finditer(text):
        chunk = m.group(1)
        stop = FIELD_STOP.search(chunk)
        tail = chunk[stop.start():] if stop else ""
        body = chunk[:stop.start()] if stop else chunk
        relevant = bool(RELEVANT.search(chunk[:(stop.end() if stop else len(chunk)) + 20]))
        parts = re.split(r",|/|\bor\b|\band\b|&|\bsuch as\b|\be\.g\.", body, flags=re.I)
        out = []
        for p in parts:
            p = re.sub(r"\b(?:a|an|the|field|fields|discipline|disciplines|area|areas|related|relevant|similar|"
                       r"comparable|equivalent|technical|quantitative field|degree|major|subject|e\.g)\b", " ", p, flags=re.I)
            p = re.sub(r"[()\"“”]", " ", p).strip(" -")
            p = " ".join(p.lower().split())
            if 2 < len(p) <= 40 and not re.search(r"\d|experience|years?", p):
                out.append(p)
        if re.search(r"quantitative (?:field|discipline)", chunk, re.I):
            out.append("quantitative")
        if relevant:
            out.append("relevant")
        if out and all(len(x.split()) > 4 for x in out if x != "relevant"):
            continue
        if out and len(out) <= 12:
            sent = _sentence(text, m.start(), m.end())
            return _f(out, m.group(0)[:240], _strict(sent))
    return None


LOC_MUST = re.compile(r"must (?:be|live|reside|currently reside)|required to (?:be|live|reside|work from|relocate)|"
                      r"only (?:consider|accept|hire|open to)|candidates? (?:must|need to|should) be (?:based|located|in)|"
                      r"need to be (?:based|located)|must be able to (?:work|commute) (?:from|in|to)|"
                      r"(?:are|is) (?:already )?located in the country|wohnsitz in|ansässig", re.I)


def location(text, title=""):
    remote = REMOTE.search(text) or REMOTE.search(title)
    m = JOBS_IN.search(text)
    countries, span = [], ""
    if m and m.group(1).strip().lower() in COUNTRY:
        countries, span = [COUNTRY[m.group(1).strip().lower()]], m.group(0)
    if not countries:
        found = [COUNTRY[x.group(1).lower()] for x in _CRX.finditer(title)]
        if found:
            countries, span = list(dict.fromkeys(found)), title
    if not countries:
        for cue in LOC_CUE.finditer(text):
            win = text[max(0, cue.start() - 100):cue.end() + 140]
            if re.search(r"home[- ]office|export control|sanction|notice to applicants|automated employment|equal opportunity", win, re.I):
                continue
            found = [COUNTRY[x.group(1).lower()] for x in _CRX.finditer(win)]
            if found:
                countries, span = list(dict.fromkeys(found))[:3], _sentence(text, cue.start(), cue.end())
                break
    if not countries:
        head = text[:400]
        found = [COUNTRY[x.group(1).lower()] for x in _CRX.finditer(head)]
        if found:
            countries, span = list(dict.fromkeys(found))[:2], head[:160]
    if not countries and not remote:
        return None
    must = LOC_MUST.search(span or "") or (m is not None and bool(countries)) or \
        any(LOC_MUST.search(_sentence(text, x.start(), x.end())) for x in _CRX.finditer(text))
    return _f({"countries": countries, "remote": bool(remote)}, (span or remote.group(0))[:240],
              "required" if must else "preferred")


LEGAL = re.compile(r"legal right to work|right to work in this location|work authori[sz]ation (?:is )?required|"
                   r"(?:u\.?s\.? )?citizenship (?:is )?required|must be (?:a )?(?:u\.?s\.? )?citizen", re.I)


def work_auth(text, loc=None):
    m = AUTH_COUNTRY.search(text)
    if m and re.match(r"this\b", m.group(1), re.I):
        m = None
    no, yes = NO_SPONSOR.search(text), YES_SPONSOR.search(text)
    country = None
    if m:
        name = m.group(1).strip().lower().rstrip(".")
        for k in sorted(_ONLY_COUNTRY, key=len, reverse=True):
            if name.startswith(k):
                country = _ONLY_COUNTRY[k]
                break
        if name in ("the", "us", "u.s", "u.s.") or name.startswith("us ") or name.startswith("united states"):
            country = "US"
    legal = LEGAL.search(text)
    if legal and re.search(r"citizen", legal.group(0), re.I):
        country = "US"
        no = no or legal
    if not (m or no or yes or legal):
        return None
    if country is None and loc:
        country = loc[0]
    sponsor = False if no else True if yes else None
    span = (m or no or yes or legal).group(0)
    return _f({"country": country, "sponsorship": sponsor}, span[:240])


def language(text):
    found, span, strict = [], "", "required"
    for name, rx in LANGS.items():
        for m in re.finditer(r"\b(?:" + rx + r")(?:\w*)", text, re.I):
            sent = _sentence(text, m.start(), m.end())
            if len(sent) > 400 or not LANG_CTX.search(sent):
                continue
            if re.search(r"\b(?:company|office|market|customers?|clients?|speaking jobs|team in|based)\b", sent, re.I) \
                    and not re.search(r"fluen|proficien|kenntnisse|native|c1|c2|b2", sent, re.I):
                continue
            found.append(name)
            if not span:
                span, strict = sent, _strict(sent)
            break
    if not found:
        return None
    if len(found) > 1 and re.search(r"\bor\b|\boder\b", span, re.I):
        return _f({"any": found}, span[:240], strict)
    return _f(found, span[:240], strict)


def grad_window(text):
    m = GRAD.search(text)
    if not m:
        return None
    a = int(m.group(1)); b = int(m.group(2)) if m.group(2) else a
    if not 2020 <= a <= 2032:
        return None
    return _f({"from": min(a, b), "to": max(a, b)}, m.group(0))


def predict(title, text):
    out = v1.predict(title, text)
    F = out["fields"]
    lvl = degree(text)
    if lvl and not F.get("degree_level"):
        F["degree_level"] = lvl
    elif lvl and F.get("degree_level"):
        F["degree_level"]["span"] = lvl["span"]
    F["location"] = location(text, title)
    if not F["location"]:
        del F["location"]
    wa = work_auth(text, (F.get("location") or {}).get("value", {}).get("countries"))
    if wa:
        F["work_authorization"] = wa
    for name, fn in (("degree_field", degree_field),
                     ("language", language), ("graduation_window", grad_window)):
        v = fn(text)
        if v:
            F[name] = v
    e = EQUIV.search(text)
    if e:
        F["equivalent_experience_ok"] = _f(True, e.group(0))
    out["annotator"] = "rules:v2"
    return out
