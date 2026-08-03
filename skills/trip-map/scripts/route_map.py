#!/usr/bin/env python3
"""広域ルート図（空港間の移動を1枚で見せる図）を SVG で生成する。

    python3 route_map.py spec.json [-o route-map.svg]

陸地データは Natural Earth（パブリックドメイン）。仕様は references/spec.md を参照。
"""

import argparse
import math

from geo import C, Projector, SVG, attribution, load_spec, natural_earth_land, write_svg

STATUS = {                      # 予定の区分に対応した線種
    "fixed": (C["accent"], None, 2.2),
    "todo":  (C["todo"], "5 4", 1.8),
    "idea":  (C["accent_sub"], "2 3", 1.8),
}


def rings_of(geometry):
    t, coords = geometry.get("type"), geometry.get("coordinates", [])
    if t == "Polygon":
        return coords
    if t == "MultiPolygon":
        return [ring for poly in coords for ring in poly]
    return []


def draw_land(svg, proj, bbox, resolution):
    w, s, e, n = bbox
    for feature in natural_earth_land(resolution).get("features", []):
        for ring in rings_of(feature.get("geometry", {})):
            xs = [p[0] for p in ring]
            ys = [p[1] for p in ring]
            if max(xs) < w or min(xs) > e or max(ys) < s or min(ys) > n:
                continue                                   # 画面外は描かない
            pts = [proj(lon, lat) for lon, lat in ring]
            d = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + "Z"
            svg.path(d, fill=C["land"], stroke=C["coast"], sw=0.6)


def draw_graticule(svg, proj, bbox, step):
    w, s, e, n = bbox
    lon = math.ceil(w / step) * step
    while lon <= e:
        x, _ = proj(lon, s)
        svg.line(x, 0, x, svg.h, C["line"], sw=0.6, dash="2 4")
        svg.text(x + 3, 12, f"{abs(lon):g}°{'E' if lon >= 0 else 'W'}", size=8, fill=C["faint"])
        lon += step
    lat = math.ceil(s / step) * step
    while lat <= n:
        _, y = proj(w, lat)
        svg.line(0, y, svg.w, y, C["line"], sw=0.6, dash="2 4")
        svg.text(3, y - 3, f"{abs(lat):g}°{'N' if lat >= 0 else 'S'}", size=8, fill=C["faint"])
        lat += step


def draw_routes(svg, proj, points, routes):
    index = {p.get("code") or p["name"]: p for p in points}
    for r in routes:
        a, b = index.get(r["from"]), index.get(r["to"])
        if not a or not b:
            raise SystemExit(f"routes の from/to が points にありません: {r['from']} → {r['to']}")
        x1, y1 = proj(a["lon"], a["lat"])
        x2, y2 = proj(b["lon"], b["lat"])

        # わずかに弧を描かせて、往復の線が重ならないようにする
        bend = r.get("bend", 0.12)
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        dx, dy = x2 - x1, y2 - y1
        dist = math.hypot(dx, dy) or 1
        cx, cy = mx - dy / dist * dist * bend, my + dx / dist * dist * bend

        color, dash, sw = STATUS.get(r.get("status", "fixed"), STATUS["fixed"])
        svg.path(f"M{x1:.1f} {y1:.1f} Q{cx:.1f} {cy:.1f} {x2:.1f} {y2:.1f}",
                 stroke=color, sw=sw, dash=dash)

        if r.get("label"):
            # 2次ベジエの中点。ラベルが重なる場合は label_dy で上下にずらす
            lx = 0.25 * x1 + 0.5 * cx + 0.25 * x2
            ly = 0.25 * y1 + 0.5 * cy + 0.25 * y2
            svg.text(lx, ly - 5 + r.get("label_dy", 0), r["label"],
                     size=9, anchor="middle", fill=color, weight="600")


def draw_points(svg, proj, points):
    offsets = {"right": (9, 0, "start"), "left": (-9, 0, "end"),
               "top": (0, -10, "middle"), "bottom": (0, 16, "middle")}
    for p in points:
        x, y = proj(p["lon"], p["lat"])
        svg.circle(x, y, 4.5, C["paper"], stroke=C["accent"], sw=2)
        dx, dy, anchor = offsets.get(p.get("anchor", "right"), offsets["right"])
        lines = [p["name"]]
        if p.get("code"):
            lines.append(p["code"])
        svg.multiline(x + dx, y + dy + 4, lines, size=9.5, anchor=anchor,
                      fill=C["ink"], weight="700")


def main():
    ap = argparse.ArgumentParser(description="広域ルート図を SVG で生成する")
    ap.add_argument("spec")
    ap.add_argument("-o", "--out", default=None)
    args = ap.parse_args()

    spec = load_spec(args.spec)
    width, height = spec.get("size", [900, 560])
    bbox = spec["bbox"]
    proj = Projector(bbox, width, height, pad=spec.get("pad", 20))

    svg = SVG(width, height, background=C["sea"])
    draw_land(svg, proj, bbox, spec.get("resolution", "50m"))
    draw_graticule(svg, proj, bbox, spec.get("graticule", 4))
    draw_routes(svg, proj, spec["points"], spec.get("routes", []))
    draw_points(svg, proj, spec["points"])
    attribution(svg, spec.get("attribution", "陸域: Natural Earth (public domain)／投影法: Web Mercator"))

    out = args.out or args.spec.rsplit(".", 1)[0] + ".svg"
    write_svg(out, svg.render(spec.get("title", "")))


if __name__ == "__main__":
    main()
