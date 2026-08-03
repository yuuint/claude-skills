#!/usr/bin/env python3
"""市街の路線模式図（駅・宿・目的地の位置関係）を SVG で生成する。

    python3 transit_map.py spec.json [-o transit-map.svg]

地理座標を使わない図式表現。駅間の実距離ではなく「順序と乗り換え」を伝えるための図。
通信は不要。
"""

import argparse

from geo import C, SVG, load_spec, write_svg


def main():
    ap = argparse.ArgumentParser(description="路線模式図を SVG で生成する")
    ap.add_argument("spec")
    ap.add_argument("-o", "--out", default=None)
    args = ap.parse_args()

    spec = load_spec(args.spec)
    line = spec["line"]
    stations = line["stations"]
    if len(stations) < 2:
        raise SystemExit("line.stations は2駅以上必要です")

    width, height = spec.get("size", [880, 300])
    margin = spec.get("margin", 70)
    y = height / 2
    step = (width - 2 * margin) / (len(stations) - 1)
    color = line.get("color", C["accent_sub"])
    highlights = set(spec.get("highlights", []))

    svg = SVG(width, height, background="#ffffff")

    # 路線
    svg.line(margin, y, width - margin, y, color, sw=line.get("width", 8), cap="round")
    svg.text(margin, y - line.get("width", 8) / 2 - 12, line.get("name", ""),
             size=10, fill=color, weight="700")

    pos = {}
    for i, name in enumerate(stations):
        x = margin + step * i
        pos[name] = x
        hit = name in highlights
        svg.circle(x, y, 7 if hit else 5.5, "#ffffff",
                   stroke=C["todo"] if hit else color, sw=3 if hit else 2.5)
        svg.text(x, y + 24, name, size=9.5, anchor="middle",
                 fill=C["ink"] if hit else C["soft"], weight="700" if hit else "400")

    # 駅から引き出すマーカー（宿・目的地）
    for m in spec.get("markers", []):
        if m["at"] not in pos:
            raise SystemExit(f"markers の at が stations にありません: {m['at']}")
        x = pos[m["at"]]
        top = m.get("side", "top") == "top"
        ty = y - 46 if top else y + 52
        svg.line(x, y - 10 if top else y + 10, x, ty + (10 if top else -10),
                 C["line"], sw=1.4, dash="3 3")
        svg.circle(x, ty, 4, C["accent"])
        lines = [m["name"]] + ([m["note"]] if m.get("note") else [])
        svg.multiline(x, ty - 12 if top else ty + 14, lines, size=9.5,
                      anchor="middle", fill=C["ink"], weight="700")

    # 補足（所要時間・運賃など）
    notes = spec.get("notes", [])
    if notes:
        svg.multiline(margin, height - 12 - (len(notes) - 1) * 13, notes,
                      size=9, fill=C["faint"], lh=1.45)

    out = args.out or args.spec.rsplit(".", 1)[0] + ".svg"
    write_svg(out, svg.render(spec.get("title", "")))


if __name__ == "__main__":
    main()
