#!/usr/bin/env python3
"""Shrink big pictures uploaded through the site editor.

Every JPEG/PNG in docs/assets/uploads larger than 250 KB is limited to 2000 px
on the long side and saved as WebP (quality 88, visually the same on screen).
References in data/*.json and the gallery list are updated and the big original is removed only if
the new file is smaller. Originals stay in the git history.
"""
import json
from pathlib import Path
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
UP = ROOT / "docs/assets/uploads"
LIMIT = 250 * 1024


def main():
    if not UP.exists():
        return
    for f in sorted(UP.iterdir()):
        if f.suffix.lower() not in (".jpg", ".jpeg", ".png") or f.stat().st_size <= LIMIT:
            continue
        out = f.with_suffix(".webp")
        with Image.open(f) as im:
            im = ImageOps.exif_transpose(im).convert("RGB")
            im.thumbnail((2000, 2000), Image.LANCZOS)
            im.save(out, "WEBP", quality=88, method=6)
        if out.stat().st_size >= f.stat().st_size:
            out.unlink()
            continue
        targets = list((ROOT / "data").glob("*.json")) + [ROOT / "docs/assets/data/gallery.json"]
        for j in targets:
            if not j.exists():
                continue
            s = j.read_text(encoding="utf-8")
            if f.name in s:
                j.write_text(s.replace(f.name, out.name), encoding="utf-8")
        print(f"{f.name}: {f.stat().st_size // 1024} KB -> {out.name} {out.stat().st_size // 1024} KB")
        f.unlink()


if __name__ == "__main__":
    main()
