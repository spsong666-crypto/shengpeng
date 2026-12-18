#!/usr/bin/env python3
"""Generate shareable artwork pages, sitemap.xml and robots.txt.

Source of truth: assets/artwork-catalog.json (title, series, year, medium,
dimensions as currently labelled, images with view types).
Output: works/<slug>.html for every artwork, plus sitemap.xml / robots.txt.
Also injects static artwork cards into gallery.html (Selected) and archive.html and
each gallery/series/<slug>/index.html, so listings are present without JS;
gallery.js / series-detail.js then only handle filtering and the modal.
Card data comes from assets/gallery.js (selected works) and
assets/series-data.js (archive/series), the same data the modal uses.
Responsive variants come from assets/opt-manifest.json
(tools/optimize-images.py); originals stay for zoom.

Run from the repository root:  python3 tools/generate-work-pages.py
Re-run after editing the catalog. Slugs are derived from titles and checked
for collisions; existing slugs therefore stay stable as long as titles do.
No prices, availability or other facts are invented: every work page shows
"Price on request" and a prefilled enquiry email.
"""
import html
import json
import re
import sys
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://shengpeng.de"
EMAIL = "spsong.art@gmail.com"
CSS_V = "25"


def slugify(title: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return slug


def esc(text) -> str:
    return html.escape(str(text), quote=True)


def url_path(rel: str) -> str:
    return "/".join(quote(part) for part in rel.split("/"))


OPT_MANIFEST = {}
_manifest_file = ROOT / "assets/opt-manifest.json"
if _manifest_file.exists():
    OPT_MANIFEST = json.loads(_manifest_file.read_text(encoding="utf-8"))

# Wall-free crops (tools/crop-gallery.py): cards and the Front view on
# work pages use the painting-only crop (artist, 2026-12-18: no floor,
# wall, wood, cloth or paper edges on the front image, same as the card).
# Side/detail/alternate views keep the originals for scale and texture.
# Installations and Self-Portraits keep their context front image.
FRONT_CROP_EXCEPTIONS = {
    "Landscape – Blue 1", "Landscape – Blue 2",
    "Landscape – Chinese 1", "Landscape – Chinese 2",
    "Landscape – Abandon 5", "Self-Portraits",
}
CROP_MANIFEST = {}
_crop_manifest_file = ROOT / "assets/crop-manifest.json"
if _crop_manifest_file.exists():
    CROP_MANIFEST = json.loads(_crop_manifest_file.read_text(encoding="utf-8"))

CARD_SIZES = "(max-width: 599px) calc(100vw - 48px), (max-width: 899px) 45vw, 320px"

# Gallery (Works) card cover overrides by artwork title: the artist found
# the background beside the head in Field of Rest IV's cropped front photo
# unclean, so its Selected, Archive and series-page cards use the full-frame
# detail image instead (same as the homepage card). Detail views/modal
# order are unaffected.
GALLERY_CARD_COVER_OVERRIDES = {
    "Field of Rest IV": "selected-works/8_3_detail_1.jpg",
}
WORK_SIZES = "(max-width: 599px) calc(100vw - 48px), 1016px"


def card_img_attrs(rel: str, prefix: str, sizes: str) -> str:
    """Card cover attrs: wall-free crop variants when available."""
    info = CROP_MANIFEST.get(rel)
    if not info:
        return img_attrs(rel, prefix, sizes)
    stem = rel.rsplit(".", 1)[0]
    candidates = [
        f"{prefix}assets/crop/{esc(url_path(stem))}-{tier}.jpg {tier}w"
        for tier in info.get("variants") or []]
    candidates.append(
        f"{prefix}assets/crop/{esc(url_path(rel))} {info['width']}w")
    src = candidates[-1].rsplit(" ", 1)[0]
    dims = (f' width="{info["width"]}" height="{info["height"]}"'
            if info.get("height") else "")
    return f'src="{src}" srcset="{", ".join(candidates)}" sizes="{sizes}"{dims}'


def front_crop_info(title: str, rel: str):
    """Crop info when the Front view should use the painting-only crop:
    a crop exists and actually removes surroundings (not full-frame)."""
    if title in FRONT_CROP_EXCEPTIONS:
        return None
    info = CROP_MANIFEST.get(rel)
    if not info or not info.get("box"):
        return None
    size = image_size(rel)
    if not size:
        return None
    left, top, right, bottom = info["box"]
    if left <= 2 and top <= 2 and right >= size[0] - 2 and bottom >= size[1] - 2:
        return None
    return info


_SIZE_CACHE = {}


def image_size(rel: str):
    """(width, height) of a repo image, for width/height attrs (no CLS)."""
    if rel not in _SIZE_CACHE:
        try:
            from PIL import Image
            with Image.open(ROOT / rel) as im:
                _SIZE_CACHE[rel] = im.size
        except Exception:
            _SIZE_CACHE[rel] = None
    return _SIZE_CACHE[rel]


def img_attrs(rel: str, prefix: str, sizes: str) -> str:
    """src/srcset/sizes for a repo-relative image, using opt variants if any.
    The original joins the srcset when it is wider than the largest
    variant, so full-width work pages never upscale an 800w file."""
    info = OPT_MANIFEST.get(rel) or {}
    variants = info.get("variants") or []
    size = image_size(rel)
    dims = f' width="{size[0]}" height="{size[1]}"' if size else ""
    if not variants:
        width = info.get("width") or (size[0] if size else None)
        srcset = f' srcset="{prefix}{esc(url_path(rel))} {width}w"' if width else ""
        return f'src="{prefix}{esc(url_path(rel))}"{srcset} sizes="{sizes}"{dims}'
    stem = rel.rsplit(".", 1)[0]
    cand = [f"{prefix}assets/opt/{esc(url_path(stem))}-{tier}.jpg {tier}w"
            for tier in variants]
    if size and size[0] > variants[-1]:
        cand.append(f"{prefix}{esc(url_path(rel))} {size[0]}w")
    largest = variants[-1]
    return (f'src="{prefix}assets/opt/{esc(url_path(stem))}-{largest}.jpg" '
            f'srcset="{", ".join(cand)}" sizes="{sizes}"{dims}')


def view_label(view: str) -> str:
    return {
        "primary": "front view",
        "side": "side view",
        "detail": "detail view",
        "alternate": "alternate view",
    }.get(view, f"{view} view")


def header(prefix: str) -> str:
    return f"""<header class="top"><div class="top-inner"><a class="brand" href="{prefix}index.html">Shengpeng Song</a><button class="toggle" type="button" aria-label="Toggle navigation" aria-expanded="false" aria-controls="nav"><svg class="toggle-icon" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M3 6.5h18M3 12h12M3 17.5h18"/></svg></button><nav id="nav"><a href="{prefix}gallery.html">Works</a><a href="{prefix}archive.html">Archive</a><a href="{prefix}about.html">About</a><a href="{prefix}contact.html">Contact</a><span class="lang-switch"><a href="{prefix}de/index.html" hreflang="de" lang="de">DE</a><a href="{prefix}zh/index.html" hreflang="zh-CN" lang="zh-CN" class="lang-zh">中文</a></span></nav></div></header>"""


def footer(prefix: str) -> str:
    return f"""<footer><span>© 2026 Shengpeng Song. All rights reserved. All artworks and content on this site may not be copied, reproduced, or used for AI training without permission.</span><nav class="footer-nav" aria-label="Footer"><a href="{prefix}gallery.html">Works</a> · <a href="{prefix}archive.html">Archive</a> · <a href="{prefix}about.html">About</a> · <a href="{prefix}contact.html">Contact</a> · <a href="{prefix}editions.html">Editions</a> · <a href="{prefix}interiors.html">Interiors</a> · <a href="{prefix}de/index.html" hreflang="de" lang="de">Deutsch</a> · <a href="{prefix}zh/index.html" hreflang="zh-CN" lang="zh-CN">中文</a></nav></footer>"""


def work_page(work, prev_work, next_work) -> str:
    title = work["title"]
    series = work.get("series") or ""
    period = work.get("period") or ""
    series_slug = slugify(series)
    year = str(work.get("year") or "")
    medium = work.get("medium") or ""
    dimensions = work.get("dimensions") or ""
    meta_parts = [x for x in [year, medium, dimensions] if x]
    slug = slugify(title)
    canonical = f"{BASE}/works/{slug}.html"
    # Unique images, catalog order preserved.
    seen, images = set(), []
    for img in work["images"]:
        if img["path"] not in seen:
            seen.add(img["path"])
            images.append(img)
    primary = images[0]
    origin = (f"From the {series.removeprefix('The ')} series" if series
              else f"From the {period} archive")
    desc = (f"{title}" + (f" ({year})" if year else "") +
            (f", {', '.join(meta_parts[1:])}" if len(meta_parts) > 1 else "") +
            f". {origin} by Shengpeng Song, based in Germany. "
            f"Price on request.")
    figures = []
    view_counts = {}
    for i, img in enumerate(images):
        view_counts[img["view"]] = view_counts.get(img["view"], 0) + 1
        label = view_label(img["view"])
        if sum(1 for x in images if x["view"] == img["view"]) > 1:
            label += f" {view_counts[img['view']]}"
        alt = (f"{title}" + (f", {year}" if year else "") +
               (f", {medium}" if medium else "") +
               f" — {label}")
        loading = 'fetchpriority="high"' if i == 0 else 'loading="lazy"'
        attrs = (card_img_attrs(img["path"], "../", WORK_SIZES)
                 if img["view"] == "primary"
                 and front_crop_info(title, img["path"])
                 else img_attrs(img["path"], "../", WORK_SIZES))
        figures.append(
            f'<figure class="work-figure"><img {attrs} '
            f'alt="{esc(alt)}" {loading} decoding="async">'
            f'<figcaption>{esc(label.capitalize())}</figcaption></figure>')
    subject = "Enquiry: " + ", ".join([title] + meta_parts)
    body = (f"Hello Shengpeng,\n\nI am interested in \"{title}\""
            + (f" ({', '.join(meta_parts)})" if meta_parts else "")
            + ". Could you please share its availability and price?\n\nThank you.")
    mailto = (f"mailto:{EMAIL}?subject={quote(subject)}&body={quote(body)}")
    prev_link = (f'<a href="{slugify(prev_work["title"])}.html">← {esc(prev_work["title"])}</a>'
                 if prev_work else "<span></span>")
    next_link = (f'<a href="{slugify(next_work["title"])}.html">{esc(next_work["title"])} →</a>'
                 if next_work else "<span></span>")
    og_crop = front_crop_info(title, primary["path"])
    og_info = OPT_MANIFEST.get(primary["path"]) or {}
    if og_crop:
        og_image = f"{BASE}/assets/crop/{url_path(primary['path'])}"
    elif og_info.get("variants"):
        stem = primary["path"].rsplit(".", 1)[0]
        og_image = f"{BASE}/assets/opt/{url_path(stem)}-{og_info['variants'][-1]}.jpg"
    else:
        og_image = f"{BASE}/{url_path(primary['path'])}"
    json_ld = json.dumps({
        "@context": "https://schema.org", "@type": "VisualArtwork",
        "name": title, "url": canonical, "image": og_image,
        **({"dateCreated": year} if year else {}),
        **({"artMedium": medium} if medium else {}),
        "creator": {"@type": "Person", "name": "Shengpeng Song",
                    "url": BASE + "/"},
    }, ensure_ascii=False)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}{f" ({year})" if year else ""} — Shengpeng Song</title>
<meta name="description" content="{esc(desc)}">
<meta name="theme-color" content="#F2F0EB">
<link rel="canonical" href="{canonical}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="Shengpeng Song">
<meta property="og:title" content="{esc(title)}{f" ({year})" if year else ""} — Shengpeng Song">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{esc(og_image)}">
<meta property="og:image:alt" content="{esc(title)} — front view">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}{f" ({year})" if year else ""} — Shengpeng Song">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{esc(og_image)}">
<link rel="icon" href="../favicon.svg" type="image/svg+xml">
<link rel="icon" href="../favicon.ico" sizes="32x32">
<link rel="apple-touch-icon" href="../apple-touch-icon.png">
<link rel="stylesheet" href="../assets/site.css?v={CSS_V}">
<link rel="stylesheet" href="../assets/header-spacing.css?v=11">
<script type="application/ld+json">{json_ld}</script>
</head>
<body class="work-page">
{header("../")}
<main class="work-main">
{f'<a class="back-link" href="../gallery/series/{series_slug}/">← Back to {esc(series)} series</a>' if series else f'<a class="back-link" href="../archive.html#archive-{period.replace(chr(8211), "-")}">← Back to Archive {esc(period)}</a>'}
<header class="work-heading">
<p class="eyebrow">{f'<a href="../gallery/series/{series_slug}/">{esc(series)}</a>' if series else f'<a href="../archive.html#archive-{period.replace(chr(8211), "-")}">{esc(period)}</a>'}</p>
<h1>{esc(title)}</h1>
{f'<p class="work-meta">{" · ".join(esc(x) for x in meta_parts)}</p>' if meta_parts else ''}
<p class="work-meta">Price on request</p>
<p><a class="link" href="{esc(mailto)}">Enquire about this work ↗</a></p>
</header>
{''.join(figures)}
<nav class="work-prev-next" aria-label="More works">{prev_link}{next_link}</nav>
</main>
{footer("../")}
<script src="../assets/site.js?v=1" defer></script>
</body>
</html>
"""


SERIES_NAMES = ["A Quiet Presence", "Among Us", "Detachment", "Embrace",
                "Field of Rest", "Looking Within", "Stillness",
                "The Claude Island", "The Shared Void"]


def caption_html(title, year, medium, size) -> str:
    details = ", ".join(x for x in [medium, size] if x)
    details_row = (f'<span class="caption-row caption-details">{esc(details)}</span>'
                   if details else "")
    return (f'<span class="card-label"><span class="caption-row">'
            f'<span class="artwork-name">{esc(title)}</span>'
            f'<span class="caption-year">{", " + esc(year) if year else ""}</span></span>'
            f'{details_row}</span>')


def cover_ratio(rel: str) -> float:
    """Displayed cover width/height, for caption-to-image alignment."""
    info = CROP_MANIFEST.get(rel) or {}
    if info.get("width") and info.get("height"):
        return info["width"] / info["height"]
    size = image_size(rel)
    return size[0] / size[1] if size else 1.0


def card_html(prefix, title, series, year, medium, size, base, images,
              cover_rel, alt, loading, caption, period="2026",
              extra_class="", sizes=CARD_SIZES) -> str:
    data_images = esc(json.dumps(images))
    return (f'<a class="card{extra_class}" style="--r:{cover_ratio(cover_rel):.4f}" '
            f'href="{prefix}works/{slugify(title)}.html" '
            f'data-series="{esc(series)}" data-period="{esc(period)}" '
            f'data-title="{esc(title)}" '
            f'data-year="{esc(year)}" data-medium="{esc(medium)}" '
            f'data-size="{esc(size)}" data-base="{esc(base)}" '
            f'data-images="{data_images}" aria-label="Open {esc(title)}">'
            f'<span class="card-image"><img {card_img_attrs(cover_rel, prefix, sizes)} '
            f'alt="{esc(alt)}" loading="{loading}"'
            f'{" fetchpriority=" + chr(34) + "high" + chr(34) if loading == "eager" else ""}'
            f' decoding="async"></span>'
            f'{caption}</a>')


def selected_cards() -> str:
    gallery_js = (ROOT / "assets/gallery.js").read_text(encoding="utf-8")
    works = json.loads(re.search(r"const works=(\[.*?\]);const workTitles",
                                 gallery_js, re.S).group(1))
    titles = json.loads(re.search(r"const workTitles=(\[.*?\]);const workSizes",
                                  gallery_js, re.S).group(1))
    sizes = json.loads(re.search(r"const workSizes=(\[.*?\]);const url",
                                 gallery_js, re.S).group(1))
    cards = []
    for i, images in enumerate(works):
        title = titles[i]
        series = next((n for n in SERIES_NAMES if title.startswith(n)), "")
        cards.append(card_html(
            "", title, series, "2026", "Acrylic on canvas", sizes[i],
            "selected-works/", images,
            GALLERY_CARD_COVER_OVERRIDES.get(title, f"selected-works/{images[0]}"),
            f"{title}, 2026, Acrylic on canvas — "
            f"{'detail view' if title in GALLERY_CARD_COVER_OVERRIDES else 'front view'}",
            "eager" if i < 3 else "lazy",
            caption_html(title, "2026", "Acrylic on canvas", sizes[i])))
    return "".join(cards)


def series_data():
    text = (ROOT / "assets/series-data.js").read_text(encoding="utf-8")
    return json.loads(text.removeprefix("window.seriesData=").rstrip().rstrip(";"))


# Curated hang for the Archive 2026 period (3-column grid, series
# kept adjacent, row boundaries aligned to format, colour rhythm
# warm pale -> pastel -> dark -> white/grey -> green -> pale faces ->
# grey group -> night/red, Claude Island pair centred as coda):
#   Field of Rest I/IV/III | II/V + Embrace I | Embrace II/III/IV
#   Stillness VI/IV/V | I/III/II (all 70x50 portraits)
#   Looking Within IV/II/III | I + A Quiet Presence II/III
#   A Quiet Presence IV/I + Shared Void I | Shared Void II/III/IV
#   Among Us I/II/III | Detachment I/II/III | Claude Island I/II
ARCHIVE_2024_2026_ORDER = [
    "Field of Rest I", "Field of Rest IV", "Field of Rest III",
    "Field of Rest II", "Field of Rest V", "Embrace I",
    "Embrace II", "Embrace III", "Embrace IV",
    "Stillness VI", "Stillness IV", "Stillness V",
    "Stillness I", "Stillness III", "Stillness II",
    "Looking Within IV", "Looking Within II", "Looking Within III",
    "Looking Within I", "A Quiet Presence II", "A Quiet Presence III",
    "A Quiet Presence IV", "A Quiet Presence I", "The Shared Void I",
    "The Shared Void II", "The Shared Void III", "The Shared Void IV",
    "Among Us I", "Among Us II", "Among Us III",
    "Detachment I", "Detachment II", "Detachment III",
    "The Claude Island I", "The Claude Island II",
]

ARCHIVE_2024_2026_CODA = {
    "The Claude Island I": " card--coda-first",
    "The Claude Island II": " card--coda-second",
}


def archive_cards() -> str:
    entries = {}
    for group in series_data():
        for work in group["works"]:
            entries[work.get("artworkTitle") or work["title"]] = (group, work)
    assert set(entries) == set(ARCHIVE_2024_2026_ORDER), (
        f"archive 2026 order out of sync: "
        f"{sorted(set(entries) ^ set(ARCHIVE_2024_2026_ORDER))}")
    cards = []
    for title in ARCHIVE_2024_2026_ORDER:
        group, work = entries[title]
        if True:
            year = work.get("year") or group.get("year") or ""
            medium = work.get("medium") or "Acrylic on canvas"
            cover = work.get("cover") or work["images"][0]
            cards.append(card_html(
                "", title, group["title"], year, medium, work.get("size", ""),
                f"series/{work['folder']}/", work["images"],
                GALLERY_CARD_COVER_OVERRIDES.get(
                    title, f"series/{work['folder']}/{cover}"),
                f"{title}, {year}, {medium} — "
                f"{'detail view' if title in GALLERY_CARD_COVER_OVERRIDES else 'front view'}",
                "eager" if len(cards) < 3 else "lazy",
                caption_html(title, year, medium, work.get("size", "")),
                extra_class=ARCHIVE_2024_2026_CODA.get(title, "")))
    return "".join(cards)


ARCHIVE_PERIODS = ["2026", "2019–2022", "2016–2018",
                   "2014–2015", "2012–2013"]


# Period card cover overrides: Chinese 1's primary photo is a tapered
# perspective strip; its installation panorama reads far better as a card.
PERIOD_CARD_COVER_OVERRIDES = {
    "Landscape – Chinese 1": "archive/2013-2015/landscape-chinese-1/02.jpg",
}

# 2014–2015 hang (6-column grid in gallery-page.css): the long scroll
# takes a full wall, the wide landscape spans four columns beside the
# corridor scroll, Sun and Chinese 1 pair as equal halves, the vertical
# installations form a trio closing the hang. Catalog order is the
# hang order.
SCROLL_LAYOUT = {
    "Landscape 1": (" card--scroll-full",
                    "(max-width: 599px) calc(100vw - 48px), 1016px"),
    "Landscape 2": (" card--scroll-wide",
                    "(max-width: 599px) calc(100vw - 48px), "
                    "(max-width: 899px) 92vw, 664px"),
    "Landscape – Chinese 2": (" card--scroll-side", CARD_SIZES),
    "Landscape – Sun": (" card--half",
                        "(max-width: 599px) calc(100vw - 48px), "
                        "(max-width: 899px) 45vw, 488px"),
    "Landscape – Chinese 1": (" card--half",
                              "(max-width: 599px) calc(100vw - 48px), "
                              "(max-width: 899px) 45vw, 488px"),
}


def period_cards(period: str) -> str:
    catalog = json.loads((ROOT / "assets/artwork-catalog.json").read_text(encoding="utf-8"))
    cards = []
    for work in catalog["artworks"]:
        if work.get("period") != period:
            continue
        title = work["title"]
        year = str(work.get("year") or "")
        medium = work.get("medium") or ""
        size = work.get("dimensions") or ""
        paths = [img["path"] for img in work["images"]]
        base = paths[0].rsplit("/", 1)[0] + "/"
        names = [p.rsplit("/", 1)[1] for p in paths]
        alt = title + (f", {year}" if year else "") + (f", {medium}" if medium else "") + " — front view"
        cover = PERIOD_CARD_COVER_OVERRIDES.get(title, paths[0])
        extra_class, sizes = SCROLL_LAYOUT.get(title, ("", CARD_SIZES))
        if not extra_class:
            # Extreme ratios in the other periods get a taller/shorter
            # image box so they fill their column instead of floating.
            info = CROP_MANIFEST.get(cover) or {}
            if info.get("height"):
                ratio = info["width"] / info["height"]
                if ratio < 0.55:
                    extra_class = " card--narrow"
                elif ratio >= 1.5:
                    extra_class = " card--wide"
        cards.append(card_html(
            "", title, "", year, medium, size, base, names, cover,
            alt, "lazy", caption_html(title, year, medium, size),
            period=period, extra_class=extra_class, sizes=sizes))
    return "".join(cards)


def present_periods() -> list[tuple[str, int]]:
    """Archive periods that currently have works, newest first, with counts.
    The 2026 period is the series archive; later periods come from
    the catalog. New periods appear in the switch automatically."""
    catalog = json.loads((ROOT / "assets/artwork-catalog.json").read_text(encoding="utf-8"))
    counts = {}
    for period in ARCHIVE_PERIODS:
        if period == "2026":
            counts[period] = sum(len(g["works"]) for g in series_data())
        else:
            counts[period] = sum(1 for w in catalog["artworks"]
                                 if w.get("period") == period)
    return [(p, counts[p]) for p in ARCHIVE_PERIODS if counts[p] > 0]


def period_switch_html() -> str:
    periods = present_periods()
    total = sum(count for _, count in periods)
    buttons = []
    for i, (period, count) in enumerate(periods):
        pressed = "true" if i == 0 else "false"
        buttons.append(
            f'<button type="button" data-period-filter="{esc(period)}" '
            f'aria-pressed="{pressed}">{esc(period)}'
            f'<span class="period-count">{count} works</span></button>')
    buttons.append(
        '<button type="button" data-period-filter="All" aria-pressed="false">'
        f'All periods<span class="period-count">{total} works</span></button>')
    return ('<nav class="period-switch" aria-label="Archive periods">'
            + "".join(buttons) + "</nav>")


# Curated hang for the Works Series index (3-column grid), not alphabetical:
# row 1 core single heads (warm pale -> yellow/pink -> grey white),
# row 2 relation widening (one figure -> two faces -> group),
# row 3 deepening colour (teal -> night blue) with the landscape coda last.
SERIES_INDEX_ORDER = [
    "Field of Rest", "Stillness", "Looking Within",
    "Embrace", "The Shared Void", "Among Us",
    "A Quiet Presence", "Detachment", "The Claude Island",
]


def series_index_cards() -> str:
    """Visual Series index for Works: one representative cover per series."""
    groups = {group["title"]: group for group in series_data()}
    assert set(groups) == set(SERIES_INDEX_ORDER), (
        f"series index order out of sync: {sorted(groups)}")
    cards = []
    for group in (groups[title] for title in SERIES_INDEX_ORDER):
        work = group["works"][0]
        title = work.get("artworkTitle") or work["title"]
        cover = GALLERY_CARD_COVER_OVERRIDES.get(
            title, f"series/{work['folder']}/{work.get('cover') or work['images'][0]}")
        count = len(group["works"])
        cards.append(
            f'<a class="series-card" style="--r:{cover_ratio(cover):.4f}" '
            f'href="gallery/series/{group["slug"]}/" '
            f'aria-label="Open the {esc(group["title"].removeprefix(chr(84)+'he '))} series">'
            f'<span class="series-card-image"><img {card_img_attrs(cover, "", CARD_SIZES)} '
            f'alt="{esc(title)} — representative work from the {esc(group['title'].removeprefix('The '))} series" '
            f'loading="lazy" decoding="async"></span>'
            f'<span class="series-card-label"><span class="series-card-name">'
            f'{esc(group["title"])}</span><span class="series-card-count">'
            f'{count} works</span></span></a>')
    return "".join(cards)


def series_cards(group) -> str:
    prefix = "../../../"
    cards = []
    for work in group["works"]:
        title = work.get("artworkTitle") or work["title"]
        year = work.get("year") or ""
        label = (f'<span class="card-label"><span>{esc(title)}</span>'
                 + (f'<span class="card-year">{esc(year)}</span>' if year else "")
                 + "</span>")
        cards.append(card_html(
            prefix, title, group["title"], year,
            work.get("medium") or "Acrylic on canvas", work.get("size", ""),
            f"series/{work['folder']}/", work["images"],
            GALLERY_CARD_COVER_OVERRIDES.get(
                title, f"series/{work['folder']}/{work['cover']}"),
            title + (" — detail view" if title in GALLERY_CARD_COVER_OVERRIDES else ""),
            "eager" if len(cards) < 3 else "lazy", label))
    return "".join(cards)


def inject(html_text, pattern, replacement, label):
    new, count = re.subn(pattern, lambda m: m.group(1) + replacement + m.group(2),
                         html_text, count=1, flags=re.S)
    if count != 1:
        raise SystemExit(f"card injection failed: {label}")
    return new


def refresh_gallery_and_series() -> None:
    gallery_file = ROOT / "gallery.html"
    text = gallery_file.read_text(encoding="utf-8")
    text = inject(text, r'(<div class="grid" id="grid">).*?(</div></section>'
                         r'<section class="panel series-panel")',
                  selected_cards(), "gallery selected")
    text = inject(text, r'(<div class="series-grid">).*?(</div><p class="archive-pointer">)',
                  series_index_cards(), "gallery series index")
    text = re.sub(r"assets/gallery-page\.css\?v=\d+", "assets/gallery-page.css?v=19", text)
    text = re.sub(r"assets/gallery\.js\?v=\d+", "assets/gallery.js?v=32", text)
    gallery_file.write_text(text, encoding="utf-8")

    archive_file = ROOT / "archive.html"
    text = archive_file.read_text(encoding="utf-8")
    text = inject(text, r'(<div class="grid" id="archive-works-grid">).*?'
                         r'(</div></div><div class="archive-period" id="archive-2019-2022">)',
                  archive_cards(), "archive 2026")
    text = inject(text, r'(<div class="grid" id="archive-2019-2022-grid">).*?'
                         r'(</div></div><div class="archive-period" id="archive-2016-2018">)',
                  period_cards("2019–2022"), "archive 2019-2022")
    text = inject(text, r'(<div class="grid" id="archive-2016-2018-grid">).*?'
                         r'(</div></div><div class="archive-period" id="archive-2014-2015">)',
                  period_cards("2016–2018"), "archive 2016-2018")
    text = inject(text, r'(<div class="grid" id="archive-2014-2015-grid">).*?'
                         r'(</div></div><div class="archive-period" id="archive-2012-2013">)',
                  period_cards("2014–2015"), "archive 2014-2015")
    text = inject(text, r'(<div class="grid" id="archive-2012-2013-grid">).*?'
                         r'(</div></div></section><dialog)',
                  period_cards("2012–2013"), "archive 2012-2013")
    switch = period_switch_html()
    text = re.sub(r'<nav class="period-switch".*?</nav>',
                  lambda m: switch, text, count=1, flags=re.S)
    # No redundant small-print period list above the switch: the switch
    # buttons themselves carry years + counts (removed 2026-12-15).
    text = re.sub(r'<div class="section-title"><p>[^<]*</p></div>', "",
                  text, count=1)
    text = re.sub(r"assets/gallery-page\.css\?v=\d+", "assets/gallery-page.css?v=19", text)
    text = re.sub(r"assets/gallery\.js\?v=\d+", "assets/gallery.js?v=32", text)
    archive_file.write_text(text, encoding="utf-8")

    for group in series_data():
        page = ROOT / "gallery/series" / group["slug"] / "index.html"
        text = page.read_text(encoding="utf-8")
        text = inject(text, r'(<div id="series-artworks" class="series-artworks grid">).*?'
                             r'(\n</div>\n<section class="series-not-found")',
                      series_cards(group), f"series {group['slug']}")
        text = re.sub(r'<h1 id="series-title">.*?</h1>',
                      f'<h1 id="series-title">{esc(group["title"])}</h1>', text, count=1)
        year_line = " · ".join(x for x in [group.get("year", ""),
                                            f"{len(group['works'])} works"] if x)
        text = re.sub(r'<p id="series-year" class="series-year">.*?</p>',
                      f'<p id="series-year" class="series-year">{esc(year_line)}</p>',
                      text, count=1)
        text = text.replace("<h1>Series not found</h1>", "<h2>Series not found</h2>")
        # Series pages are reached from Works, so back links go to Works.
        text = text.replace(
            '<a class="back-link" id="back-to-series" href="../../../archive.html">← Back to Archive</a>',
            '<a class="back-link" id="back-to-series" href="../../../gallery.html#series">← Back to Works</a>')
        text = text.replace(
            '<a class="back-link" href="../../../archive.html">← Back to Archive</a>',
            '<a class="back-link" href="../../../gallery.html#series">← Back to Works</a>')
        text = re.sub(r"assets/series-detail\.css\?v=\d+", "assets/series-detail.css?v=7", text)
        text = re.sub(r"assets/gallery\.js\?v=\d+", "assets/gallery.js?v=32", text)
        text = re.sub(r"assets/series-detail\.js\?v=\d+", "assets/series-detail.js?v=5", text)
        if "opt-manifest.js" not in text:
            text = text.replace(
                '<script src="../../../assets/gallery.js?v=32" defer></script>',
                '<script src="../../../assets/opt-manifest.js?v=1" defer></script>'
                '<script src="../../../assets/gallery.js?v=32" defer></script>')
        page.write_text(text, encoding="utf-8")


def main() -> int:
    catalog = json.loads((ROOT / "assets/artwork-catalog.json").read_text(encoding="utf-8"))
    works = catalog["artworks"]
    slugs = [slugify(w["title"]) for w in works]
    if len(set(slugs)) != len(slugs):
        dupes = sorted({s for s in slugs if slugs.count(s) > 1})
        print(f"Slug collision: {dupes}", file=sys.stderr)
        return 1
    works_dir = ROOT / "works"
    works_dir.mkdir(exist_ok=True)
    # Prev/next within each series, catalog order.
    by_series = {}
    for w in works:
        by_series.setdefault(w.get("series") or w.get("period") or "", []).append(w)
    for w in works:
        siblings = by_series[w.get("series") or w.get("period") or ""]
        i = siblings.index(w)
        prev_w = siblings[i - 1] if i > 0 else None
        next_w = siblings[i + 1] if i + 1 < len(siblings) else None
        (works_dir / f"{slugify(w['title'])}.html").write_text(
            work_page(w, prev_w, next_w), encoding="utf-8")
    # Three Men, Closer was merged into Three Men, Waiting (same painting,
    # confirmed by the artist 2026-12-15); keep the old URL as a redirect.
    (works_dir / "three-men-closer.html").write_text(
        '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        '<title>Three Men, Waiting — Shengpeng Song</title>\n'
        '<meta name="robots" content="noindex">\n'
        '<link rel="icon" href="../favicon.svg" type="image/svg+xml">\n'
        f'<link rel="canonical" href="{BASE}/works/three-men-waiting.html">\n'
        '<meta http-equiv="refresh" content="0; url=three-men-waiting.html">\n'
        '</head>\n<body>\n<p>This work is now shown as '
        '<a href="three-men-waiting.html">Three Men, Waiting</a>.</p>\n'
        '</body>\n</html>\n', encoding="utf-8")
    # Song Tan was renamed The White Hat by the artist 2026-12-16 (the old
    # title was pinyin); keep the old URL as a redirect.
    (works_dir / "song-tan.html").write_text(
        '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        '<title>The White Hat — Shengpeng Song</title>\n'
        '<meta name="robots" content="noindex">\n'
        '<link rel="icon" href="../favicon.svg" type="image/svg+xml">\n'
        f'<link rel="canonical" href="{BASE}/works/the-white-hat.html">\n'
        '<meta http-equiv="refresh" content="0; url=the-white-hat.html">\n'
        '</head>\n<body>\n<p>This work is now shown as '
        '<a href="the-white-hat.html">The White Hat</a>.</p>\n'
        '</body>\n</html>\n', encoding="utf-8")
    # Landscape – Blue 3/4/5 were removed by the artist 2026-12-15; keep
    # their old URLs as redirects to the 2014–2015 archive period.
    for slug in (("landscape-blue-3", "landscape-blue-4", "landscape-blue-5")):
        (works_dir / f"{slug}.html").write_text(
            '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
            '<title>Archive 2014–2015 — Shengpeng Song</title>\n'
            '<meta name="robots" content="noindex">\n'
            '<link rel="icon" href="../favicon.svg" type="image/svg+xml">\n'
            f'<link rel="canonical" href="{BASE}/archive.html#archive-2014-2015">\n'
            '<meta http-equiv="refresh" '
            'content="0; url=../archive.html#archive-2014-2015">\n'
            '</head>\n<body>\n<p>This work has been removed. See the '
            '<a href="../archive.html#archive-2014-2015">2014–2015 archive</a>.</p>\n'
            '</body>\n</html>\n', encoding="utf-8")
    # Sitemap: main pages, series pages, German drafts, enquiry pages, works.
    # Draft legal pages (impressum/datenschutz) are noindex and excluded.
    urls = ["/", "/gallery.html", "/archive.html", "/about.html", "/contact.html",
            "/editions.html", "/interiors.html",
            "/de/index.html", "/de/about.html", "/de/contact.html",
            "/zh/index.html", "/zh/about.html", "/zh/contact.html"]
    urls += [f"/gallery/series/{slugify(s)}/" for s in by_series
             if s in SERIES_NAMES]
    urls += [f"/works/{s}.html" for s in slugs]
    entries = "\n".join(
        f"  <url><loc>{BASE}{u}</loc></url>" for u in urls)
    (ROOT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{entries}\n</urlset>\n", encoding="utf-8")
    (ROOT / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n",
        encoding="utf-8")
    refresh_gallery_and_series()
    print(f"Generated {len(works)} work pages, sitemap with {len(urls)} URLs, robots.txt; "
          "refreshed static cards in gallery.html, archive.html and series pages")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
