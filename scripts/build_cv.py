#!/usr/bin/env python3
"""Build docs/assets/TarunKondraju-CV.pdf from the site's own content.

Reads: data/cv_extra.md (profile, interests, projects), docs/experience.md
(education, work, skills, products), docs/contact.md (contact) and
docs/assets/data/papers.json (publications; run update_papers.py first).
Needs: reportlab (pip install reportlab).
"""
import json, re, html
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, ListFlowable, ListItem, HRFlowable

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "private/TarunKondraju-CV.pdf"   # private: never published on the site
OUT.parent.mkdir(exist_ok=True)
F, FB, FI = "Times-Roman", "Times-Bold", "Times-Italic"

body = ParagraphStyle("b", fontName=F, fontSize=11, leading=15, alignment=TA_JUSTIFY, spaceAfter=3)
h1 = ParagraphStyle("h1", fontName=FB, fontSize=18, leading=22, alignment=TA_CENTER, spaceAfter=2)
ctr = ParagraphStyle("c", parent=body, alignment=TA_CENTER, fontSize=10.5, leading=14, spaceAfter=0)
h2 = ParagraphStyle("h2", fontName=FB, fontSize=13, leading=16, spaceBefore=10, spaceAfter=3, textColor="#1a237e", keepWithNext=1)
pub = ParagraphStyle("p", parent=body, leftIndent=0, spaceAfter=4)


def inline(t):
    """Markdown bold/italic/links -> reportlab markup."""
    t = html.escape(t)
    t = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2" color="#1a237e">\1</a>', t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"\*(.+?)\*", r"<i>\1</i>", t)
    return t


def sections(md):
    """Split markdown into {heading: [lines]} on '## '."""
    out, cur = {}, None
    for line in md.splitlines():
        if line.startswith("## "):
            cur = line[3:].strip()
            out[cur] = []
        elif cur is not None:
            out[cur].append(line)
    return out


def flow(lines):
    """Paragraphs and bullet lists from simple markdown lines."""
    items, bullets = [], []

    def flush():
        nonlocal bullets
        if bullets:
            items.append(ListFlowable([ListItem(Paragraph(inline(b), body), leftIndent=14) for b in bullets],
                                      bulletType="bullet", start="•", leftIndent=14, bulletFontSize=9))
            bullets = []

    for ln in lines:
        s = ln.strip()
        if re.match(r"^\*\s+", ln) or re.match(r"^\s+\*\s+", ln):
            bullets.append(re.sub(r"^\s*\*\s+", "", ln))
        elif s:
            flush()
            items.append(Paragraph(inline(s), body))
    flush()
    return items


def pub_line(p):
    au = p.get("authors") or []
    au_s = ", ".join(au[:12]) + (", et al." if len(au) > 12 else "")
    parts = [x for x in (au_s, f"({p['year']})" if p["year"] else "", p["title"] + ".") if x]
    s = " ".join(parts)
    if p.get("venue"):
        s += f" <i>{html.escape(p['venue'])}</i>."
    if p.get("doi"):
        s += f' <a href="https://doi.org/{p["doi"]}" color="#1a237e">https://doi.org/{p["doi"]}</a>'
    return s


def main():
    exp = sections((ROOT / "docs/experience.md").read_text(encoding="utf-8"))
    pubs_md = (ROOT / "docs/publications.md").read_text(encoding="utf-8").replace("\r\n", "\n")

    story = [Paragraph("Dr. Tarun Teja Kondraju", h1),
             Paragraph("Geospatial Scientist | UAV &amp; Remote Sensing | Ph.D. in Spatial Informatics", ctr),
             Paragraph("Email: tarun.kondraju@gmail.com | Phone: +917780467870, +919160476477 | Hyderabad, Telangana, India", ctr),
             Paragraph('ORCID: <a href="https://orcid.org/0000-0001-7999-7592" color="#1a237e">0000-0001-7999-7592</a> | '
                       '<a href="https://github.com/TarunKondraju" color="#1a237e">GitHub</a> | '
                       '<a href="https://tarunkondraju.github.io" color="#1a237e">tarunkondraju.github.io</a>', ctr),
             Spacer(1, 4), HRFlowable(width="100%", thickness=0.8, color="#1a237e")]

    def add(title, lines):
        story.append(Paragraph(title, h2))
        story.extend(flow(lines))

    site = json.loads((ROOT / "data/site.json").read_text(encoding="utf-8"))
    add("Profile", site["about_text"].split("\n\n"))
    priv = ROOT / "private/cv_education.md"      # optional: full Education text (with GPA) for the CV only
    if priv.exists():
        exp["Education"] = priv.read_text(encoding="utf-8").splitlines()
    for title, lines in exp.items():          # every section of docs/experience.md, in order
        add(title, lines)

    # Publications: the curated page (book, journals, conferences, manuscripts,
    # plus the automatic "Recent additions"), read straight from docs/publications.md.
    story.append(Paragraph("Publications", h2))
    start = pubs_md.find("## Book")
    end = pubs_md.rfind("\n---")
    sub = ParagraphStyle("sub", fontName=FB, fontSize=11.5, leading=15, spaceBefore=6, spaceAfter=2)
    yr = ParagraphStyle("yr", parent=body, fontName=FB, spaceBefore=3, spaceAfter=1, keepWithNext=1)
    for ln in pubs_md[start:end].splitlines():
        s = ln.strip()
        if not s or s.startswith("<!--"):
            continue
        if s.startswith("### "):
            story.append(Paragraph(html.escape(s[4:]), yr))
        elif s.startswith("## "):
            story.append(Paragraph(html.escape(s[3:]), sub))
        elif re.match(r"^\d+\.\s", s):
            story.append(Paragraph(inline(re.sub(r"^\d+\.\s+", "", s)), pub))
        else:
            story.append(Paragraph(inline(s), ParagraphStyle("note", parent=body, fontSize=9.5)))

    def footer(c, d):
        c.setFont(F, 8.5)
        c.drawCentredString(A4[0] / 2, 10 * mm, f"Tarun Teja Kondraju | CV | page {d.page}")

    SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=18 * mm,
                      bottomMargin=18 * mm, title="Curriculum Vitae - Tarun Teja Kondraju",
                      author="Tarun Teja Kondraju", invariant=1).build(story, onFirstPage=footer, onLaterPages=footer)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
