#!/usr/bin/env python3
"""Generate assets/shengpeng-song-portfolio.pdf from existing site content.

Cover + biography + CV (artist-confirmed, mirrors about.html) + the 12
Selected Works with title/year/medium/dimensions as currently labelled
and "Price on request". No prices or availability are invented.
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


def cv_page(groups):
    page = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(page)
    y = 140
    d.text((120, y), "CV", font=font(SERIF, 64), fill=INK)
    y += 118
    for heading, entries in groups:
        d.text((120, y), heading.upper(), font=font(SANS, 25), fill=MUTED)
        y += 46
        for year, entry in entries:
            d.text((120, y), year, font=font(SANS, 27), fill=MUTED)
            lines = wrap(d, entry, font(SANS, 27), W - 120 - 300)
            for line in lines:
                d.text((300, y), line, font=font(SANS, 27), fill=(81, 78, 73))
                y += 38
            y += 10
        y += 24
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
    selected = ["Field of Rest I", "Field of Rest IV", "Field of Rest III",
                "A Quiet Presence II", "Embrace I", "Embrace II",
                "A Quiet Presence I", "Stillness IV", "Stillness I",
                "The Shared Void III", "Among Us I", "Looking Within I"]
    pages = [
        text_page("Shengpeng Song", [
            "Contemporary painting · Germany",
            "Exploring stillness, visual subtraction and the quiet tension of "
            "inner presence — where silence on the canvas becomes the primary medium.",
            "Selected Works",
            "shengpeng.de · spsong.art@gmail.com",
        ]),
        text_page("About", [
            "Painting as a space between the visible and the inner world.",
            "Shengpeng Song is a Chinese artist based in Germany, working "
            "primarily in painting. He studied Media and Animation at the "
            "China Academy of Art in Hangzhou, followed by an MA in Oil "
            "Painting at the China Academy of Oil Painting in Beijing and "
            "postgraduate studies in Creative Arts at the University for "
            "the Creative Arts in the United Kingdom.",
            "His work has been shown in China, the United Kingdom and "
            "Germany, including a solo exhibition in Margate and residencies "
            "at the University for the Creative Arts and Alte Schule "
            "Hohenstein.",
        ]),
        text_page("Artist Statement", [
            "Painting as a space between the visible and the inner world.",
            "For many years I painted faces. A head held still against an "
            "empty ground seemed enough: everything I wanted to say about "
            "a person could gather there. The figure is still where my "
            "work begins, but it no longer stays alone. Recent paintings "
            "open into wider, more narrative spaces \u2014 figures meeting, "
            "waiting, turning away \u2014 where what passes between people "
            "matters as much as the people themselves.",
            "I work by subtraction. A painting begins in acrylic and is "
            "finished with oil glazes; between the two, I cover, scrape "
            "back and repaint. Passages that feel restless or contrived "
            "are painted out, sometimes whole areas of colour. What "
            "remains is built from low-saturation tonal blocks and oblique "
            "light, on a surface that stays quiet from a distance and "
            "shows its texture only up close.",
            "Behind this way of working is a long attention to Buddhist "
            "thought \u2014 impermanence, emptiness, loving-kindness, and "
            "the practice of looking inward. I do not illustrate these "
            "ideas, and a painting should not preach. If the work does "
            "anything, I hope it offers a place where the mind can settle "
            "for a moment, and leaves the viewer slightly more at ease "
            "than it found them.",
        ]),
        cv_page([
            ("Education", [
                ("2014–2015", "MA in Creative Arts, University for the Creative Arts (UCA), Canterbury, United Kingdom"),
                ("2013–2014", "Diploma in Art & Design, University for the Creative Arts (UCA), Farnham, United Kingdom"),
                ("2011–2012", "MA in Oil Painting, China Academy of Oil Painting, Beijing, China"),
                ("2007–2011", "BA in Media & Animation (Major in Online Game Art & Design), China Academy of Art, Hangzhou, China"),
            ]),
            ("Solo Exhibitions", [
                ("2015", "Power of Opportunity — solo exhibition (first solo exhibition), Margate, United Kingdom"),
            ]),
            ("Group Exhibitions", [
                ("2022", "Rafi Meunz & Shengpeng Song — two-person exhibition, Kulturbahnhof Hersbruck, Bavaria, Germany"),
                ("2017", "International Young Artists Exhibition, Kunstmuseum Hersbruck, Bavaria, Germany"),
                ("2015", "Spaces in Between, University for the Creative Arts, Folkestone, United Kingdom"),
                ("2013", "Seminar Presentation Exhibition, China Academy of Oil Painting, Beijing, China"),
                ("2009", "Stars of the Century, China Academy of Art, Hangzhou, China"),
            ]),
            ("Residencies", [
                ("2016", "Artist residency, Alte Schule Hohenstein, Hohenstein, Kirchensittenbach, Germany"),
                ("2015", "Artist residency, University for the Creative Arts, Canterbury, United Kingdom"),
            ]),
            ("Awards", [
                ("2012", "Aowen Award, China Academy of Oil Painting, Beijing, China"),
            ]),
        ]),
    ]
    pages += [work_page(by_title[t]) for t in selected]
    out = ROOT / "assets/shengpeng-song-portfolio.pdf"
    pages[0].save(out, "PDF", save_all=True, append_images=pages[1:],
                  resolution=150.0)
    print(f"Wrote {out} ({len(pages)} pages, {out.stat().st_size // 1024} KiB)")


if __name__ == "__main__":
    main()
