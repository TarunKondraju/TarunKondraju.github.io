#!/usr/bin/env python3
"""Shrink photos for the website without visible quality loss.

Usage: python scripts/optimize_images.py SOURCE_FILE_OR_FOLDER DEST_FOLDER
Photos are limited to 2000 px on the long side, rotated as the camera
intended, and saved as WebP at quality 88 (visually the same as the
original on screen). The original files are never changed.
"""
import sys
from pathlib import Path
from PIL import Image, ImageOps

MAX_SIDE, QUALITY = 2000, 88


def optimize(src: Path, dest_dir: Path) -> Path:
    dest_dir.mkdir(parents=True, exist_ok=True)
    out = dest_dir / (src.stem + ".webp")
    with Image.open(src) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
        im.thumbnail((MAX_SIDE, MAX_SIDE), Image.LANCZOS)
        im.save(out, "WEBP", quality=QUALITY, method=6)
    return out


if __name__ == "__main__":
    src, dest = Path(sys.argv[1]), Path(sys.argv[2])
    files = [src] if src.is_file() else sorted(p for p in src.iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"))
    for f in files:
        o = optimize(f, dest)
        print(f"{f.name}: {f.stat().st_size // 1024} KB -> {o.stat().st_size // 1024} KB")
