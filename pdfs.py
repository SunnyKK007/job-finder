"""PDF cover letters.

Each run writes, for every job with drafts:
  output/cover_letters/<Company>_<Title>.pdf   ready to upload
  output/cover_letters/<Company>_<Title>.txt   the same letter as editable text

To personalise a letter: edit the .txt, then run
  python3 pdfs.py "output/cover_letters/<file>.txt"
and the PDF next to it is rebuilt.

Text format for the .txt: blank lines separate paragraphs, lines starting with "- " are bullets,
the first line starting with "Re:" becomes the bold subject line.
"""
import re
import sys
from datetime import date
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import HRFlowable, ListFlowable, ListItem, Paragraph, SimpleDocTemplate, Spacer

from config import PROFILE

# Personal details live in profile.json (git-ignored); see profile.example.json.
NAME = PROFILE["name"]
TAGLINE = PROFILE["tagline"]
CONTACT = PROFILE["contact"]

# Business-letter layout: one page, 11 pt body, 1-inch margins, left-aligned, no indents.
NAVY, INK, MUTED, RULE = HexColor("#1F2A44"), HexColor("#1C1C1E"), HexColor("#5B5E66"), HexColor("#C9CDD6")
BASE = ParagraphStyle("b", fontName="Helvetica", fontSize=11, leading=15.6, textColor=INK, spaceAfter=10)
NAME_S = ParagraphStyle("n", fontName="Helvetica-Bold", fontSize=21, leading=25, textColor=NAVY, spaceAfter=3)
TAG_S = ParagraphStyle("t", fontName="Helvetica", fontSize=10, leading=13, textColor=INK, spaceAfter=2)
CONTACT_S = ParagraphStyle("c", fontName="Helvetica", fontSize=9.5, leading=12, textColor=MUTED)
BLOCK_S = ParagraphStyle("blk", parent=BASE, spaceAfter=12)
RE_S = ParagraphStyle("re", parent=BASE, fontName="Helvetica-Bold", textColor=NAVY, spaceAfter=12)
BULLET_S = ParagraphStyle("li", parent=BASE, spaceAfter=4)


def safe_name(s):
    return re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_")[:70]


def letter_date(job):
    d = date.today()
    # US style for US-only roles, day-month-year everywhere else.
    return d.strftime("%B %-d, %Y") if job.get("regions") == ["US"] else d.strftime("%-d %B %Y")


def letter_text(job, cover):
    """Full letter text: date, recipient block, subject line, then the letter body."""
    co = job["company"]
    city = re.split(r"[/;|]", job.get("location", ""))[0].strip()
    head = f"{letter_date(job)}\n\nHiring Manager\n{co}" + (f"\n{city}" if city else "")
    return f"{head}\n\nRe: Application for {job['title']}\n\n{cover}"


def render(text, out_pdf, title):
    """Render letter text (format described in the module docstring) to a one-page PDF."""
    story = [Paragraph(NAME, NAME_S), Paragraph(escape(TAGLINE), TAG_S), Paragraph(escape(CONTACT), CONTACT_S),
             Spacer(1, 8), HRFlowable(width="100%", thickness=0.8, color=RULE, spaceAfter=16)]
    blocks = re.split(r"\n\s*\n", text.strip())
    for k, block in enumerate(blocks):
        lines = [l.rstrip() for l in block.splitlines() if l.strip()]
        bullets = [l[2:].strip() for l in lines if l.startswith("- ")]
        plain = [escape(l) for l in lines if not l.startswith("- ")]
        if plain:
            style = RE_S if plain[0].startswith("Re:") else BLOCK_S if k < 2 else BASE
            story.append(Paragraph("<br/>".join(plain), style))
        if bullets:
            story.append(ListFlowable([ListItem(Paragraph(escape(b), BULLET_S), leftIndent=12, value="•") for b in bullets],
                                      bulletType="bullet", start="•", leftIndent=12, bulletFontSize=8))
            story.append(Spacer(1, 4))
    SimpleDocTemplate(str(out_pdf), pagesize=A4, leftMargin=25 * mm, rightMargin=25 * mm, topMargin=22 * mm,
                      bottomMargin=20 * mm, title=title, author=NAME).build(story)


def write_for_job(job, folder):
    """Write the .txt and .pdf for one job; return the PDF path relative to the output folder."""
    folder.mkdir(parents=True, exist_ok=True)
    stem = f"{safe_name(job['company'])}_{safe_name(job['title'])}"
    text = letter_text(job, job["drafts"]["cover"])
    (folder / f"{stem}.txt").write_text(text)
    render(text, folder / f"{stem}.pdf", f"Cover Letter - {NAME} - {job['title']}, {job['company']}")
    return f"{folder.name}/{stem}.pdf"


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    src = Path(sys.argv[1])
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else src.with_suffix(".pdf")
    render(src.read_text(), out, f"Cover Letter - {NAME}")
    print(f"Wrote {out}")
