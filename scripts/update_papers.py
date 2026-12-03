#!/usr/bin/env python3
"""Build docs/publications.md and docs/assets/data/papers.json.

Sources (all public, no keys): OpenAlex and ORCID (by ORCID iD), Zenodo
(by ORCID, by creator name and by listed DOIs), GitHub (listed repos),
plus data/papers_manual.json for items without a DOI.
Records are merged and de-duplicated by DOI. Standard library only.
"""
import json, re, sys, html, difflib, urllib.request, urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / "data/papers_config.json").read_text(encoding="utf-8"))
ORCID = CFG["orcid"]
UA = {"User-Agent": "papers-updater/1.0 (personal website)", "Accept": "application/json"}

TYPE_MAP = {"article": "journal", "journal-article": "journal", "conference-paper": "conference",
            "proceedings-article": "conference", "preprint": "preprint", "dataset": "dataset",
            "software": "software", "book-chapter": "chapter", "book": "book"}
LABEL = {"journal": "Journal paper", "conference": "Conference paper", "preprint": "Preprint",
         "dataset": "Dataset", "software": "Software", "chapter": "Book chapter", "book": "Book",
         "other": "Other"}


def get(url):
    """GET json. A failing source returns None so it cannot wipe the page."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
            return json.load(r)
    except Exception as e:
        print(f"WARN: {url} -> {e}", file=sys.stderr)
        return None


def norm_doi(d):
    d = (d or "").strip().lower()
    return re.sub(r"^(https?://(dx\.)?doi\.org/|doi:)", "", d)


def fmt_author(name):
    """'Given Family' or 'Family, Given' -> 'Family, G. G.'"""
    if "," in name:
        fam, giv = [x.strip() for x in name.split(",", 1)]
    else:
        parts = name.split()
        fam, giv = parts[-1], " ".join(parts[:-1])
    fam = fam[0].upper() + fam[1:] if fam else fam
    ini = " ".join(p[0].upper() + "." for p in re.split(r"[\s\-]+", giv) if p)
    return f"{fam}, {ini}".strip().rstrip(",")


def clean_title(t):
    t = html.unescape(re.sub(r"<[^>]+>", "", t or "")).strip()
    letters = [c for c in t if c.isalpha()]
    if letters and sum(c.isupper() for c in letters) / len(letters) > 0.8:  # SHOUTING TITLES
        t = t.capitalize()
    return t


def from_openalex():
    out, page = [], 1
    while True:
        q = urllib.parse.urlencode({
            "filter": f"author.orcid:https://orcid.org/{ORCID}", "per-page": 100, "page": page,
            "select": "doi,title,publication_year,type,authorships,primary_location"})
        d = get("https://api.openalex.org/works?" + q)
        if not d or not d.get("results"):
            break
        for w in d["results"]:
            src = ((w.get("primary_location") or {}).get("source") or {}).get("display_name") or ""
            out.append({"title": w["title"], "doi": norm_doi(w.get("doi")), "year": w.get("publication_year"),
                        "type": TYPE_MAP.get(w.get("type"), w.get("type") or "other"), "venue": src,
                        "authors": [fmt_author(a["author"]["display_name"]) for a in w.get("authorships", [])]})
        if page * 100 >= d["meta"]["count"]:
            break
        page += 1
    return out


def from_orcid():
    out = []
    d = get(f"https://pub.orcid.org/v3.0/{ORCID}/works")
    for g in (d or {}).get("group", []):
        s = g["work-summary"][0]
        doi = next((norm_doi(e["external-id-value"]) for e in g["external-ids"]["external-id"]
                    if e["external-id-type"] == "doi"), "")
        year = ((s.get("publication-date") or {}).get("year") or {}).get("value")
        out.append({"title": s["title"]["title"]["value"], "doi": doi, "year": int(year) if year else None,
                    "type": TYPE_MAP.get(s.get("type"), s.get("type") or "other"),
                    "venue": (s.get("journal-title") or {}).get("value") or "", "authors": []})
    return out


def from_zenodo():
    hits = []
    for q in (f"creators.orcid:{ORCID}", 'creators.name:"Kondraju"'):
        d = get("https://zenodo.org/api/records?" + urllib.parse.urlencode({"q": q, "size": 25}))
        for h in (d or {}).get("hits", {}).get("hits", []):
            names = [c["name"] for c in h["metadata"].get("creators", [])]
            if q.startswith("creators.orcid") or any(n.startswith(CFG["name_prefix"]) for n in names):
                hits.append(h)
    for doi in CFG.get("extra_zenodo_dois", []):
        h = get("https://zenodo.org/api/records/" + doi.rsplit("zenodo.", 1)[-1])
        if h:
            hits.append(h)
    out, seen = [], set()
    for h in hits:
        # concept DOI = "all versions"; it always resolves to the latest version
        concept = norm_doi(h.get("conceptdoi") or h["doi"])
        if concept in seen:
            continue
        seen.add(concept)
        m = h["metadata"]
        code = next((r["identifier"] for r in m.get("related_identifiers", [])
                     if "github.com" in r.get("identifier", "")), "")
        code = re.sub(r"/tree/.*$", "", code)
        concept = norm_doi(CFG.get("prefer_doi", {}).get(concept, concept))
        rtype = m["resource_type"]["type"]
        out.append({"title": m["title"], "doi": concept, "year": int(m["publication_date"][:4]),
                    "type": rtype if rtype in ("dataset", "software") else TYPE_MAP.get(rtype, "other"),
                    "venue": "Zenodo", "code": code, "authors": [fmt_author(c["name"]) for c in m.get("creators", [])]})
    return out


def merge(recs):
    """Earlier records win; later ones only fill empty fields."""
    papers, by_title = {}, {}
    for rec in recs:
        tkey = re.sub(r"\W+", "", rec["title"].lower())
        key = rec["doi"] or tkey
        cur = papers.get(key) or by_title.get(tkey)
        if cur is None:
            papers[key] = by_title[tkey] = dict(rec)
        else:
            for f, v in rec.items():
                if not cur.get(f) and v:
                    cur[f] = v
    return list(papers.values())


def squash(t):
    """Lowercase letters and digits only, for title matching."""
    return re.sub(r"[^a-z0-9]+", "", html.unescape(t or "").lower())


SECTION_FOR = {"journal": "## Peer-Reviewed Journal Articles",
               "conference": "## Conference Papers and Proceedings",
               "dataset": "## Datasets and Software",
               "software": "## Datasets and Software",
               "preprint": "## Manuscripts"}
MANUSCRIPTS = "## Manuscripts"


def entry_line(p):
    """One numbered reference line in the style of the curated lists."""
    au = p["authors"]
    if len(au) > 12:
        au_s = ", ".join(au[:12]) + ", et al."
    elif len(au) > 1:
        au_s = ", ".join(au[:-1]) + ", & " + au[-1]
    else:
        au_s = ", ".join(au)
    au_s = re.sub(r"\bKondraju, T\.(?: T\.)?", lambda m: f"**{m.group(0)}**", au_s)
    tag = {"dataset": "[Dataset] ", "software": "[Software] "}.get(p["type"], "")
    head = f"{au_s} ({p['year']}). " if au_s and p["year"] else (f"({p['year']}). " if p["year"] else "")
    venue = f" *{p['venue']}*." if p.get("venue") else ""
    link = f" [{p['doi']}]({p['url']})" if p["doi"] else ""
    code = f" [Code]({p['code']})" if p.get("code") else ""
    return f"1. {tag}{head}{p['title'].rstrip('.')}.{venue}{link}{code}"


def section_bounds(lines, heading):
    """(start, end) line indexes of a '## ' section, or None."""
    if heading not in lines:
        return None
    i = lines.index(heading)
    end = next((k for k in range(i + 1, len(lines)) if lines[k].startswith("## ") or lines[k].startswith("---")), len(lines))
    return i, end


def add_entry(lines, p):
    """Insert one record under its section and year heading, creating either if needed."""
    heading = SECTION_FOR[p["type"]]
    bounds = section_bounds(lines, heading)
    if bounds is None:
        pos = lines.index(MANUSCRIPTS) if MANUSCRIPTS in lines else next(
            (k for k in range(len(lines)) if lines[k].startswith("---")), len(lines))
        lines[pos:pos] = [heading, ""]
        bounds = section_bounds(lines, heading)
    i, end = bounds
    text = entry_line(p)
    years = [(k, int(lines[k][4:])) for k in range(i + 1, end) if re.fullmatch(r"### \d{4}", lines[k])]
    if not years and heading == MANUSCRIPTS:        # no year headings here: append at the end of the section
        k = end
        while k > i + 1 and not lines[k - 1].strip():
            k -= 1
        lines[k:k] = ["", text] if lines[k - 1].strip() else [text]
        return
    year = p["year"] or 0
    same = [k for k, y in years if y == year]
    if same:
        k0 = same[0]
        nxt = next((k for k, _ in years if k > k0), end)
        k = nxt
        while k > k0 + 1 and not lines[k - 1].strip():
            k -= 1
        lines[k:k] = [text]
        return
    before = next((k for k, y in years if y < year), None)
    pos = before if before is not None else end
    block = [f"### {year}", "", text, ""]
    if before is None:                              # after the last year block
        while pos > i + 1 and not lines[pos - 1].strip():
            pos -= 1
        block = [""] + block[:-1] + [""]
    lines[pos:pos] = block


def count_entries(lines, heading):
    b = section_bounds(lines, heading)
    if not b:
        return 0
    return sum(1 for k in range(b[0] + 1, b[1]) if re.match(r"^\d+\.\s", lines[k].strip()))


def refresh_counts(page):
    """Update the numbers in the publications stats line and on the home page."""
    lines = page.split("\n")
    j = count_entries(lines, SECTION_FOR["journal"])
    c = count_entries(lines, SECTION_FOR["conference"])
    d = count_entries(lines, SECTION_FOR["dataset"])
    for k, ln in enumerate(lines):
        if "journal articles" in ln and "conference papers" in ln:
            ln = re.sub(r"\*\*\d+\*\* journal articles", f"**{j}** journal articles", ln)
            ln = re.sub(r"\*\*\d+\*\* conference papers", f"**{c}** conference papers", ln)
            if d:
                if "datasets and software" in ln:
                    ln = re.sub(r"\*\*\d+\*\* datasets and software", f"**{d}** datasets and software", ln)
                else:
                    ln = re.sub(r"(conference papers)", r"\1 &nbsp;·&nbsp; " + f"**{d}** datasets and software", ln, count=1)
            lines[k] = ln
            break
    site_path = ROOT / "data/site.json"
    if site_path.exists():
        raw = site_path.read_text(encoding="utf-8")
        total = j + c
        new = re.sub(r'("value":\s*")\d+("\s*,\s*"label":\s*"peer-reviewed papers")', rf"\g<1>{total}\g<2>", raw)
        new = re.sub(r"published \d+ peer-reviewed papers", f"published {total} peer-reviewed papers", new)
        if new != raw:
            site_path.write_text(new, encoding="utf-8")
    return "\n".join(lines), j, c, d


def main():
    manual = json.loads((ROOT / "data/papers_manual.json").read_text(encoding="utf-8"))["items"]
    for m in manual:
        m["doi"] = norm_doi(m.get("doi"))
    fetched = from_zenodo() + from_openalex() + from_orcid()
    if not fetched:
        sys.exit("No data fetched from any source; leaving files unchanged.")
    # Records seen on an earlier run are kept (lowest priority), so a source that is
    # down for one run cannot make a paper disappear. Use exclude_dois to remove one.
    prev = ROOT / "docs/assets/data/papers.json"
    if prev.exists():
        fetched += json.loads(prev.read_text(encoding="utf-8"))
    excl = {norm_doi(d) for d in CFG.get("exclude_dois", [])}
    papers = [p for p in merge(fetched + manual) if p["doi"] not in excl or not p["doi"]]
    for p in papers:
        p["title"] = clean_title(p["title"])
        p["url"] = f"https://doi.org/{p['doi']}" if p["doi"] else p.get("url", "")
        p["year"] = p.get("year") or 0
    papers.sort(key=lambda p: (-p["year"], p["title"].lower()))
    (ROOT / "docs/assets/data").mkdir(parents=True, exist_ok=True)
    (ROOT / "docs/assets/data/papers.json").write_text(
        json.dumps(papers, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # File what the page does not already contain under its year; never overwrite hand-written text.
    page_path = ROOT / "docs/publications.md"
    raw_page = page_path.read_text(encoding="utf-8")
    page = raw_page.replace("\r\n", "\n")
    # Retire the old automatic block (markers and heading) if an earlier run left it.
    page = re.sub(r"<!-- AUTO-PAPERS:START -->.*?<!-- AUTO-PAPERS:END -->\n?", "", page, flags=re.S)
    curated_lines = [squash(x) for x in page.splitlines() if re.match(r"^\d+\.\s", x.strip())]

    def already_listed(title):
        """Same paper if >=80% of the title characters appear in order in one curated line."""
        t = squash(title)
        for line in curated_lines:
            sm = difflib.SequenceMatcher(None, line, t, autojunk=False)
            if t and sum(m.size for m in sm.get_matching_blocks()) >= 0.8 * len(t):
                return True
        return False

    new = [p for p in papers if not already_listed(p["title"])]
    lines = page.split("\n")
    added, skipped = [], []
    for p in sorted(new, key=lambda p: (p["year"], p["title"].lower())):
        if p["type"] in SECTION_FOR:
            add_entry(lines, p)
            added.append(p)
        else:
            skipped.append(p)
    page, j, c, d = refresh_counts("\n".join(lines))
    if page != raw_page.replace("\r\n", "\n"):
        page_path.write_text(page.replace("\n", "\r\n") if "\r\n" in raw_page else page, encoding="utf-8")
    print(f"{len(papers)} records found, {len(added)} added to the page; "
          f"now {j} journal, {c} conference, {d} datasets and software")
    for p in added:
        if p["type"] == "software":
            print(f"NEW SOFTWARE needs a project page and a Products Developed entry: {p['title']} ({p['doi']})")
    for p in skipped:
        print(f"NOT FILED (type {p['type']}): {p['title']} ({p['doi']})")


if __name__ == "__main__":
    main()
