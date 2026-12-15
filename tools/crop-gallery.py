#!/usr/bin/env python3
"""Crop the white wall out of Gallery card photos; keep only the canvas.

Covers every card cover used by gallery.html (Selected 12 + Archive 35
+ Archive 2020–2023 early works 39
+ Archive 2016–2018 early works 11
+ Archive 2013–2015 / 2011–2013 early works 23)
and the 9 series pages: 47 unique source photos, all of them paintings
photographed on a light wall. Writes full-resolution crops to
assets/crop/<source path> plus 800/1600 responsive variants, and
assets/crop-manifest.json for tools/generate-work-pages.py. Originals
are never modified; the lightbox and work pages keep using them.
Six series covers reuse the homepage crops (tools/crop-homepage.py)
with identical boxes.

Boxes (left, top, right, bottom) were detected from the wall mask
(light, low-saturation pixels), inset ~2px to drop the canvas
side/shadow line, cross-checked against each work's aspect ratio and
QA'd visually per image (2026-12-14). Four pale paintings needed
manual boxes from edge lines + aspect ratio: selected-works/2.jpg,
series/The Shared Void_03, selected-works/8.jpg,
series/Looking Within_02 and _03.

Run from the repository root:  python3 tools/crop-gallery.py
Requires Pillow.
"""
import json
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
TIERS = (800, 1600)
QUALITY = 88

CROPS = {
    'selected-works/1.jpg': (393, 533, 1080, 1452),
    'selected-works/10.jpg': (450, 363, 1545, 1147),
    'selected-works/11.jpg': (355, 468, 1135, 1564),
    'selected-works/12.jpg': (365, 473, 1132, 1540),
    'selected-works/2.jpg': (365, 299, 1646, 1214),
    'selected-works/3.jpg': (480, 487, 1540, 1539),
    'selected-works/4.jpg': (322, 381, 1170, 1581),
    'selected-works/5.jpg': (880, 941, 3050, 3123),
    'selected-works/6.jpg': (309, 338, 1164, 1192),
    'selected-works/7.jpg': (426, 418, 1606, 1600),
    'selected-works/8.jpg': (496, 484, 1539, 1530),
    'selected-works/9.jpg': (472, 490, 1505, 1528),
    'series/A Quiet Presence_01/a_quiet_presence_01_1.jpg': (323, 382, 1180, 1582),
    'series/A Quiet Presence_02/a_quiet_presence_02_1.jpg': (479, 486, 1541, 1540),
    'series/A Quiet Presence_03/a_quiet_presence_03_1.jpg': (466, 482, 1528, 1546),
    'series/A Quiet Presence_04/a_quiet_presence_04_1.jpg': (463, 486, 1513, 1536),
    'series/Among Us_01/among_us_01_1.jpg': (449, 364, 1554, 1151),
    'series/Among Us_02/among_us_02_1_wallfix.jpg': (445, 367, 1546, 1153),
    'series/Among Us_03/among_us_03_1_wallfix.jpg': (343, 425, 1146, 1544),
    'series/Detachment_01/detachment_01_1.jpg': (460, 478, 1521, 1539),
    'series/Detachment_02/detachment_02_1.jpg': (449, 473, 1521, 1549),
    'series/Detachment_03/detachment_03_1.jpg': (451, 469, 1529, 1548),
    'series/Embrace_01/embrace_01_1.jpg': (880, 941, 3050, 3123),
    'series/Embrace_02/embrace_02_1.jpg': (310, 339, 1173, 1191),
    'series/Embrace_03/embrace_03_1.jpg': (339, 409, 1185, 1594),
    'series/Embrace_04/embrace_04_1.jpg': (203, 272, 1263, 1757),
    'series/Field of Rest_01/field_of_rest_01_1.jpg': (427, 419, 1612, 1603),
    'series/Field of Rest_02/field_of_rest_02_1.jpg': (430, 437, 1576, 1588),
    'series/Field of Rest_03/field_of_rest_03_1.jpg': (473, 491, 1504, 1526),
    'series/Field of Rest_04/field_of_rest_04_1.jpg': (496, 484, 1539, 1530),
    'series/Field of Rest_05/field_of_rest_05_1.jpg': (435, 360, 1556, 1161),
    'series/Looking Within_01/looking_within_01_1.jpg': (384, 532, 1094, 1460),
    'series/Looking Within_02/looking_within_02_1.jpg': (295, 392, 1175, 1624),
    'series/Looking Within_03/looking_within_03_1.jpg': (366, 454, 1129, 1524),
    'series/Looking Within_04/looking_within_04_1.jpg': (352, 355, 1153, 1163),
    'series/Stillness_01/stillness_01_1.jpg': (364, 466, 1133, 1542),
    'series/Stillness_02/stillness_02_1.jpg': (361, 461, 1135, 1555),
    'series/Stillness_03/stillness_03_1.jpg': (353, 462, 1138, 1554),
    'series/Stillness_04/stillness_04_1.jpg': (353, 470, 1140, 1565),
    'series/Stillness_05/stillness_05_1.jpg': (356, 464, 1139, 1556),
    'series/Stillness_06/stillness_06_1.jpg': (341, 440, 1152, 1566),
    'series/The Claude Island_01/the_claude_island_01_1.jpg': (372, 389, 1113, 1603),
    'series/The Claude Island_02/the_claude_island_02_1.jpg': (433, 480, 1066, 1518),
    'series/The Shared Void_01/the_shared_void_01_1.jpg': (217, 202, 1793, 1324),
    'series/The Shared Void_02/the_shared_void_02_1.jpg': (211, 200, 1788, 1322),
    'series/The Shared Void_03/the_shared_void_03_1.jpg': (365, 299, 1646, 1214),
    'series/The Shared Void_04/the_shared_void_04_1.jpg': (442, 342, 1612, 1174),
    'archive/2020-2023/the-elder/01.jpg': (160, 165, 1810, 1815),
    'archive/2020-2023/dreaming/01.jpg': (0, 0, 1848, 1780),
    'archive/2020-2023/standing-in-the-field/01.jpg': (0, 0, 2000, 2000),
    'archive/2020-2023/a-flower-among-strangers/01.jpg': (105, 70, 1960, 1915),
    'archive/2020-2023/faces-passing/01.jpg': (0, 0, 2000, 1890),
    'archive/2020-2023/a-turning/01.jpg': (135, 105, 1945, 1905),
    'archive/2020-2023/half-in-shadow/01.jpg': (85, 95, 1945, 1955),
    'archive/2020-2023/the-small-dog/01.jpg': (80, 60, 1925, 1910),
    'archive/2020-2023/resting/01.jpg': (300, 55, 1830, 1365),
    'archive/2020-2023/blue-hands/01.jpg': (105, 160, 1420, 1775),
    'archive/2020-2023/the-hooded-girl/01.jpg': (450, 0, 1950, 1500),
    'archive/2020-2023/folded-hands/01.jpg': (80, 195, 1405, 1850),
    'archive/2020-2023/by-candlelight/01.jpg': (55, 110, 1960, 1235),
    'archive/2020-2023/three-figures/01.jpg': (0, 0, 2000, 1440),
    'archive/2020-2023/two-empty-chairs/01.jpg': (35, 175, 1975, 1385),
    'archive/2020-2023/figures-in-the-dark/01.jpg': (85, 135, 1915, 1260),
    'archive/2020-2023/the-rabbit-and-the-bird/01.jpg': (45, 85, 1955, 1400),
    'archive/2020-2023/the-waiting-crowd/01.jpg': (50, 90, 1970, 1435),
    'archive/2020-2023/the-orange-coat/01.jpg': (50, 25, 1490, 1895),
    'archive/2020-2023/four-together/01.jpg': (0, 0, 1500, 2000),
    'archive/2020-2023/many-faces/01.jpg': (90, 45, 1445, 1965),
    'archive/2020-2023/at-the-desk/01.jpg': (0, 0, 2000, 1500),
    'archive/2020-2023/father-and-son/01.jpg': (230, 410, 1830, 1650),
    'archive/2020-2023/wild-flowers/01.jpg': (0, 0, 2000, 1412),
    'archive/2020-2023/three-men-waiting/01.jpg': (30, 0, 1970, 1940),
    'archive/2020-2023/the-whole-family/01.jpg': (0, 0, 2000, 1500),
    'archive/2020-2023/the-sleeping-child/01.jpg': (340, 180, 1600, 1390),
    'archive/2020-2023/crying-out/01.jpg': (108, 84, 1892, 1856),
    'archive/2020-2023/the-pig-and-the-candle/01.jpg': (115, 165, 1865, 1885),
    'archive/2020-2023/the-pig-resting/01.jpg': (292, 260, 1712, 1680),
    'archive/2020-2023/standing-in-shadow/01.jpg': (150, 140, 1885, 1850),
    'archive/2020-2023/alone-in-the-vastness/01.jpg': (8, 12, 1980, 1972),
    'archive/2020-2023/the-smiling-pig/01.jpg': (175, 305, 1115, 1650),
    'archive/2020-2023/two-companions/01.jpg': (600, 165, 1530, 1090),
    'archive/2020-2023/hello-world/01.jpg': (0, 0, 2000, 1551),
    'archive/2020-2023/there-are-something/01.jpg': (0, 0, 1514, 2000),
    'archive/2020-2023/lunch-time/01.jpg': (0, 0, 2000, 1501),
    'archive/2020-2023/the-gathering/01.jpg': (0, 0, 2000, 1534),
    'archive/2020-2023/mother-and-child/01.jpg': (0, 0, 1397, 2000),
    'archive/2016-2018/song-tan/01.jpg': (25, 35, 1965, 1435),
    'archive/2016-2018/under-a-small-sun/01.jpg': (0, 0, 1054, 842),
    'archive/2016-2018/21-faces/01.jpg': (0, 0, 1587, 2000),
    'archive/2016-2018/a-strange-garden/01.jpg': (0, 0, 1020, 814),
    'archive/2016-2018/a-yellow-spring/01.jpg': (0, 0, 1136, 900),
    'archive/2016-2018/by-the-bare-tree/01.jpg': (0, 0, 1068, 856),
    'archive/2016-2018/old-man/01.jpg': (260, 385, 1085, 1445),
    'archive/2016-2018/the-leaf-and-the-faces/01.jpg': (75, 40, 1945, 1370),
    'archive/2016-2018/figures-and-a-fish/01.jpg': (75, 105, 1965, 1350),
    'archive/2016-2018/the-red-face/01.jpg': (190, 220, 900, 1235),
    'archive/2016-2018/standing-faces/01.jpg': (45, 30, 1955, 1315),    'archive/2013-2015/landscape-abandon-5/01.jpg': (0, 0, 1564, 1956),
    'archive/2013-2015/landscape-blue-1/01.jpg': (30, 40, 1464, 1960),
    'archive/2013-2015/landscape-blue-2/01.jpg': (120, 40, 1374, 1960),
    'archive/2013-2015/landscape-blue-3/01.jpg': (182, 100, 1030, 1900),
    # Blue 4/5 removed by the artist 2026-12-15; Sun/1/2 boxes corrected
    # to the full painting (Sun's circle was cut, Landscape 1's left end
    # was cropped off). Chinese 1's card uses the installation panorama
    # (02.jpg, uncropped) instead of the tapered perspective strip.
    'archive/2013-2015/landscape-sun/01.jpg': (304, 225, 1640, 1238),
    'archive/2013-2015/landscape-2/01.jpg': (284, 435, 1740, 1065),
    'archive/2013-2015/landscape-1/01.jpg': (66, 333, 1936, 827),
    'archive/2013-2015/landscape-chinese-2/01.jpg': (60, 0, 1440, 2000),
    'archive/2011-2013/farmer-in-shanxi-i/01.jpg': (0, 0, 772, 960),
    'archive/2011-2013/farmer-in-shanxi-ii/01.jpg': (0, 0, 769, 960),
    'archive/2011-2013/farmer-in-shanxi-iii/01.jpg': (0, 0, 804, 960),
    'archive/2011-2013/farmer-in-shanxi-iv/01.jpg': (0, 0, 734, 960),
    'archive/2011-2013/farmer-in-shanxi-v/01.jpg': (0, 0, 960, 804),
    'archive/2011-2013/model-in-class-ii/01.jpg': (0, 0, 727, 960),
    'archive/2011-2013/my-sister/01.jpg': (10, 10, 635, 845),
    'archive/2011-2013/the-child-in-my-hometown/01.jpg': (5, 5, 712, 945),
    'archive/2011-2013/the-children-in-shandong/01.jpg': (0, 0, 766, 960),
    'archive/2011-2013/two-generations/01.jpg': (0, 0, 806, 960),
    'archive/2011-2013/portrait-for-a-friend/01.jpg': (62, 45, 655, 840),
    'archive/2011-2013/self-portraits/01.jpg': (109, 10, 531, 950),
}


def main() -> int:
    manifest = {}
    for rel, box in sorted(CROPS.items()):
        source = ROOT / rel
        out = ROOT / "assets" / "crop" / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        with Image.open(source) as image:
            crop = ImageOps.exif_transpose(image).crop(box).convert("RGB")
        # Early-work fronts are 2000px; cap card crops at 1600px wide
        # (cards display ~320px) to keep the repo/Pages size in check.
        if rel.startswith("archive/") and crop.width > 1600:
            crop = crop.resize((1600, round(crop.height * 1600 / crop.width)),
                               Image.LANCZOS)
        crop.save(out, "JPEG", quality=86 if rel.startswith("archive/") else 92, optimize=True, progressive=True)
        width, height = crop.size
        variants = []
        for tier in TIERS:
            if width <= tier:
                continue
            variant = out.with_name(f"{out.stem}-{tier}.jpg")
            crop.resize((tier, max(1, round(height * tier / width))),
                        Image.LANCZOS).save(
                variant, "JPEG", quality=QUALITY, optimize=True, progressive=True)
            variants.append(tier)
        manifest[rel] = {"box": list(box), "width": width,
                         "height": height, "variants": variants}
        print(rel, box, "->", f"{width}x{height}", variants)
    (ROOT / "assets" / "crop-manifest.json").write_text(
        json.dumps(manifest, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
