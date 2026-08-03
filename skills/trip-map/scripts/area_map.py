#!/usr/bin/env python3
"""エリア地図（島・湾岸などの海岸線＋観光地）を SVG で生成する。

    python3 area_map.py spec.json [-o area-map.svg] [--no-coast]

海岸線は OpenStreetMap（Overpass API）から取得する。ODbL のため出典表記は必須。
取得結果は ~/.cache/trip-map/ にキャッシュされ、2回目以降は通信しない。
"""

import argparse

from geo import (C, Projector, SVG, attribution, load_spec, osm_coastline,
                 scale_bar, write_svg)

LINK_STYLE = {
    "ferry": (C["accent_sub"], "6 4"),
    "drive": (C["accent"], None),
    "walk":  (C["soft"], "2 3"),
}


def draw_coastline(svg, proj, bbox, min_px=0.7):
    """海岸線を描く。min_px 未満しか動かない点は間引いてファイルを軽くする。"""
    for way in osm_coastline(bbox):
        pts = []
        for lon, lat in way:
            x, y = proj(lon, lat)
            if not pts or abs(x - pts[-1][0]) + abs(y - pts[-1][1]) >= min_px:
                pts.append((x, y))
        if len(pts) < 2:
            continue
        d = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
        svg.path(d, stroke=C["coast"], sw=1.1)


def draw_links(svg, proj, pois, links):
    index = {p["name"]: p for p in pois}
    for link in links:
        a, b = index.get(link["from"]), index.get(link["to"])
        if not a or not b:
            raise SystemExit(f"links の from/to が pois にありません: {link['from']} → {link['to']}")
        x1, y1 = proj(a["lon"], a["lat"])
        x2, y2 = proj(b["lon"], b["lat"])
        color, dash = LINK_STYLE.get(link.get("kind", "drive"), LINK_STYLE["drive"])
        svg.line(x1, y1, x2, y2, color, sw=1.6, dash=dash)
        if link.get("label"):
            svg.text((x1 + x2) / 2, (y1 + y2) / 2 - 4, link["label"],
                     size=8.5, anchor="middle", fill=color, weight="600")


def draw_pois(svg, proj, pois):
    offsets = {"right": (8, 0, "start"), "left": (-8, 0, "end"),
               "top": (0, -12, "middle"), "bottom": (0, 14, "middle")}
    for p in pois:
        x, y = proj(p["lon"], p["lat"])
        star = p.get("highlight")
        svg.circle(x, y, 4 if not star else 5.5,
                   C["todo"] if star else C["accent"], stroke="#ffffff", sw=1.5)
        dx, dy, anchor = offsets.get(p.get("anchor", "right"), offsets["right"])
        lines = [p["name"]]
        if p.get("note"):
            lines.append(p["note"])
        svg.multiline(x + dx, y + dy + 3.5, lines, size=9.5, anchor=anchor,
                      fill=C["ink"], weight="700")


def draw_labels(svg, proj, labels):
    """島名・地域名など、点を伴わない見出し文字。"""
    for lb in labels:
        x, y = proj(lb["lon"], lb["lat"])
        svg.text(x, y, lb["text"], size=lb.get("size", 12),
                 anchor=lb.get("anchor", "middle"), fill=C["soft"], weight="700")


def main():
    ap = argparse.ArgumentParser(description="エリア地図を SVG で生成する")
    ap.add_argument("spec")
    ap.add_argument("-o", "--out", default=None)
    ap.add_argument("--no-coast", action="store_true",
                    help="海岸線を描かない（Overpass に繋がらないときの回避）")
    args = ap.parse_args()

    spec = load_spec(args.spec)
    width, height = spec.get("size", [560, 560])
    bbox = spec["bbox"]
    proj = Projector(bbox, width, height, pad=spec.get("pad", 18))

    svg = SVG(width, height, background=C["sea"])

    used_osm = False
    if not args.no_coast:
        draw_coastline(svg, proj, bbox, min_px=spec.get("simplify_px", 0.7))
        used_osm = True

    draw_labels(svg, proj, spec.get("labels", []))
    draw_links(svg, proj, spec.get("pois", []), spec.get("links", []))
    draw_pois(svg, proj, spec.get("pois", []))

    if spec.get("scale_km"):
        bar_px = proj.km_to_px(spec["scale_km"])
        scale_bar(svg, proj, spec["scale_km"], width - bar_px - 24, height - 24)

    default_attr = ("海岸線: © OpenStreetMap contributors (ODbL)" if used_osm
                    else "位置関係は概略図")
    attribution(svg, spec.get("attribution", default_attr))

    out = args.out or args.spec.rsplit(".", 1)[0] + ".svg"
    write_svg(out, svg.render(spec.get("title", "")))


if __name__ == "__main__":
    main()
