#!/usr/bin/env python3
"""Generate shareable artwork pages, sitemap.xml and robots.txt.

Source of truth: assets/artwork-catalog.json (title, series, year, medium,
dimensions as currently labelled, images with view types).
Output: works/<slug>.html for every artwork, plus sitemap.xml / robots.txt.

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
CSS_V = "23"


def slugify(title: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return slug


def esc(text) -> str:
    return html.escape(str(text), quote=True)


def url_path(rel: str) -> str:
    return "/".join(quote(part) for part in rel.split("/"))


def view_label(view: str) -> str:
    return {
        "primary": "front view",
        "side": "side view",
        "detail": "detail view",
        "alternate": "alternate view",
    }.get(view, f"{view} view")


def header(prefix: str) -> str:
    return f"""<header class="top"><div class="top-inner"><a class="brand" href="{prefix}index.html">Shengpeng Song</a><button class="toggle" type="button" aria-label="Toggle navigation" aria-expanded="false" aria-controls="nav"><svg class="toggle-icon" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M3 6.5h18M3 12h12M3 17.5h18"/></svg></button><nav id="nav"><a href="{prefix}gallery.html#selected-works">Works</a><a href="{prefix}gallery.html#archive">Archive</a><a href="{prefix}about.html">About</a><a href="{prefix}contact.html">Contact</a><a href="{prefix}de/index.html" hreflang="de" lang="de">DE</a></nav></div></header>"""


def footer(prefix: str) -> str:
    return f"""<footer><span>© 2026 Shengpeng Song. All rights reserved. All artworks and content on this site may not be copied, reproduced, or used for AI training without permission.</span><nav class="footer-nav" aria-label="Footer"><a href="{prefix}gallery.html#selected-works">Works</a> · <a href="{prefix}gallery.html#archive">Archive</a> · <a href="{prefix}about.html">About</a> · <a href="{prefix}editions.html">Editions</a> · <a href="{prefix}interiors.html">Interiors</a> · <a href="{prefix}contact.html">Contact</a> · <a href="{prefix}impressum.html">Impressum</a> · <a href="{prefix}datenschutz.html">Datenschutz</a> · <a href="{prefix}de/index.html" hreflang="de" lang="de">Deutsch</a></nav></footer>"""


def work_page(work, prev_work, next_work) -> str:
    title = work["title"]
    series = work["series"]
    series_slug = slugify(series)
    slug = slugify(title)
    canonical = f"{BASE}/works/{slug}.html"
    # Unique images, catalog order preserved.
    seen, images = set(), []
    for img in work["images"]:
        if img["path"] not in seen:
            seen.add(img["path"])
            images.append(img)
    primary = images[0]
    desc = (f"{title} ({work['year']}), {work['medium']}, {work['dimensions']}. "
            f"From the {series} series by Shengpeng Song, contemporary minimalist "
            f"portraiture, near Ingolstadt, Germany. Price on request.")
    figures = []
    for i, img in enumerate(images):
        alt = (f"{title}, {work['year']}, {work['medium']} — "
               f"{view_label(img['view'])}")
        loading = 'fetchpriority="high"' if i == 0 else 'loading="lazy"'
        figures.append(
            f'<figure class="work-figure"><img src="../{esc(url_path(img["path"]))}" '
            f'alt="{esc(alt)}" {loading} decoding="async">'
            f'<figcaption>{esc(view_label(img["view"]).capitalize())}</figcaption></figure>')
    subject = f"Enquiry: {title}, {work['year']}, {work['dimensions']}"
    body = (f"Hello Shengpeng,\n\nI am interested in \"{title}\" "
            f"({work['year']}, {work['medium']}, {work['dimensions']}). "
            f"Could you please share its availability and price?\n\nThank you.")
    mailto = (f"mailto:{EMAIL}?subject={quote(subject)}&body={quote(body)}")
    prev_link = (f'<a href="{slugify(prev_work["title"])}.html">← {esc(prev_work["title"])}</a>'
                 if prev_work else "<span></span>")
    next_link = (f'<a href="{slugify(next_work["title"])}.html">{esc(next_work["title"])} →</a>'
                 if next_work else "<span></span>")
    og_image = f"{BASE}/{url_path(primary['path'])}"
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)} ({work['year']}) — Shengpeng Song</title>
<meta name="description" content="{esc(desc)}">
<meta name="theme-color" content="#fbfaf7">
<link rel="canonical" href="{canonical}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="Shengpeng Song">
<meta property="og:title" content="{esc(title)} ({work['year']}) — Shengpeng Song">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{esc(og_image)}">
<meta property="og:image:alt" content="{esc(title)}, {work['year']}, {esc(work['medium'])} — front view">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)} ({work['year']}) — Shengpeng Song">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{esc(og_image)}">
<link rel="stylesheet" href="../assets/site.css?v={CSS_V}">
<link rel="stylesheet" href="../assets/header-layout.css">
<link rel="stylesheet" href="../assets/header-spacing.css?v=4">
</head>
<body class="work-page">
{header("../")}
<main class="work-main">
<a class="back-link" href="../gallery.html#archive">← Back to Archive</a>
<header class="work-heading">
<p class="eyebrow"><a href="../gallery/series/{series_slug}/">{esc(series)}</a></p>
<h1>{esc(title)}</h1>
<p class="work-meta">{work['year']} · {esc(work['medium'])} · {esc(work['dimensions'])}</p>
<p class="work-meta">Price on request</p>
<p><a class="link" href="{esc(mailto)}">Enquire about this work ↗</a></p>
</header>
{''.join(figures)}
<nav class="work-prev-next" aria-label="More works in {esc(series)}">{prev_link}{next_link}</nav>
</main>
{footer("../")}
<script src="../assets/site.js" defer></script>
</body>
</html>
"""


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
        by_series.setdefault(w["series"], []).append(w)
    for w in works:
        siblings = by_series[w["series"]]
        i = siblings.index(w)
        prev_w = siblings[i - 1] if i > 0 else None
        next_w = siblings[i + 1] if i + 1 < len(siblings) else None
        (works_dir / f"{slugify(w['title'])}.html").write_text(
            work_page(w, prev_w, next_w), encoding="utf-8")
    # Sitemap: main pages, series pages, German drafts, enquiry pages, works.
    # Draft legal pages (impressum/datenschutz) are noindex and excluded.
    urls = ["/", "/gallery.html", "/about.html", "/contact.html",
            "/editions.html", "/interiors.html",
            "/de/index.html", "/de/about.html", "/de/contact.html"]
    urls += [f"/gallery/series/{slugify(s)}/" for s in by_series]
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
    print(f"Generated {len(works)} work pages, sitemap with {len(urls)} URLs, robots.txt")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
