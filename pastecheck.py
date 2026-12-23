"""Check a job message pasted from WhatsApp, Telegram or email. Deterministic rules only: every flag quotes the line that
triggered it, and nothing here is a learned model (Decision 2: a model only if 150 real scam and 150 real genuine messages exist).

    python3 pastecheck.py message.txt
"""
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

FEE = r"(registration|security|training|processing|verification|joining|refundable|document|onboarding|kit|laptop)\s*(fee|fees|charge|charges|deposit|amount)|pay\s*(rs\.?|inr|₹)\s*\d|deposit of|₹\s*\d+[^.\n]{0,40}(fee|deposit|pay)"
PERSONAL_MAIL = r"[\w.+-]+@(gmail|yahoo|outlook|hotmail|rediffmail|ymail|proton(mail)?)\.(com|in|me)"
SHORTENER = ("bit.ly", "tinyurl.com", "t.co", "rb.gy", "cutt.ly", "is.gd", "shorturl.at", "goo.gl", "forms.gle", "t.me", "wa.me")
URGENCY = r"\b(urgent(ly)?|immediate joining|today only|limited seats|last date today|hurry|within 24 hours|spot offer)\b"
NO_INTERVIEW = r"\b(no interview|without interview|direct (joining|selection|offer)|100% (job|placement) guarantee(d)?|guaranteed (job|placement))\b"
TOO_GOOD = r"(\d{2,3})\s*(k|,000)\s*(per|/)\s*(week|day)|earn\s*(rs\.?|₹)?\s*\d{4,}\s*(per|/|a)\s*day|work from home[^.\n]{0,40}(\d{2,3})\s*k"
TASK_SCAM = r"\b(like (videos|posts)|rate (hotels|products)|youtube (likes|subscribe)|prepaid task|telegram task|recharge to unlock)\b"
CHAT_ONLY = r"\b(whats ?app|telegram)\b[^.\n]{0,40}\b(only|hr|contact|message|ping|dm)\b"


def lines(text):
    return [l.strip() for l in re.split(r"[\n\r]+|(?<=[.!?])\s+", text) if l.strip()]


def find(pattern, text):
    for l in lines(text):
        if re.search(pattern, l, re.I):
            return l[:200]
    return None


def check(text, official_domains=None):
    """[(severity, flag, quoted line)]. severity: high | medium. official_domains: known careers domains for the company named."""
    flags = []
    add = lambda sev, name, q: q and flags.append((sev, name, q))
    add("high", "Asks the candidate to pay a fee or deposit", find(FEE, text))
    add("high", "Task or 'like and earn' scheme", find(TASK_SCAM, text))
    add("high", "Promises a job without an interview", find(NO_INTERVIEW, text))
    add("medium", "Uses a personal email address", find(PERSONAL_MAIL, text))
    add("medium", "Contact only through WhatsApp or Telegram", find(CHAT_ONLY, text))
    add("medium", "Pressure to act immediately", find(URGENCY, text))
    add("medium", "Pay that looks too good for the work", find(TOO_GOOD, text))
    urls = re.findall(r"https?://[^\s)>\]]+|(?:www\.)[^\s)>\]]+", text)
    for u in urls:
        host = (urlparse(u if u.startswith("http") else "http://" + u).hostname or "").lower()
        if any(host == s or host.endswith("." + s) for s in SHORTENER):
            flags.append(("medium", "Link hides its real destination", u))
        elif official_domains and not any(host == d or host.endswith("." + d) for d in official_domains):
            flags.append(("high", f"Link is not on the company's official domain ({', '.join(official_domains)})", u))
    return flags


def verdict(flags):
    high = sum(1 for s, _, _ in flags if s == "high")
    med = sum(1 for s, _, _ in flags if s == "medium")
    if high:
        return "Likely scam: do not pay or share documents"
    if med >= 2:
        return "Suspicious: verify on the company's official careers site"
    if med == 1:
        return "One warning sign: verify before applying"
    return "No warning signs found (this does not prove the job is real)"


if __name__ == "__main__":
    arg = " ".join(sys.argv[1:])
    if not arg:
        text = sys.stdin.read()
    elif len(sys.argv) == 2 and Path(arg).is_file():
        text = Path(arg).read_text()
    else:
        text = arg
    fl = check(text)
    print(verdict(fl))
    for sev, name, q in fl:
        print(f"  [{sev}] {name}: \"{q}\"")
