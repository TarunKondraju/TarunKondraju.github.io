#!/usr/bin/env python3
"""Build the editable parts of the home page and the News page.

Reads data/site.json (hero, impact numbers, About text), data/news.json and
ORCID distinctions. Writes docs/news.md and rewrites ONLY the blocks between
the HERO / IMPACT / NEWS / ABOUT marker comments in docs/index.md.
Everything else on the page (gallery, projects, timeline ...) is never touched.
Standard library only.
"""
import json, re, sys, html, datetime, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / "data/papers_config.json").read_text(encoding="utf-8"))
ORCID = CFG["orcid"]


def get(url):
    try:
        req = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "site-updater/1.0"})
        with urllib.request.urlopen(req, timeout=40) as r:
            return json.load(r)
    except Exception as e:
        print(f"WARN: {url} -> {e}", file=sys.stderr)
        return None


def esc(t):
    return html.escape(t or "", quote=True)


def rich(t):
    """Escape, then allow **bold** and *italic*."""
    t = esc(t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    return re.sub(r"\*(.+?)\*", r"<em>\1</em>", t)


def rel(path):
    """Site-relative image path whether the CMS saved a leading slash or not."""
    return path if path.startswith("http") else (path or "").lstrip("/")


def parse_date(s):
    for fmt in ("%Y-%m-%d", "%Y-%m", "%Y"):
        try:
            return datetime.datetime.strptime(s, fmt).date(), fmt
        except ValueError:
            pass
    raise SystemExit(f"Bad date {s!r}: use YYYY-MM-DD")


def nice_date(s):
    d, fmt = parse_date(s)
    return {"%Y-%m-%d": f"{d.day} {d:%b %Y}", "%Y-%m": f"{d:%b %Y}", "%Y": f"{d.year}"}[fmt]


def from_orcid():
    out = []
    d = get(f"https://pub.orcid.org/v3.0/{ORCID}/distinctions")
    for g in (d or {}).get("affiliation-group", []):
        for s in g.get("summaries", []):
            s = s.get("distinction-summary", {})
            sd = s.get("start-date") or {}
            y = (sd.get("year") or {}).get("value")
            if not y:
                continue
            date = "-".join(x for x in (y, (sd.get("month") or {}).get("value"), (sd.get("day") or {}).get("value")) if x)
            title = s.get("role-title") or s.get("department-name") or "Award"
            org = (s.get("organization") or {}).get("name", "")
            out.append({"date": date, "title": title + (f", {org}" if org else ""), "text": "",
                        "image": "", "link": f"https://orcid.org/{ORCID}"})
    return out


def load_news():
    items = list(json.loads((ROOT / "data/news.json").read_text(encoding="utf-8"))["items"])
    seen = {re.sub(r"\W+", "", i["title"].lower()) for i in items}
    for o in from_orcid():
        k = re.sub(r"\W+", "", o["title"].lower())
        if k not in seen:
            items.append(o)
            seen.add(k)
    items.sort(key=lambda i: parse_date(i["date"])[0], reverse=True)
    return items


def card(i, up=""):
    """up = '../' on pages one folder deep (/news/)."""
    img = ""
    if i.get("image"):
        src = i["image"] if i["image"].startswith("http") else up + rel(i["image"])
        img = f'<img src="{esc(src)}" alt="" loading="lazy">'
    title = esc(i["title"])
    if i.get("link"):
        title = f'<a href="{esc(i["link"])}" target="_blank" rel="noopener">{title}</a>'
    text = f'<p>{esc(i["text"])}</p>' if i.get("text") else ""
    return (f'<div class="news-item">{img}<div class="news-body"><span class="news-date">{nice_date(i["date"])}</span>'
            f'<strong>{title}</strong>{text}</div></div>')


def replace_between(path, name, new):
    start, end = f"<!-- {name}:START -->", f"<!-- {name}:END -->"
    s = path.read_text(encoding="utf-8")
    a, b = s.find(start), s.find(end)
    if a == -1 or b == -1 or b < a:
        sys.exit(f"Marker {name} not found in {path.name}; nothing written.")
    path.write_text(s[:a + len(start)] + "\n" + new + "\n" + s[b:], encoding="utf-8")


def blocks(site):
    name = esc(site["hero_name"])
    hero = "\n".join([
        '<div class="hero-banner">',
        f'  <img src="{esc(rel(site["profile_picture"]))}" class="hero-profile-pic" alt="{name}">',
        f'  <h1>{name}</h1>',
        f'  <h2>{esc(site["hero_subtitle"])}</h2>',
        f'  <p class="hero-pitch">{esc(site["hero_pitch"])}</p>',
        '  <div class="hero-buttons">',
        '    <a class="md-button" href="projects/">Projects</a>',
        '    <a class="md-button" href="publications/">Publications</a>',
        f'    <a class="md-button" href="{esc(site.get("scholar_url", ""))}">Google Scholar</a>',
        '    <a class="md-button" href="news/">News and Activities</a>',
        '    <a class="md-button" href="contact/">Contact</a>',
        '  </div>',
        '</div>'])
    impact = "\n".join(
        ['<div class="impact-row">'] +
        [f'  <div class="impact"><strong>{esc(i["value"])}</strong><span>{esc(i["label"])}</span></div>'
         for i in site["impact"]] + ['</div>'])
    paras = "\n\n".join(f"    <p>{rich(p.strip())}</p>" for p in site["about_text"].split("\n\n") if p.strip())
    about = "\n".join([
        '<div class="about-section">', '', '  <div class="about-text">', paras, '  </div>', '',
        '  <div class="about-image">',
        f'    <img src="{esc(rel(site["about_image"]))}" alt="{esc(site.get("about_image_alt", "Field work"))}">',
        '  </div>', '', '</div>'])
    return hero, impact, about


def main():
    site = json.loads((ROOT / "data/site.json").read_text(encoding="utf-8"))
    news = load_news()
    (ROOT / "docs/news.md").write_text(
        "# News and Activities\n\n" + "\n".join(card(i, "../") for i in news) + "\n", encoding="utf-8")

    home = ROOT / "docs/index.md"
    hero, impact, about = blocks(site)
    latest = ("## Latest News and Activities\n\n" + "\n".join(card(i) for i in news[:3]) +
              '\n\n<p><a href="news/">All news and activities &rarr;</a></p>')
    replace_between(home, "HERO", hero)
    replace_between(home, "IMPACT", impact)
    replace_between(home, "NEWS", latest)
    replace_between(home, "ABOUT", about)
    print(f"{len(news)} news items; home page blocks updated")


if __name__ == "__main__":
    main()
