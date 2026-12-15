#!/usr/bin/env python3
"""Generate responsive image variants under assets/opt/ (mirror of source path).

Originals are never modified; they remain for zoom/enlarged views.
For every referenced image wider than a tier, writes
assets/opt/<source path without extension>-<tier>.jpg at JPEG quality 82
(tiers: 800w, 1600w; a tier is skipped when the original is not wider).
Also writes assets/opt-manifest.json and assets/opt-manifest.js mapping each
source path (repo-relative) to {"width": <original px>, "variants": [tiers]}.
The JS manifest lets gallery.js build srcset URLs at runtime.

Run from the repository root:  python3 tools/optimize-images.py
Requires Pillow.
"""
import json
import re
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
TIERS = (800, 1600)
QUALITY = 82


def referenced_images() -> set:
    refs = {"assets/hero.jpg", "assets/studio-wide.jpg"}
    catalog = json.loads((ROOT / "assets/artwork-catalog.json").read_text(encoding="utf-8"))
    refs |= {img["path"] for work in catalog["artworks"] for img in work["images"]}
    series_js = (ROOT / "assets/series-data.js").read_text(encoding="utf-8")
    series = json.loads(series_js.removeprefix("window.seriesData=").rstrip().rstrip(";"))
    for group in series:
        for work in group["works"]:
            refs |= {f"series/{work['folder']}/{name}" for name in work["images"]}
    gallery_js = (ROOT / "assets/gallery.js").read_text(encoding="utf-8")
    match = re.match(r"const works=(\[.*?\]);const workTitles", gallery_js, re.S)
    if match:
        refs |= {f"selected-works/{name}" for arr in json.loads(match.group(1)) for name in arr}
    return refs


def variant_path(source_rel: str, tier: int) -> Path:
    stem = source_rel.rsplit(".", 1)[0]
    return ROOT / "assets" / "opt" / f"{stem}-{tier}.jpg"


def main() -> int:
    manifest = {}
    made = skipped = 0
    for rel in sorted(referenced_images()):
        source = ROOT / rel
        if not source.exists():
            print(f"missing source: {rel}")
            continue
        with Image.open(source) as image:
            image = ImageOps.exif_transpose(image)
            width, height = image.size
            variants = []
            for tier in TIERS:
                if width <= tier:
                    continue
                variants.append(tier)
                out = variant_path(rel, tier)
                if out.exists() and out.stat().st_mtime >= source.stat().st_mtime:
                    skipped += 1
                    continue
                out.parent.mkdir(parents=True, exist_ok=True)
                resized = image.resize(
                    (tier, max(1, round(height * tier / width))), Image.LANCZOS)
                resized.convert("RGB").save(
                    out, "JPEG", quality=QUALITY, optimize=True, progressive=True)
                made += 1
        manifest[rel] = {"width": width, "variants": variants}
    (ROOT / "assets/opt-manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
        encoding="utf-8")
    (ROOT / "assets/opt-manifest.js").write_text(
        "window.optImages=" + json.dumps(manifest, ensure_ascii=False, sort_keys=True) + ";\n",
        encoding="utf-8")
    print(f"{len(manifest)} sources, {made} variants written, {skipped} up to date")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
