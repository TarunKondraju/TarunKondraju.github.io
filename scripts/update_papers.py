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


def render_new(papers):
    """Markdown block for records that are NOT already in the curated list."""
    if not papers:
        return ""
    lines = ["## Recent additions (found automatically)", "",
             "These records were found in ORCID, OpenAlex or Zenodo and are not in the curated lists above yet.", ""]
    for p in papers:
        au = p["authors"]
        au_s = ", ".join(au[:12]) + (", et al." if len(au) > 12 else "")
        tag = {"dataset": "[Dataset] ", "software": "[Software] "}.get(p["type"], "")
        head = f"{au_s} ({p['year']}). " if au_s and p["year"] else (f"({p['year']}). " if p["year"] else "")
        venue = f" *{p['venue']}*." if p.get("venue") else ""
        link = f" [{p['doi']}]({p['url']})" if p["doi"] else ""
        code = f" [Code]({p['code']})" if p.get("code") else ""
        lines.append(f"1. {tag}{head}{p['title'].rstrip('.')}.{venue}{link}{code}")
    return "\n".join(lines)


def replace_between(path, name, new):
    start, end = f"<!-- {name}:START -->", f"<!-- {name}:END -->"
    s = path.read_text(encoding="utf-8")
    a, b = s.find(start), s.find(end)
    if a == -1 or b == -1 or b < a:
        sys.exit(f"Marker {name} not found in {path.name}; nothing written.")
    path.write_text(s[:a + len(start)] + "\n" + new + "\n" + s[b:], encoding="utf-8")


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

    # Only list what the hand-curated page does not already contain.
    page = (ROOT / "docs/publications.md").read_text(encoding="utf-8")
    a, b = page.find("<!-- AUTO-PAPERS:START -->"), page.find("<!-- AUTO-PAPERS:END -->")
    curated_text = page[:a] + page[b:] if a != -1 and b != -1 else page
    curated_lines = [squash(x) for x in curated_text.splitlines() if re.match(r"^\d+\.\s", x.strip())]

    def already_listed(title):
        """Same paper if >=80% of the title characters appear in order in one curated line."""
        t = squash(title)
        for line in curated_lines:
            sm = difflib.SequenceMatcher(None, line, t, autojunk=False)
            if t and sum(m.size for m in sm.get_matching_blocks()) >= 0.8 * len(t):
                return True
        return False

    new = [p for p in papers if not already_listed(p["title"])]
    replace_between(ROOT / "docs/publications.md", "AUTO-PAPERS", render_new(new))
    print(f"{len(papers)} records found, {len(new)} not yet in the curated list")


if __name__ == "__main__":
    main()
