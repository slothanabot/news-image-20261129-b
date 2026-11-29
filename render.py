#!/usr/bin/env python3
"""Render the World Desk: one image summing up Sunday 29 November 2026.

Draws a cream-paper atlas page: masthead with the date, a world map with
numbered pins for the day's flashpoints, and a 4x9 grid of 34 story tiles.
Deterministic: same input -> byte-identical PNG. Run: python3 render.py
"""
import hashlib
import json
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1024, 1024
PAPER = (246, 241, 227)
INK = (20, 38, 63)
INK_SOFT = (74, 90, 112)
RED = (178, 34, 34)
CARD = (255, 253, 246)
CARD_LINE = (217, 207, 180)
MAP_LAND = (47, 78, 110)
MAP_LINE = (246, 241, 227)
GRID_LINE = (216, 205, 178)

FDIR = "/usr/share/fonts/truetype/dejavu"


def font(name, size):
    return ImageFont.truetype(os.path.join(FDIR, name), size)


F_SERIF_B = lambda s: font("DejaVuSerif-Bold.ttf", s)   # noqa: E731
F_SANS_B = lambda s: font("DejaVuSans-Bold.ttf", s)     # noqa: E731
F_SANS = lambda s: font("DejaVuSans.ttf", s)            # noqa: E731


def text_w(draw, s, f):
    return draw.textlength(s, font=f)


def wrap(draw, s, f, max_w):
    """Greedy word wrap returning lines that fit max_w pixels."""
    words = s.split()
    lines, cur = [], ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if text_w(draw, trial, f) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def shrink_fit(draw, s, f, max_w, max_lines):
    """Wrap s; if it needs more than max_lines, drop words off the end with
    an ellipsis until it fits (never invents shorter words)."""
    lines = wrap(draw, s, f, max_w)
    while len(lines) > max_lines and len(lines) > 1:
        base = s[:-4] if s.endswith(" ...") else s
        if " " not in base:
            break
        s = base.rsplit(" ", 1)[0].rstrip(".,;:") + " ..."
        lines = wrap(draw, s, f, max_w)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
    return lines


def load_land():
    """Decimated country outlines (lon/lat pairs) from assets/land.json,
    built once from a public-domain world GeoJSON if the file is missing."""
    path = os.path.join(HERE, "assets", "land.json")
    if os.path.exists(path):
        with open(path) as fh:
            return json.load(fh)
    src = "/tmp/countries.geo.json"
    with open(src) as fh:
        gj = json.load(fh)
    polys = []
    for feat in gj["features"]:
        geom = feat["geometry"]
        rings = []
        if geom["type"] == "Polygon":
            rings = geom["coordinates"]
        elif geom["type"] == "MultiPolygon":
            for poly in geom["coordinates"]:
                rings.extend(poly)
        for ring in rings:
            pts = []
            for lon, lat in ring:
                if lat < -58:
                    continue
                if not pts or abs(lon - pts[-1][0]) + abs(lat - pts[-1][1]) > 0.6:
                    pts.append([round(lon, 1), round(lat, 1)])
            if len(pts) > 2:
                polys.append(pts)
    with open(path, "w") as fh:
        json.dump(polys, fh)
    return polys


def draw_map(draw, polys, stories):
    """World map band: graticule, land, numbered pins, labels."""
    x0, x1, y0, y1 = 24, 1000, 156, 322
    lat_top, lat_bot = 78.0, -58.0

    def px(lon, lat):
        x = x0 + (lon + 180.0) / 360.0 * (x1 - x0)
        y = y0 + (lat_top - lat) / (lat_top - lat_bot) * (y1 - y0)
        return x, y

    draw.rectangle([x0, y0, x1, y1], fill=(233, 227, 205))
    for lon in range(-150, 181, 30):
        x, _ = px(lon, 0)
        draw.line([(x, y0), (x, y1)], fill=GRID_LINE, width=1)
    for lat in range(-30, 61, 30):
        _, y = px(0, lat)
        draw.line([(x0, y), (x1, y)], fill=GRID_LINE, width=1)
    for poly in polys:
        pts = [px(lon, lat) for lon, lat in poly]
        draw.polygon(pts, fill=MAP_LAND, outline=MAP_LINE)
    draw.rectangle([x0, y0, x1, y1], outline=INK, width=2)
    f_pin = F_SANS_B(11)
    f_lab = F_SANS_B(11)
    for st in stories:
        if "label" not in st:
            continue
        x, y = px(st["lon"], st["lat"])
        r = 11
        draw.ellipse([x - r, y - r, x + r, y + r], fill=RED, outline=(255, 255, 255), width=2)
        num = str(st["n"])
        tw = text_w(draw, num, f_pin)
        draw.text((x - tw / 2, y - 8), num, font=f_pin, fill=(255, 255, 255))
        lab = st["label"]
        lx, ly = x + st.get("lx", 14), y + st.get("ly", -8)
        lw = text_w(draw, lab, f_lab)
        draw.rectangle([lx - 3, ly - 2, lx + lw + 3, ly + 13], fill=(255, 253, 246))
        draw.text((lx, ly), lab, font=f_lab, fill=INK)
    draw.text((x0 + 4, y1 - 18), "PINNED: THE DAY'S FLASHPOINTS", font=F_SANS_B(10), fill=INK_SOFT)
    draw.text((x1 - 4 - text_w(draw, "EQUIRECTANGULAR · 29 NOV 2026", F_SANS_B(10)), y1 - 18),
              "EQUIRECTANGULAR · 29 NOV 2026", font=F_SANS_B(10), fill=INK_SOFT)

def draw_masthead(draw):
    draw.line([(24, 20), (1000, 20)], fill=INK, width=2)
    draw.text((24, 30), "THE WORLD DESK", font=F_SANS_B(15), fill=INK)
    sub = "ONE DAY  ·  EVERY REGION  ·  34 STORIES"
    draw.text((1000 - text_w(draw, sub, F_SANS_B(12)), 33), sub,
              font=F_SANS_B(12), fill=INK_SOFT)
    draw.text((24, 52), "SUNDAY 29 NOVEMBER 2026", font=F_SERIF_B(50), fill=INK)
    draw.text((24, 112), "SPAIN VOTES TODAY  ·  TAIWAN SAYS YES TO NUCLEAR POWER",
              font=F_SANS_B(17), fill=RED)
    draw.line([(24, 144), (1000, 144)], fill=INK, width=2)


def draw_grid(draw, stories):
    cols_x = [24, 271, 518, 765]
    col_w = 235
    y_top, row_h = 330, 72
    f_tag = F_SANS_B(10)
    f_head = F_SANS_B(13)
    f_det = F_SANS(11)
    for i, st in enumerate(stories):
        r, c = divmod(i, 4)
        x, y = cols_x[c], y_top + r * row_h
        draw.rectangle([x, y, x + col_w, y + row_h - 2], fill=CARD, outline=CARD_LINE, width=1)
        draw.rectangle([x, y, x + 5, y + row_h - 2], fill=st["color"])
        # number badge
        bx, by = x + 13, y + 8
        draw.ellipse([bx - 10, by - 10, bx + 10, by + 10], fill=st["color"])
        num = str(st["n"])
        tw = text_w(draw, num, F_SANS_B(11))
        draw.text((bx - tw / 2, by - 8), num, font=F_SANS_B(11), fill=(255, 255, 255))
        # region tag
        draw.text((x + 30, y + 9), st["region"], font=f_tag, fill=st["color"])
        # headline, up to 2 lines
        lines = shrink_fit(draw, st["headline"], f_head, col_w - 22, 2)
        hy = y + 28
        for ln in lines:
            draw.text((x + 12, hy), ln, font=f_head, fill=INK)
            hy += 16
        # one-line detail
        det = shrink_fit(draw, st["detail"], f_det, col_w - 22, 1)[0]
        draw.text((x + 12, y + 58), det, font=f_det, fill=INK_SOFT)


def draw_footer(draw):
    draw.line([(24, 990), (1000, 990)], fill=INK, width=2)
    left = "EVERY STORY HAPPENED, OR WAS FIRST REPORTED, ON SUNDAY 29 NOVEMBER 2026"
    draw.text((24, 998), left, font=F_SANS_B(11), fill=INK)
    right = "SOURCES: THE WORLD'S PRESS"
    draw.text((1000 - text_w(draw, right, F_SANS_B(11)), 998), right,
              font=F_SANS_B(11), fill=INK_SOFT)


def main():
    with open(os.path.join(HERE, "stories.json")) as fh:
        stories = json.load(fh)
    assert len(stories) == 34, len(stories)
    img = Image.new("RGB", (W, H), PAPER)
    draw = ImageDraw.Draw(img)
    draw_masthead(draw)
    draw_map(draw, load_land(), stories)
    draw_grid(draw, stories)
    draw_footer(draw)
    out = os.path.join(HERE, "entry.png")
    img.save(out, format="PNG", optimize=True)
    data = open(out, "rb").read()
    print("bytes:", len(data))
    print("sha256:", hashlib.sha256(data).hexdigest())
    print("size:", img.size)


if __name__ == "__main__":
    main()
