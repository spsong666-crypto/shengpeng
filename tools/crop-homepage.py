#!/usr/bin/env python3
"""Crop the white wall out of homepage artwork photos; keep only the canvas.

For each source below, writes the full-resolution crop to
assets/crop/<source path> plus responsive variants
assets/crop/<stem>-800.jpg / -1600.jpg (tier skipped when the crop is not
wider). Originals are never modified; work pages and the lightbox keep
using them. index.html and de/index.html reference the crop variants,
except Field of Rest IV: its homepage card uses the full-frame
selected-works/8_3_detail_1.jpg optimized variants instead (artist's
choice, 2026-12-14); the crop below still serves gallery/series cards.

Crop boxes (left, top, right, bottom) were detected from the wall mask
(light, low-saturation pixels) and inset a few px to drop the canvas
side/shadow line, then QA'd visually per image (2026-12-14).

Run from the repository root:  python3 tools/crop-homepage.py
Requires Pillow.
"""
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
TIERS = (800, 1600)
QUALITY = 88

CROPS = {
    "selected-works/2_2.jpg": (159, 154, 1867, 1369),          # The Shared Void III
    "series/A Quiet Presence_01/a_quiet_presence_01_1.jpg": (323, 382, 1180, 1582),
    "selected-works/5_2_restored.jpg": (622, 669, 3364, 3402),  # Embrace I
    "series/Embrace_02/embrace_02_1.jpg": (310, 339, 1173, 1191),
    "series/Field of Rest_01/field_of_rest_01_1.jpg": (427, 419, 1612, 1603),
    "series/Field of Rest_04/field_of_rest_04_1.jpg": (496, 484, 1539, 1530),
    "series/Field of Rest_03/field_of_rest_03_1.jpg": (473, 491, 1504, 1526),
    "selected-works/10_2.jpg": (262, 227, 1749, 1290),          # Among Us I
    "series/Stillness_04/stillness_04_1.jpg": (353, 470, 1140, 1565),
    "selected-works/12_2.jpg": (222, 278, 1268, 1743),          # Stillness I
}


def main() -> int:
    for rel, box in sorted(CROPS.items()):
        source = ROOT / rel
        out = ROOT / "assets" / "crop" / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        with Image.open(source) as image:
            crop = ImageOps.exif_transpose(image).crop(box).convert("RGB")
        crop.save(out, "JPEG", quality=92, optimize=True, progressive=True)
        width, height = crop.size
        made = [f"{width}x{height}"]
        for tier in TIERS:
            if width <= tier:
                continue
            variant = out.with_name(f"{out.stem}-{tier}.jpg")
            crop.resize((tier, max(1, round(height * tier / width))),
                        Image.LANCZOS).save(
                variant, "JPEG", quality=QUALITY, optimize=True, progressive=True)
            made.append(f"{tier}w")
        print(rel, box, "->", ", ".join(made))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
