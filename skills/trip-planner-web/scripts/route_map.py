#!/usr/bin/env python3
"""地方全体のルート図（車の周遊＋飛行機の弧＋鉄道）を SVG で生成する。

    python3 route_map.py route.json -o route-map.svg [--no-coast]

trip-map スキルの area_map.py は「地点を直線で結ぶ」図なので、
  - 図の外（遠くの空港）へ向かう／から来る飛行機の弧
  - 複数の地点を通る車のルート（1 本の折れ線）
  - 区分（予約済み／未確認）で線種を分けた鉄道・便
を 1 枚に重ねたいときにこのスクリプトを使う。旅行先の地方全体（例：一つの島や地方）が
入る範囲まで引いて、出発地から解散地までの動きを一目で見せるのが目的。

投影・SVG・データ取得は trip-map スキルの scripts/geo.py を使う（同じリポジトリの
skills/trip-map、または ~/.claude/skills/trip-map を自動で探す。TRIP_MAP_SCRIPTS で上書き可）。

- 海岸線：OpenStreetMap（Overpass API）。初回だけ通信し、~/.cache/trip-map/ にキャッシュ
- 陸地の塗り（"land_fill" を指定したとき）：Natural Earth 50m（パブリックドメイン）。初回だけ通信
- --no-coast で海岸線を描かない（オフライン時・負荷をかけたくないとき）

仕様（JSON）の書き方は references/components.md の「ルート図」を参照。examples/route.json が実例。
"""
import argparse
import json
import math
import os
import sys


def import_geo():
    here = os.path.dirname(os.path.realpath(__file__))
    cands = [os.environ.get("TRIP_MAP_SCRIPTS"),
             here,  # claude.ai 用の zip では geo.py を同じフォルダに同梱する
             os.path.join(here, "..", "..", "trip-map", "scripts"),
             os.path.expanduser("~/.claude/skills/trip-map/scripts")]
    for c in cands:
        if c and os.path.exists(os.path.join(c, "geo.py")):
            sys.path.insert(0, os.path.abspath(c))
            import geo  # noqa: E402
            return geo
    sys.exit("trip-map スキルの scripts/geo.py が見つかりません。TRIP_MAP_SCRIPTS で場所を指定してください。")


geo = import_geo()
C = geo.C

FLY = "#0d7ea3"    # 確定の便・鉄道（工程表の確定＝青と揃える）
TODO = "#e2664a"   # 未確認・未手配（工程表の橙と揃える）
DRIVE = "#0f3d5c"  # 車
STAY = "#c62828"   # 宿


def bezier(p0, c, p1, t):
    return ((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * c[0] + t ** 2 * p1[0],
            (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * c[1] + t ** 2 * p1[1])


def control(p0, p1, bend):
    mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    return (mx - dy * bend, my + dx * bend)


def edge_label_pos(a, c, b, W, H, margin=16):
    """図の外へ出ていく（または外から入ってくる）弧の、画面の端に一番近い位置を返す。"""
    pts = [bezier(a, c, b, i / 2000) for i in range(2001)]
    inside = [q for q in pts if margin <= q[0] <= W - margin and margin <= q[1] <= H - margin]
    if not inside:
        return None
    # 画面外の端点に最も近い「画面内の点」＝画面から出る位置
    out_end = b if not (0 <= b[0] <= W and 0 <= b[1] <= H) else a
    q = min(inside, key=lambda p: (p[0] - out_end[0]) ** 2 + (p[1] - out_end[1]) ** 2)
    # どの辺から出るかでラベルの向きを決める。上下の辺から出るときは線の右横に置く
    d = {"right": W - q[0], "left": q[0], "bottom": H - q[1], "top": q[1]}
    edge = min(d, key=d.get)
    if edge == "right":
        return (q[0], q[1]), "end"
    if edge == "left":
        return (q[0], q[1]), "start"
    x = q[0] + 12 if q[0] < W * 0.7 else q[0] - 12
    return (x, q[1] - (30 if edge == "bottom" else -40)), ("start" if q[0] < W * 0.7 else "end")


def main():
    ap = argparse.ArgumentParser(description="地方全体のルート図を SVG で生成する")
    ap.add_argument("spec")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--no-coast", action="store_true", help="海岸線を描かない")
    args = ap.parse_args()

    spec = json.load(open(args.spec, encoding="utf-8"))
    W, H = spec["size"]
    bbox = spec["bbox"]
    proj = geo.Projector(bbox, W, H, pad=0)
    pts = {p["id"]: p for p in spec["points"]}
    xy = {k: proj(p["lon"], p["lat"]) for k, p in pts.items()}
    fs = spec.get("font_size", 12.5)  # 地図を本文幅いっぱいに置く前提の文字サイズ

    svg = geo.SVG(W, H, background=C["sea"])
    used = []

    if spec.get("land_fill"):
        w_, s_, e_, n_ = bbox
        for feat in geo.natural_earth_land("50m").get("features", []):
            g = feat.get("geometry", {})
            polys = g.get("coordinates", []) if g.get("type") == "MultiPolygon" else [g.get("coordinates", [])]
            for poly in polys:
                if not poly:
                    continue
                ring = poly[0]
                xs = [q[0] for q in ring]
                ys = [q[1] for q in ring]
                if max(xs) < w_ or min(xs) > e_ or max(ys) < s_ or min(ys) > n_:
                    continue
                d = "M" + "L".join("%.1f %.1f" % proj(lo, la) for lo, la in ring) + "Z"
                svg.path(d, fill=spec["land_fill"], stroke="none")
        used.append("陸地 Natural Earth (public domain)")

    if not args.no_coast:
        for way in geo.osm_coastline(bbox, timeout=170):
            seq = []
            for lon, lat in way:
                x, y = proj(lon, lat)
                if not seq or abs(x - seq[-1][0]) + abs(y - seq[-1][1]) >= spec.get("simplify_px", 0.9):
                    seq.append((x, y))
            if len(seq) >= 2:
                svg.path("M" + "L".join("%.1f %.1f" % q for q in seq), stroke=C["coast"], sw=1.0)
        used.insert(0, "海岸線 © OpenStreetMap contributors (ODbL)")

    for lb in spec.get("labels", []):
        x, y = proj(lb["lon"], lb["lat"])
        svg.text(x, y, lb["text"], size=lb.get("size", 13), anchor="middle",
                 fill=lb.get("fill", C["soft"]), weight=lb.get("weight", "700"))

    # 鉄道（status: fixed＝青の点線／todo＝橙の点線）
    for r in spec.get("rails", []):
        color = FLY if r.get("status") == "fixed" else TODO
        seq = [xy[k] for k in r["via"]]
        svg.path("M" + "L".join("%.1f %.1f" % q for q in seq), stroke=color, sw=2.2, dash="2 4")
        if r.get("label"):
            x, y = proj(*r["label_at"])
            svg.multiline(x, y, r["label"], size=fs - 0.5, anchor=r.get("anchor", "end"), fill=color, weight="700")

    # 飛行機（図の外の空港は from_lonlat / to_lonlat で指定。画面外は viewBox で切れる）
    for f in spec.get("flights", []):
        a = xy[f["from"]] if f["from"] in xy else proj(*f["from_lonlat"])
        b = xy[f["to"]] if f["to"] in xy else proj(*f["to_lonlat"])
        c = proj(*f["ctrl"]) if "ctrl" in f else control(a, b, f.get("bend", 0.12))
        fixed = f.get("status") == "fixed"
        color = FLY if fixed else TODO
        svg.path("M%.1f %.1f Q%.1f %.1f %.1f %.1f" % (a[0], a[1], c[0], c[1], b[0], b[1]),
                 stroke=color, sw=2.6, dash=None if fixed else "7 5")
        t0 = f.get("arrow_t", 0.15)
        p1, p2 = bezier(a, c, b, t0), bezier(a, c, b, t0 + 0.01)
        ang = math.degrees(math.atan2(p2[1] - p1[1], p2[0] - p1[0]))
        svg.add('<path d="M-7 -5 L4 0 L-7 5 Z" fill="%s" transform="translate(%.1f %.1f) rotate(%.1f)"/>'
                % (color, p1[0], p1[1], ang))
        if f.get("label"):
            if "label_at" in f:
                (lx, ly), anchor = proj(*f["label_at"]), f.get("anchor", "end")
            else:
                pos = edge_label_pos(a, c, b, W, H)
                if not pos:
                    continue
                (lx, ly), anchor = pos
                anchor = f.get("anchor", anchor)
            svg.multiline(lx + f.get("label_dx", 0), ly + f.get("label_dy", -22), f["label"], size=fs - 0.5, anchor=anchor,
                          fill=color, weight="700")

    # 車のルート（白フチの上に濃紺）
    for seg in spec.get("drive", []):
        seq = [xy[k] for k in seg["via"]]
        d = "M" + "L".join("%.1f %.1f" % q for q in seq)
        svg.path(d, stroke="#ffffff", sw=6.5)
        svg.path(d, stroke=DRIVE, sw=3.4, dash=seg.get("dash"))
    for tag in spec.get("day_tags", []):
        x, y = proj(tag["lon"], tag["lat"])
        w = 10 + 7.6 * len(tag["text"])
        svg.rect(x - w / 2, y - 10, w, 17, fill=DRIVE, rx=8)
        svg.text(x, y + 3, tag["text"], size=10.5, anchor="middle", fill="#ffffff", weight="700", halo=False)

    # 地点（kind: airport / stay / station / minor / stop）
    offs = {"right": (10, 0, "start"), "left": (-10, 0, "end"), "top": (0, -14, "middle"), "bottom": (0, 18, "middle")}
    for k, p in pts.items():
        x, y = xy[k]
        kind = p.get("kind", "stop")
        if kind == "airport":
            svg.circle(x, y, 7.5, "#ffffff", stroke=FLY, sw=2.4)
            svg.text(x, y + 4.2, "✈", size=10, anchor="middle", fill=FLY, weight="700", halo=False)
        elif kind == "stay":
            svg.circle(x, y, 7, STAY if p.get("fixed") else "#ffffff", stroke=STAY, sw=2.4)
        elif kind == "station":
            svg.rect(x - 5, y - 5, 10, 10, fill="#ffffff", stroke=TODO, sw=2.2, rx=2)
        elif kind == "minor":
            svg.circle(x, y, 3.6, DRIVE, stroke="#ffffff", sw=1.4)
        else:
            svg.circle(x, y, 5, DRIVE, stroke="#ffffff", sw=1.6)
        if p.get("name"):
            dx, dy, anc = offs[p.get("anchor", "right")]
            lines = [p["name"]] + ([p["note"]] if p.get("note") else [])
            svg.multiline(x + dx + p.get("dx", 0), y + dy + p.get("dy", 0) + 4.5, lines,
                          size=p.get("size", fs), anchor=anc, fill=C["ink"], weight="700")

    # 凡例
    legend = spec.get("legend", "bottom-right")
    if legend:
        rows = spec.get("legend_rows") or [
            ["line", DRIVE, None, "車"], ["line", FLY, None, "予約済みの便"],
            ["line", TODO, "7 5", "未確認の移動（便・鉄道）"], ["dot", STAY, None, "宿（塗り＝確定／白抜き＝未手配）"]]
        bw, bh = 262, 16 + 21 * len(rows)
        lx = W - bw - 20 if "right" in legend else 20
        ly = H - bh - 40 if "bottom" in legend else 20
        svg.rect(lx, ly, bw, bh, fill="#ffffff", stroke=C["line"], rx=6)
        for i, (kind, col, dash, text) in enumerate(rows):
            y = ly + 18 + i * 21
            if kind == "line":
                svg.line(lx + 10, y, lx + 40, y, col, sw=3, dash=dash)
            else:
                svg.circle(lx + 18, y, 6, col, stroke=col, sw=2)
                svg.circle(lx + 34, y, 6, "#ffffff", stroke=col, sw=2)
            svg.text(lx + 50, y + 4, text, size=11.5, fill=C["ink"], weight="600")

    if spec.get("scale_km"):
        px = proj.km_to_px(spec["scale_km"])
        geo.scale_bar(svg, proj, spec["scale_km"], W - px - 24, H - 26)
    geo.attribution(svg, "、".join(used) if used else "位置関係は概略図")
    geo.write_svg(args.out, svg.render(spec.get("title", "")))


if __name__ == "__main__":
    main()
