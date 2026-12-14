#!/usr/bin/env python3
"""Generate assets/shengpeng-song-portfolio.pdf from existing site content.

Cover + short statement/CV (confirmed facts only) + the 12 Selected Works
with title/year/medium/dimensions as currently labelled and
"Price on request". No exhibitions, prices or availability are invented.
Run from the repository root:  python3 tools/generate-portfolio.py
Requires Pillow.
"""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
W, H = 1240, 1754  # A4 at 150 dpi
BG = (251, 250, 247)
INK = (28, 28, 27)
MUTED = (110, 110, 106)
SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def font(path, size):
    return ImageFont.truetype(path, size)


def wrap(draw, text, fnt, width):
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if draw.textlength(trial, font=fnt) <= width:
            line = trial
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


def text_page(title, paragraphs):
    page = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(page)
    y = 180
    for line in wrap(d, title, font(SERIF, 64), W - 240):
        d.text((120, y), line, font=font(SERIF, 64), fill=INK)
        y += 84
    y += 40
    for para in paragraphs:
        for line in wrap(d, para, font(SANS, 34), W - 240):
            d.text((120, y), line, font=font(SANS, 34), fill=(81, 78, 73))
            y += 52
        y += 36
    return page


def work_page(work):
    page = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(page)
    img_path = ROOT / work["images"][0]["path"]
    img = Image.open(img_path).convert("RGB")
    img.thumbnail((W - 240, H - 520))
    page.paste(img, ((W - img.width) // 2, 140))
    y = 140 + img.height + 56
    d.text((120, y), f"{work['title']}, {work['year']}",
           font=font(SERIF, 44), fill=INK)
    y += 68
    d.text((120, y), f"{work['medium']}, {work['dimensions']}",
           font=font(SANS, 32), fill=MUTED)
    y += 50
    d.text((120, y), f"{work['series']} series · Price on request",
           font=font(SANS, 32), fill=MUTED)
    return page


def main():
    catalog = json.loads((ROOT / "assets/artwork-catalog.json").read_text(encoding="utf-8"))
    by_title = {w["title"]: w for w in catalog["artworks"]}
    selected = ["Looking Within I", "The Shared Void III", "A Quiet Presence II",
                "A Quiet Presence I", "Embrace I", "Embrace II", "Field of Rest I",
                "Field of Rest IV", "Field of Rest III", "Among Us I",
                "Stillness IV", "Stillness I"]
    pages = [
        text_page("Shengpeng Song", [
            "Contemporary minimalist portraiture · near Ingolstadt, Germany",
            "Exploring stillness, visual subtraction, and the quiet tension of "
            "inner presence — where silence on the canvas becomes the primary medium.",
            "Selected Works",
            "shengpeng.de · spsong.art@gmail.com",
        ]),
        text_page("About", [
            "Painting as a space between the visible and the inner world.",
            "Education: bachelor's degree in oil painting, Chinese art academy "
            "(classical oil painting and Impressionist technique); master's degree "
            "in art, United Kingdom (abstract and contemporary art).",
            "More than 20 years of painting. Contemporary minimalist portraiture "
            "and subtractive painting in oil, acrylic and mixed media.",
            "Based near Ingolstadt, Germany.",
        ]),
    ]
    pages += [work_page(by_title[t]) for t in selected]
    out = ROOT / "assets/shengpeng-song-portfolio.pdf"
    pages[0].save(out, "PDF", save_all=True, append_images=pages[1:],
                  resolution=150.0)
    print(f"Wrote {out} ({len(pages)} pages, {out.stat().st_size // 1024} KiB)")


if __name__ == "__main__":
    main()
