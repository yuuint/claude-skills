#!/usr/bin/env python3
"""画面仕様書・手順書の挿絵用ラフ画（ワイヤーフレーム以上・モック未満）を SVG で生成する。

    python3 render_sketch.py spec.json [-o out.svg]

Dart / Swift のソースから起こした画面構造 JSON を受け取り、
番号付きの注釈・画面遷移の矢印つきで 1 枚の SVG に描く。
仕様は references/spec.md を参照。
"""

import argparse
import os
import sys

from icons import draw_icon, has_icon
from sketch_core import (SVG, TYPO, ellipsize, load_spec, load_theme, text_width,
                         wrap_text, write_svg)

# 端末の枠（w/h は画面の内側サイズ）
DEVICES = {
    "phone":  {"w": 300, "h": 640, "r": 26, "bezel": 7,  "status": True},
    "tablet": {"w": 440, "h": 620, "r": 18, "bezel": 9,  "status": True},
    "web":    {"w": 620, "h": 430, "r": 8,  "bezel": 1,  "browser": True},
    "bare":   {"w": 320, "h": 640, "r": 2,  "bezel": 0},
}

PAD = 14        # 画面内の左右余白
GAP = 12        # 兄弟ノードの既定の間隔
GUTTER = 42     # 注釈バッジを置く枠外の余白
CONT_OUT = 40   # 「下に続く」記号（枠の下）の高さ
CONT_IN = 36    # 「上から続く」記号（枠の上）の高さ


def base(y, size):
    """ブロック上端 y に対する 1 行目のベースライン。"""
    return y + size * 0.82


# ==================================================================== 測定

def measure(n, w, ctx):
    """ノードの高さを返す（幅 w が確定している前提）。"""
    t = n.get("type", "text")
    f = MEASURE.get(t)
    if f is None:
        raise SystemExit(f"未知のノード type: {t}")
    return float(n["h"]) if "h" in n and t in ("image", "spacer", "box") else f(n, w, ctx)


def measure_column(children, w, ctx, gap=GAP, avail=None):
    """列の各子の高さを測る。avail 指定時は flex spacer に余りを配る。

    戻り値: (heights, total)
    """
    hs = [0.0] * len(children)
    flex = []
    for i, c in enumerate(children):
        if c.get("type") == "spacer" and c.get("flex"):
            flex.append(i)
            hs[i] = 0.0
        else:
            hs[i] = measure(c, w, ctx)
    gaps = gap * max(len(children) - 1, 0)
    total = sum(hs) + gaps
    if flex and avail is not None:
        extra = max(avail - total, 0) / len(flex)
        for i in flex:
            hs[i] = extra
        total = sum(hs) + gaps
    return hs, total


def m_text(n, w, ctx):
    size, _, lh = TYPO[n.get("variant", "body")]
    return lh * len(wrap_text(n.get("text", ""), size, w, n.get("max_lines")))


def m_filler(n, w, ctx):
    k = int(n.get("lines", 3))
    return k * 7 + (k - 1) * 7


def m_button(n, w, ctx):
    return 36 if n.get("variant") == "text" else 40


def m_field(n, w, ctx):
    return (16 if n.get("label") else 0) + float(n.get("box_h", 38))


def m_image(n, w, ctx):
    return float(n.get("h", 130))


def list_row(it, w, max_lines=2):
    """一覧の 1 行分の寸法を返す: (行高, 本文の左オフセット, 右端の予約幅, subtitle の行)。

    subtitle は実機の一覧行と同じく折り返す（既定 2 行まで）。
    1 行に押し込んで … で切ると、実際の文言を載せる意味がなくなる。
    """
    tx_off = 36 if it.get("leading") else 0
    trail_w = 0
    if it.get("trailing") is not None:
        tl = str(it["trailing"])
        trail_w = 18 if tl == ">" else text_width(tl, 11.5) + 10
    avail = w - tx_off - trail_w
    subs = (wrap_text(str(it["subtitle"]), 11, avail, max_lines)
            if it.get("subtitle") else [])
    return (44 if not subs else 40 + 16 * len(subs)), tx_off, trail_w, subs, avail


def m_list(n, w, ctx):
    items = n.get("items") or [{}] * int(n.get("count", 3))
    ml = int(n.get("subtitle_lines", 2))
    return sum(list_row(it, w, ml)[0] for it in items)


def m_card(n, w, ctx):
    p = float(n.get("pad", 12))
    inner = w - p * 2
    head = 22 if n.get("title") else 0
    _, tot = measure_column(n.get("children", []), inner, ctx, n.get("gap", 10))
    return head + tot + p * 2


def m_row(n, w, ctx):
    ws = row_widths(n, w)
    return max([measure(c, ws[i], ctx) for i, c in enumerate(n.get("children", []))]
               or [0])


def m_column(n, w, ctx):
    return measure_column(n.get("children", []), w, ctx, n.get("gap", GAP))[1]


def m_chips(n, w, ctx):
    if n.get("variant") == "icon":
        rows = ichip_rows(n, w)
        return len(rows) * ICHIP_ROW + (len(rows) - 1) * 6
    rows, _ = chip_rows(n, w)
    return len(rows) * 26 + (len(rows) - 1) * 6


def m_tabs(n, w, ctx):
    return 36


def m_segmented(n, w, ctx):
    return 30


def m_divider(n, w, ctx):
    return float(n.get("h", 13))


def m_toggle(n, w, ctx):
    return 38


def m_check(n, w, ctx):
    return 30


def m_spacer(n, w, ctx):
    return float(n.get("h", 12))


def m_table(n, w, ctx):
    return 26 + 24 * len(n.get("rows", []))


def m_notice(n, w, ctx):
    size = TYPO["caption"][0]
    lines = wrap_text(n.get("text", ""), size, w - 34)
    return max(len(lines) * 15 + 16, 34)


def m_avatar(n, w, ctx):
    return float(n.get("size", 36))


def m_icon(n, w, ctx):
    return float(n.get("size", 26))


def m_box(n, w, ctx):
    return float(n.get("h", 40))


def m_dots(n, w, ctx):
    return 8.0


MEASURE = {
    "text": m_text, "filler": m_filler, "button": m_button, "field": m_field,
    "image": m_image, "list": m_list, "card": m_card, "row": m_row,
    "column": m_column, "chips": m_chips, "tabs": m_tabs, "segmented": m_segmented,
    "divider": m_divider, "toggle": m_toggle, "check": m_check, "spacer": m_spacer,
    "table": m_table, "notice": m_notice, "avatar": m_avatar, "icon": m_icon,
    "box": m_box, "dots": m_dots,
}


def row_widths(n, w):
    """row の子の幅を決める。w（px）または flex（比率、既定 1）。"""
    kids = n.get("children", [])
    gap = float(n.get("gap", 10))
    if not kids:
        return []
    avail = w - gap * (len(kids) - 1)
    fixed = [float(c["w"]) if "w" in c else None for c in kids]
    used = sum(v for v in fixed if v is not None)
    flexes = [float(kids[i].get("flex", 1)) for i, v in enumerate(fixed) if v is None]
    unit = (avail - used) / sum(flexes) if flexes and sum(flexes) > 0 else 0
    out, fi = [], 0
    for i, v in enumerate(fixed):
        if v is not None:
            out.append(v)
        else:
            out.append(max(unit * flexes[fi], 8))
            fi += 1
    return out


def chip_items(n):
    """chips の items を {label, icon} に正規化する。"""
    out = []
    for it in n.get("items", []):
        out.append({"label": str(it)} if not isinstance(it, dict) else it)
    return out


def chip_is_active(n, i, it):
    """active はインデックス／ラベル、または複数選択のときその配列。"""
    a = n.get("active")
    if a is None:
        return False
    keys = a if isinstance(a, list) else [a]
    return i in keys or it.get("label") in keys


def chip_rows(n, w):
    """chips を行に詰める。戻り値: (行ごとのラベル一覧, ラベル幅)"""
    size = TYPO["label"][0]
    widths = {}
    rows, cur, cw = [], [], 0.0
    for s in n.get("items", []):
        s = s if isinstance(s, str) else s.get("label", "")
        cwi = text_width(s, size) + 22
        widths[s] = cwi
        if cur and cw + cwi > w:
            rows.append(cur)
            cur, cw = [], 0.0
        cur.append(s)
        cw += cwi + 6
    if cur:
        rows.append(cur)
    return rows or [[]], widths


# 円形アイコンチップ（カテゴリ選択・メンバー選択など、横に丸が並ぶ UI）
ICHIP_D = 42      # 丸の直径
ICHIP_GAP = 8
ICHIP_ROW = 60    # 丸 + ラベル1行


def ichip_rows(n, w):
    """variant:"icon" の chips を行に詰める。

    scroll: true のときは折り返さず 1 行（実機が横スクロールする列の見た目）。
    """
    items = chip_items(n)
    if n.get("scroll"):
        return [items] if items else [[]]
    step = ICHIP_D + ICHIP_GAP
    per = max(int((w + ICHIP_GAP) // step), 1)
    return [items[i:i + per] for i in range(0, len(items), per)] or [[]]


# ==================================================================== 描画

def icon_or_box(svg, name, cx, cy, size, color, ctx):
    """アイコン名なら線画で描く。未知の名前は角丸の面で代用し警告を出す。"""
    if name and draw_icon(svg, name, cx, cy, size, color):
        return
    th = ctx["th"]
    svg.rect(cx - size / 2, cy - size / 2, size, size, th["fill"], th["line"],
             1.1, r=size * 0.22)
    if name:
        ctx["warn"].append(f"未収録のアイコン名: {name}（角丸の面で代用しました）")


def draw(svg, n, x, y, w, h, ctx):
    t = n.get("type", "text")
    dim = n.get("disabled")
    if dim:
        svg.gopen('opacity="0.42"')
    DRAW[t](svg, n, x, y, w, h, ctx)
    if dim:
        svg.gclose()
    if n.get("id"):
        ctx["rects"][n["id"]] = (x, y, w, h)


def draw_column(svg, children, x, y, w, ctx, gap=GAP, avail=None):
    hs, total = measure_column(children, w, ctx, gap, avail)
    cy = y
    for i, c in enumerate(children):
        draw(svg, c, x, cy, w, hs[i], ctx)
        cy += hs[i] + gap
    return total


def col_of(n, th, default="ink"):
    key = n.get("color", default)
    return th.get(key, key)


def d_text(svg, n, x, y, w, h, ctx):
    th = ctx["th"]
    size, weight, lh = TYPO[n.get("variant", "body")]
    weight = n.get("weight", weight)
    align = n.get("align", "left")
    anchor = {"left": "start", "center": "middle", "right": "end"}[align]
    ax = {"left": x, "center": x + w / 2, "right": x + w}[align]
    strike = bool(n.get("strike"))
    for i, ln in enumerate(wrap_text(n.get("text", ""), size, w, n.get("max_lines"))):
        svg.text(ax, base(y, size) + i * lh, ln, size, col_of(n, th), anchor,
                 weight, strike=strike)


def d_filler(svg, n, x, y, w, h, ctx):
    """本文の代わりのグレーバー。文言が未確定な段落に使う。"""
    th = ctx["th"]
    k = int(n.get("lines", 3))
    for i in range(k):
        bw = w * (float(n.get("last", 0.6)) if i == k - 1 else 1.0)
        svg.rect(x, y + i * 14, bw, 7, th["fill2"], r=3.5)


def d_button(svg, n, x, y, w, h, ctx):
    th = ctx["th"]
    v = n.get("variant", "filled")
    bw = float(n["w"]) if "w" in n else w
    label = n.get("label", "ボタン")
    size = float(n.get("font_size", 12.5))
    align = n.get("align", "center")
    # 形：rounded（既定）/ pill（左右が半円）/ square（角なし）
    shape = n.get("shape", "rounded")
    r = {"pill": h / 2, "square": 0, "rounded": float(n.get("radius", 8))}.get(
        shape, float(n.get("radius", 8)))

    if v == "text":
        bg, border, fg = None, None, n.get("fg") or th["accent"]
    elif v == "filled":
        bg = n.get("bg") or th["accent"]
        border = n.get("border")
        fg = n.get("fg") or "#ffffff"
    elif v == "danger":
        bg = n.get("bg") or th["paper"]
        border = n.get("border") or th["callout"]
        fg = n.get("fg") or th["callout"]
    else:  # outlined
        bg = n.get("bg") or th["paper"]
        border = n.get("border") or th["accent"]
        fg = n.get("fg") or th["accent"]
    if bg is not None:
        svg.rect(x, y, bw, h, bg, border, 1.4, r=r)

    ic = n.get("icon")
    isz = min(h - 16, 17)
    gap = 6 if ic else 0
    pad = (8 if ic else 12) if v != "text" else 0
    avail = bw - pad * 2 - (isz + gap if ic else 0)
    label = ellipsize(label, size, avail)
    lw = text_width(label, size)
    total = lw + (isz + gap if ic else 0)
    if align == "center":
        sx = x + (bw - total) / 2
    elif align == "right":
        sx = x + bw - pad - total
    else:
        sx = x + pad
    cy = y + h / 2
    if ic:
        icon_or_box(svg, ic, sx + isz / 2, cy, isz, fg, ctx)
        sx += isz + gap
    svg.text(sx, cy + size * 0.36, label, size, fg, "start", n.get("weight", "600"))


def d_field(svg, n, x, y, w, h, ctx):
    th = ctx["th"]
    top = y
    if n.get("label"):
        svg.text(x, base(y, 11), n["label"], 11, th["soft"], "start", "600")
        top = y + 16
    bh = h - (16 if n.get("label") else 0)
    svg.rect(x, top, w, bh, th["fill"], th["line"], 1.2, r=7)
    ph = n.get("value") or n.get("placeholder") or ""
    fill = th["ink"] if n.get("value") else th["faint"]
    tx = x + 11
    if n.get("icon") == "search":
        svg.circle(x + 17, top + 17, 5, "none", th["faint"], 1.4)
        svg.line(x + 21, top + 21, x + 25, top + 25, th["faint"], 1.4, cap="round")
        tx = x + 32
    if ph:
        svg.text(tx, base(top, 12) + (bh - 30) / 2 + 6,
                 ellipsize(ph, 12, w - (tx - x) - 12), 12, fill)
    if n.get("trailing"):
        svg.text(x + w - 11, base(top, 11.5) + (bh - 30) / 2 + 6,
                 n["trailing"], 11.5, th["soft"], "end", "600")


def d_image(svg, n, x, y, w, h, ctx):
    """画像・図・地図などの領域。対角線で「実画像ではない」ことを示す。"""
    th = ctx["th"]
    svg.rect(x, y, w, h, th["fill"], th["line"], 1.2, r=6)
    svg.line(x, y, x + w, y + h, th["line"], 1.0, opacity=0.75)
    svg.line(x + w, y, x, y + h, th["line"], 1.0, opacity=0.75)
    if n.get("label"):
        lw = text_width(n["label"], 11) + 14
        svg.rect(x + (w - lw) / 2, y + h / 2 - 10, lw, 20, th["paper"], r=10)
        svg.text(x + w / 2, base(y + h / 2 - 10, 11) + 3, n["label"], 11,
                 th["soft"], "middle", "600")


def d_list(svg, n, x, y, w, h, ctx):
    th = ctx["th"]
    items = n.get("items") or [{}] * int(n.get("count", 3))
    ml = int(n.get("subtitle_lines", 2))
    cy = y
    for i, it in enumerate(items):
        rh, _, _, subs, _ = list_row(it, w, ml)
        tx = x
        if it.get("leading"):
            k = it["leading"]
            if k == "avatar":
                svg.circle(x + 15, cy + rh / 2, 13, th["fill2"], th["line"], 1.1)
            elif k == "check":
                svg.rect(x + 3, cy + rh / 2 - 8, 16, 16, th["paper"], th["line"],
                         1.3, r=4)
            elif k == "radio":
                svg.circle(x + 11, cy + rh / 2, 8.5, th["paper"], th["line"], 1.3)
            else:
                icon_or_box(svg, k, x + 13, cy + rh / 2, 22,
                            it.get("leading_color") or th["soft"], ctx)
            tx = x + 36
        trail_w = 0
        if it.get("trailing"):
            tl = str(it["trailing"])
            if tl == ">":
                svg.path(f"M{x + w - 10:.1f},{cy + rh / 2 - 4:.1f} "
                         f"l4,4 l-4,4", stroke=th["faint"], sw=1.4)
                trail_w = 18
            else:
                svg.text(x + w, base(cy, 11.5) + (rh - 14) / 2, tl, 11.5,
                         th["soft"], "end", "600")
                trail_w = text_width(tl, 11.5) + 10
        avail = w - (tx - x) - trail_w
        title = it.get("title")
        if title:
            ty = base(cy, 12.5) + (12 if subs else (rh - 15) / 2)
            svg.text(tx, ty, ellipsize(title, 12.5, avail), 12.5, th["ink"],
                     weight="600")
            for j, ln in enumerate(subs):
                svg.text(tx, ty + 17 + j * 15, ln, 11, th["soft"])
        else:
            svg.rect(tx, cy + rh / 2 - 9, min(avail * 0.62, avail), 7,
                     th["fill2"], r=3.5)
            svg.rect(tx, cy + rh / 2 + 3, min(avail * 0.38, avail), 6,
                     th["fill2"], r=3)
        if i < len(items) - 1 and n.get("dividers", True):
            svg.line(tx, cy + rh, x + w, cy + rh, th["line_soft"], 1.0)
        if it.get("id"):
            ctx["rects"][it["id"]] = (x, cy, w, rh)
        cy += rh


def d_card(svg, n, x, y, w, h, ctx):
    th = ctx["th"]
    p = float(n.get("pad", 12))
    # bg を塗ったカードは「押せる／目立たせている」ことが意味を持つ場合に使う
    bg = n.get("bg")
    svg.rect(x, y, w, h, bg or th["paper"], None if bg else th["line"],
             0 if bg else 1.2, r=10)
    cy = y + p
    fg = n.get("fg")
    if n.get("title"):
        svg.text(x + p, base(cy, 12.5), n["title"], 12.5, fg or th["ink"],
                 weight="700")
        cy += 22
    if fg:
        # 中の文字色をまとめて上書きする（1枚のカードだけ反転する用途）
        th = dict(th)
        th["ink"] = th["soft"] = fg
        ctx = dict(ctx, th=th)
    draw_column(svg, n.get("children", []), x + p, cy, w - p * 2, ctx,
                n.get("gap", 10))


def d_row(svg, n, x, y, w, h, ctx):
    ws = row_widths(n, w)
    gap = float(n.get("gap", 10))
    align = n.get("align", "top")
    cx = x
    for i, c in enumerate(n.get("children", [])):
        ch = measure(c, ws[i], ctx)
        cy = y if align == "top" else (
            y + (h - ch) / 2 if align == "center" else y + h - ch)
        draw(svg, c, cx, cy, ws[i], ch, ctx)
        cx += ws[i] + gap


def d_column(svg, n, x, y, w, h, ctx):
    draw_column(svg, n.get("children", []), x, y, w, ctx, n.get("gap", GAP))


def d_icon_chips(svg, n, x, y, w, ctx):
    """丸 + ラベルのチップを横に並べる（カテゴリ・メンバーの選択 UI）。"""
    th = ctx["th"]
    r = ICHIP_D / 2
    on_col = n.get("active_color") or th["accent"]
    rows = ichip_rows(n, w)
    clipped = bool(n.get("scroll"))
    if clipped:
        # 横スクロールする列は右端で切って「まだ続く」ことを見せる
        cid = f"h{ctx['seq']}"
        ctx["seq"] += 1
        svg.clip(cid, x, y - 2, w, ICHIP_ROW + 4)
        svg.gopen(f'clip-path="url(#{cid})"')
    i = 0
    cy = y
    for row in rows:
        cx = x + r
        for it in row:
            on = chip_is_active(n, i, it)
            fill = it.get("color") or (on_col if on else th["faint"])
            svg.circle(cx, cy + r, r, fill)
            if it.get("icon"):
                icon_or_box(svg, it["icon"], cx, cy + r - 4, 17, "#ffffff", ctx)
                svg.text(cx, cy + r + 13, ellipsize(it.get("label", ""), 8.5,
                         ICHIP_D), 8.5, "#ffffff", "middle", "600")
            else:
                svg.text(cx, cy + r + 4, ellipsize(it.get("label", ""), 10,
                         ICHIP_D - 4), 10, "#ffffff", "middle", "600")
            if it.get("id"):
                ctx["rects"][it["id"]] = (cx - r, cy, ICHIP_D, ICHIP_D)
            cx += ICHIP_D + ICHIP_GAP
            i += 1
            if clipped and cx - r > x + w:
                break
        cy += ICHIP_ROW + 6
    if clipped:
        svg.gclose()


def d_chips(svg, n, x, y, w, h, ctx):
    th = ctx["th"]
    if n.get("variant") == "icon":
        d_icon_chips(svg, n, x, y, w, ctx)
        return
    rows, widths = chip_rows(n, w)
    active = n.get("active")
    cy = y
    for row in rows:
        cx = x
        for s in row:
            on = (s == active)
            svg.rect(cx, cy, widths[s], 26,
                     th["accent_soft"] if on else th["paper"],
                     th["accent"] if on else th["line"], 1.2, r=13)
            svg.text(cx + widths[s] / 2, base(cy, 11) + 6, s, 11,
                     th["accent"] if on else th["soft"], "middle", "600")
            cx += widths[s] + 6
        cy += 32


def d_tabs(svg, n, x, y, w, h, ctx):
    th = ctx["th"]
    items = n.get("items", [])
    if not items:
        return
    tw = w / len(items)
    active = n.get("active", 0)
    svg.line(x, y + h, x + w, y + h, th["line_soft"], 1.2)
    for i, s in enumerate(items):
        on = (i == active)
        svg.text(x + tw * i + tw / 2, base(y, 12) + 8,
                 ellipsize(s, 12, tw - 8), 12,
                 th["accent"] if on else th["soft"], "middle",
                 "700" if on else "500")
        if on:
            svg.line(x + tw * i + 10, y + h, x + tw * (i + 1) - 10, y + h,
                     th["accent"], 2.4, cap="round")


def d_segmented(svg, n, x, y, w, h, ctx):
    th = ctx["th"]
    items = n.get("items", [])
    if not items:
        return
    svg.rect(x, y, w, h, th["fill"], th["line"], 1.1, r=8)
    tw = w / len(items)
    active = n.get("active", 0)
    for i, s in enumerate(items):
        on = (i == active)
        if on:
            svg.rect(x + tw * i + 2, y + 2, tw - 4, h - 4, th["paper"],
                     th["line"], 1.0, r=6)
        svg.text(x + tw * i + tw / 2, base(y, 11.5) + (h - 14) / 2,
                 ellipsize(s, 11.5, tw - 8), 11.5,
                 th["ink"] if on else th["soft"], "middle", "600" if on else "400")


def d_divider(svg, n, x, y, w, h, ctx):
    th = ctx["th"]
    if n.get("label"):
        s = n["label"]
        lw = text_width(s, 10.5) + 12
        cx = x + w / 2
        svg.line(x, y + h / 2, cx - lw / 2, y + h / 2, th["line_soft"], 1.1)
        svg.line(cx + lw / 2, y + h / 2, x + w, y + h / 2, th["line_soft"], 1.1)
        svg.text(cx, y + h / 2 + 3.5, s, 10.5, th["faint"], "middle")
    else:
        svg.line(x, y + h / 2, x + w, y + h / 2, th["line_soft"], 1.1)


def d_toggle(svg, n, x, y, w, h, ctx):
    th = ctx["th"]
    cy = y + h / 2
    svg.text(x, cy + 4, ellipsize(n.get("label", ""), 12.5, w - 60), 12.5, th["ink"])
    on = bool(n.get("on"))
    svg.rect(x + w - 40, cy - 11, 40, 22, th["accent"] if on else th["fill2"],
             None if on else th["line"], 1.1, r=11)
    svg.circle(x + w - (13 if on else 27), cy, 8.5, "#ffffff",
               th["line"] if not on else None, 1.0)


def d_check(svg, n, x, y, w, h, ctx):
    th = ctx["th"]
    cy = y + h / 2
    on = bool(n.get("checked"))
    if n.get("shape") == "radio":
        svg.circle(x + 9, cy, 8.5, th["paper"], th["accent"] if on else th["line"], 1.4)
        if on:
            svg.circle(x + 9, cy, 4.5, th["accent"])
    else:
        svg.rect(x + 1, cy - 8, 17, 17, th["accent"] if on else th["paper"],
                 None if on else th["line"], 1.4, r=4)
        if on:
            svg.path(f"M{x + 5.5:.1f},{cy:.1f} l3,3.5 l6.5,-7.5", stroke="#ffffff",
                     sw=1.9)
    svg.text(x + 27, cy + 4, ellipsize(n.get("label", ""), 12.5, w - 34), 12.5,
             th["ink"])


def d_spacer(svg, n, x, y, w, h, ctx):
    pass


def d_table(svg, n, x, y, w, h, ctx):
    th = ctx["th"]
    cols = n.get("columns", [])
    rows = n.get("rows", [])
    if not cols:
        return
    cw = [w * c for c in n["widths"]] if n.get("widths") else [w / len(cols)] * len(cols)
    svg.rect(x, y, w, 26, th["fill"], th["line"], 1.1, r=0)
    cx = x
    for i, c in enumerate(cols):
        svg.text(cx + 8, base(y, 11) + 6, ellipsize(str(c), 11, cw[i] - 12), 11,
                 th["ink"], weight="700")
        cx += cw[i]
    cy = y + 26
    for r in rows:
        cx = x
        for i, c in enumerate(r):
            svg.text(cx + 8, base(cy, 11) + 5, ellipsize(str(c), 11, cw[i] - 12), 11,
                     th["soft"])
            cx += cw[i]
        svg.line(x, cy + 24, x + w, cy + 24, th["line_soft"], 1.0)
        cy += 24
    svg.rect(x, y, w, h, "none", th["line"], 1.1)


def d_notice(svg, n, x, y, w, h, ctx):
    th = ctx["th"]
    warn = n.get("tone") == "warn"
    bg = th["warn_soft"] if warn else th["accent_soft"]
    fg = th["warn"] if warn else th["accent"]
    svg.rect(x, y, w, h, bg, fg, 1.1, r=7)
    svg.circle(x + 15, y + 16, 6.5, "none", fg, 1.3)
    svg.text(x + 15, y + 20, "!" if warn else "i", 10, fg, "middle", "700")
    size = TYPO["caption"][0]
    for i, ln in enumerate(wrap_text(n.get("text", ""), size, w - 34)):
        svg.text(x + 28, base(y, size) + 8 + i * 15, ln, size, th["ink"])


def d_avatar(svg, n, x, y, w, h, ctx):
    th = ctx["th"]
    r = float(n.get("size", 36)) / 2
    svg.circle(x + r, y + r, r, th["fill2"], th["line"], 1.1)
    if n.get("label"):
        svg.text(x + r, y + r + 4, n["label"][:2], 11, th["soft"], "middle", "700")


def d_icon(svg, n, x, y, w, h, ctx):
    """name を指定すると線画で描く。未収録・未指定なら角丸の面で代用する。"""
    th = ctx["th"]
    s = float(n.get("size", 26))
    icon_or_box(svg, n.get("name"), x + s / 2, y + s / 2, s,
                col_of(n, th, "ink"), ctx)
    if n.get("label"):
        svg.text(x + s + 6, y + s / 2 + 4, n["label"], 11, th["soft"])


def d_box(svg, n, x, y, w, h, ctx):
    """任意の領域。ラベルだけ置いて中身は描かないときに使う。"""
    th = ctx["th"]
    svg.rect(x, y, w, h, th["paper"], th["line"], 1.2, r=6,
             dash=n.get("dash", "4 3"))
    if n.get("label"):
        svg.text(x + w / 2, y + h / 2 + 4, n["label"], 11, th["faint"], "middle",
                 "600")


def d_dots(svg, n, x, y, w, h, ctx):
    """ページインジケータ（PageView / TabView のドット）。"""
    th = ctx["th"]
    k = int(n.get("count", 3))
    active = int(n.get("active", 0))
    align = n.get("align", "left")
    tot = sum(18 if i == active else 8 for i in range(k)) + (k - 1) * 6
    cx = x if align == "left" else (
        x + (w - tot) / 2 if align == "center" else x + w - tot)
    for i in range(k):
        bw = 18 if i == active else 8
        svg.rect(cx, y, bw, 8, th["accent"] if i == active else th["fill2"], r=4)
        cx += bw + 6


DRAW = {
    "text": d_text, "filler": d_filler, "button": d_button, "field": d_field,
    "image": d_image, "list": d_list, "card": d_card, "row": d_row,
    "column": d_column, "chips": d_chips, "tabs": d_tabs, "segmented": d_segmented,
    "divider": d_divider, "toggle": d_toggle, "check": d_check, "spacer": d_spacer,
    "table": d_table, "notice": d_notice, "avatar": d_avatar, "icon": d_icon,
    "box": d_box, "dots": d_dots,
}


# ============================================================== 画面（端末枠）

def draw_appbar(svg, ab, x, y, w, ctx):
    th = ctx["th"]
    h = float(ab.get("h", 46))
    svg.rect(x, y, w, h, th["fill"])
    svg.line(x, y + h, x + w, y + h, th["line_soft"], 1.1)
    tx = x + 12
    # leading は配列も可（システムの戻る + 独自ボタン、という並びは実アプリで多い）
    leads = ab.get("leading")
    leads = [] if not leads else (leads if isinstance(leads, list) else [leads])
    lx = x + 20
    for ld in leads:
        k = ld if isinstance(ld, str) else ld.get("icon", "chevron-left")
        icon_or_box(svg, k, lx, y + h / 2, 20, th["ink"], ctx)
        if isinstance(ld, dict) and ld.get("id"):
            ctx["rects"][ld["id"]] = (lx - 14, y + h / 2 - 14, 28, 28)
        lx += 28
        tx = lx + 8
    ax = x + w - 12
    for a in reversed(ab.get("actions", [])):
        # 文字列 → 1文字ならアイコン扱い、それ以上はテキストボタン。
        # {"icon": "...", "id": "..."} / {"label": "...", "id": "..."} も可。
        a = a if isinstance(a, dict) else (
            {"icon": a} if (len(a) <= 2 or has_icon(a)) else {"label": a})
        if a.get("label"):
            aw = text_width(a["label"], 11.5) + 4
            svg.text(ax, y + h / 2 + 4, a["label"], 11.5,
                     a.get("fg") or th["accent"], "end", "600")
            box = (ax - aw, y + h / 2 - 12, aw, 24)
            ax -= aw + 10
        else:
            icon_or_box(svg, a.get("icon"), ax - 11, y + h / 2, 20,
                        a.get("fg") or th["ink"], ctx)
            box = (ax - 24, y + h / 2 - 13, 26, 26)
            ax -= 30
        if a.get("id"):
            ctx["rects"][a["id"]] = box
    title = ab.get("title", "")
    align = ab.get("align", "left")
    # large: iOS の .navigationTitle 既定 / Material の large app bar。
    # ツールバーの下に大きな見出しが1行分ぶら下がる。
    if ab.get("title_style") == "large":
        lh = float(ab.get("title_h", 40))
        svg.text(x + PAD, y + h + lh * 0.72, ellipsize(title, 23, w - PAD * 2),
                 23, th["ink"], weight="700")
        if ab.get("id"):
            ctx["rects"][ab["id"]] = (x, y, w, h + lh)
        return h + lh
    avail = (ax - tx) if align == "left" else w - 80
    if align == "center":
        svg.text(x + w / 2, y + h / 2 + 5, ellipsize(title, 13.5, avail), 13.5,
                 th["ink"], "middle", "700")
    else:
        svg.text(tx, y + h / 2 + 5, ellipsize(title, 13.5, max(avail, 40)), 13.5,
                 th["ink"], weight="700")
    if ab.get("id"):
        ctx["rects"][ab["id"]] = (x, y, w, h)
    return h


def measure_bottom(b, w, ctx):
    if not b:
        return 0.0
    if b.get("type", "nav") == "nav":
        return float(b.get("h", 52))
    _, tot = measure_column(b.get("children", []), w - PAD * 2, ctx, 8)
    return tot + 20


def draw_bottom(svg, b, x, y, w, ctx):
    """画面下部：タブバー or ボタン列。y は下端。戻り値は高さ。"""
    th = ctx["th"]
    kind = b.get("type", "nav")
    if kind == "nav":
        h = float(b.get("h", 52))
        top = y - h
        svg.rect(x, top, w, h, th["paper"])
        svg.line(x, top, x + w, top, th["line_soft"], 1.1)
        items = b.get("items", [])
        active = b.get("active", 0)
        if items:
            tw = w / len(items)
            for i, s in enumerate(items):
                it = s if isinstance(s, dict) else {"label": s}
                on = (i == active)
                cx = x + tw * i + tw / 2
                fg = th["accent"] if on else th["soft"]
                if it.get("icon"):
                    icon_or_box(svg, it["icon"], cx, top + 19, 20, fg, ctx)
                else:
                    svg.rect(cx - 9, top + 10, 18, 18,
                             th["accent_soft"] if on else th["fill2"],
                             th["accent"] if on else th["line"], 1.1, r=5)
                svg.text(cx, top + 42, ellipsize(it.get("label", ""), 9.5, tw - 4),
                         9.5, fg, "middle", "700" if on else "400")
                nid = it.get("id") or (b["ids"][i] if b.get("ids")
                                       and i < len(b["ids"]) else None)
                if nid:
                    ctx["rects"][nid] = (x + tw * i, top, tw, h)
    else:  # buttons
        kids = b.get("children", [])
        inner = w - PAD * 2
        hs, tot = measure_column(kids, inner, ctx, 8)
        h = tot + 20
        top = y - h
        svg.rect(x, top, w, h, th["paper"])
        svg.line(x, top, x + w, top, th["line_soft"], 1.1)
        draw_column(svg, kids, x + PAD, top + 10, inner, ctx, 8)
    if b.get("id"):
        ctx["rects"][b["id"]] = (x, y - h, w, h)
    return h


def draw_overlay(svg, ov, x, y, w, h, ctx):
    """ダイアログ／ボトムシート／トースト。画面の上に重ねる。"""
    th = ctx["th"]
    kind = ov.get("type", "dialog")
    if kind != "toast":   # トーストは背面を暗くしない
        svg.rect(x, y, w, h, "#0b1020", opacity=0.28)
    if kind == "toast":
        tw = w - 40
        th_ = 34
        tx, ty = x + 20, y + h - 70
        svg.rect(tx, ty, tw, th_, "#2b3240", r=8)
        svg.text(tx + 12, ty + th_ / 2 + 4, ellipsize(ov.get("title", ""), 11.5,
                 tw - 24), 11.5, "#ffffff")
        return
    kids = ov.get("children", [])
    if kind == "sheet":
        bw = w
        inner = bw - PAD * 2
        head = 30 + (22 if ov.get("title") else 0)
        _, tot = measure_column(kids, inner, ctx, 10)
        bh = min(head + tot + 18, h - 40)
        bx, by = x, y + h - bh
        svg.rect(bx, by, bw, bh + 12, th["paper"], th["line"], 1.2, r=14)
        svg.rect(bx + bw / 2 - 18, by + 9, 36, 4, th["fill2"], r=2)
        cy = by + 22
    else:
        bw = w - 44
        inner = bw - 18 * 2
        head = 18 + (24 if ov.get("title") else 0)
        _, tot = measure_column(kids, inner, ctx, 10)
        bh = head + tot + 18
        bx, by = x + 22, y + (h - bh) / 2
        svg.rect(bx, by, bw, bh, th["paper"], th["line"], 1.2, r=12)
        cy = by + 18
        inner_x = bx + 18
    if kind == "sheet":
        inner_x = bx + PAD
    if ov.get("title"):
        svg.text(inner_x, base(cy, 13), ov["title"], 13, th["ink"], weight="700")
        cy += 24
    draw_column(svg, kids, inner_x, cy, inner, ctx, 10)
    if ov.get("id"):
        ctx["rects"][ov["id"]] = (bx, by, bw, bh)


def draw_screen(svg, sc, x, y, dev, ctx):
    """端末枠を含む 1 画面を描く。戻り値は (外形幅, 外形高さ)。"""
    th = ctx["th"]
    bz = dev["bezel"]
    ow = dev["w"] + bz * 2
    oh = dev["h"] + bz * 2
    # 外枠
    svg.rect(x, y, ow, oh, th["paper"], th["line"], 1.6, r=dev["r"])
    ix, iy, iw, ih = x + bz, y + bz, dev["w"], dev["h"]
    # 画面の中身はすべて角丸の内側でクリップする（下部バーやモーダルの角がはみ出さない）
    scid = f"s{ctx['seq']}"
    ctx["seq"] += 1
    svg.clip(scid, ix, iy, iw, ih, r=max(dev["r"] - bz, 0))
    svg.gopen(f'clip-path="url(#{scid})"')
    svg.rect(ix, iy, iw, ih, sc.get("bg", th["paper"]))
    top = iy
    if dev.get("browser"):
        svg.rect(ix, iy, iw, 26, th["fill"])
        for i in range(3):
            svg.circle(ix + 14 + i * 12, iy + 13, 3.5, th["line"])
        svg.rect(ix + 58, iy + 6, iw - 74, 14, th["paper"], th["line"], 1.0, r=7)
        if sc.get("url"):
            svg.text(ix + 66, iy + 16.5, ellipsize(sc["url"], 9.5, iw - 92), 9.5,
                     th["faint"])
        svg.line(ix, iy + 26, ix + iw, iy + 26, th["line_soft"], 1.1)
        top += 26
    elif dev.get("status"):
        svg.text(ix + 12, top + 15, sc.get("time", "9:41"), 9.5, th["soft"],
                 weight="700")
        for i, bw in enumerate((10, 12, 16)):
            svg.rect(ix + iw - 44 + i * 14, top + 8 + (16 - bw) / 2, 10, bw / 1.6,
                     th["line"], r=1.5)
        top += 22

    if sc.get("appbar"):
        top += draw_appbar(svg, sc["appbar"], ix, top, iw, ctx)

    bottom_h = measure_bottom(sc.get("bottom"), iw, ctx)

    body_top = top + 10
    body_h = (iy + ih - bottom_h) - body_top - 10
    inner = iw - PAD * 2
    body = sc.get("body", [])
    # 本文は画面内でクリップする（はみ出しは「スクロールで続く」表現になる）
    cid = f"c{ctx['seq']}"
    ctx["seq"] += 1
    svg.clip(cid, ix, top, iw, (iy + ih - bottom_h) - top)
    svg.gopen(f'clip-path="url(#{cid})"')
    _, need = measure_column(body, inner, ctx, sc.get("gap", GAP))
    draw_column(svg, body, ix + PAD, body_top, inner, ctx,
                sc.get("gap", GAP), avail=body_h)
    svg.gclose()
    # scroll: true でも黙らせない。下端でちょうど要素が半分に切れると
    # 「スクロールで続く」ではなく描画崩れに見えるので、必ず px 数を知らせる。
    if need > body_h + 1:
        over = need - body_h
        nm = sc.get("name") or "画面"
        ctx["warn"].append(
            f"{nm}: 本文が {over:.0f}px 収まらず下端で切れています"
            "（scroll 指定済み。最後の要素が途中で切れていないか目視する）"
            if sc.get("scroll") else
            f"{nm}: 本文が {over:.0f}px はみ出しています"
            "（要素を削るか scroll: true を指定）")
    if sc.get("bottom"):
        draw_bottom(svg, sc["bottom"], ix, iy + ih, iw, ctx)

    if sc.get("fab"):
        f = sc["fab"] if isinstance(sc["fab"], dict) else {}
        r = 22
        cx, cy = ix + iw - 22 - r, iy + ih - bottom_h - 18 - r
        svg.circle(cx, cy, r, f.get("bg") or th["accent"])
        icon_or_box(svg, f.get("icon", "plus"), cx, cy, 22,
                    f.get("fg") or "#ffffff", ctx)
        if f.get("id"):
            ctx["rects"][f["id"]] = (cx - r, cy - r, r * 2, r * 2)

    if sc.get("overlay"):
        draw_overlay(svg, sc["overlay"], ix, iy, iw, ih, ctx)

    # スクロールで下に続くことを示す破線
    if sc.get("scroll"):
        svg.line(ix + 10, iy + ih - bottom_h - 5, ix + iw - 10,
                 iy + ih - bottom_h - 5, th["line"], 1.2, dash="3 4")
    svg.gclose()
    return ow, oh


# ================================================================== 注釈

def draw_callouts(svg, anns, ctx, fx, fy, fw, fh):
    """枠の外（右の余白）に番号バッジを並べ、引き出し線で要素とつなぐ。

    要素の上にバッジを重ねると中身が隠れるので、必ず枠外に出す。
    """
    th = ctx["th"]
    groups = {"right": [], "left": []}
    for a in anns:
        rect = ctx["rects"].get(a.get("target"))
        if rect is None:
            raise SystemExit(f"annotations の target が見つかりません: {a.get('target')}")
        x, y, w, h = rect
        side = a.get("side", "right")
        # 枠からはみ出した要素（クリップされている）は枠内に丸める
        sy = min(max(y + h / 2, fy + 8), fy + fh - 8)
        ex = min(x + w, fx + fw - 4) if side == "right" else max(x, fx + 4)
        groups[side].append([a, ex, sy, sy])

    for side, items in groups.items():
        items.sort(key=lambda t: t[2])
        prev = -1e9   # バッジ同士が重ならないよう下方向へずらす
        for it in items:
            it[3] = max(it[2], prev + 23)
            prev = it[3]
        if side == "right":
            gx, mx, inner = fx + fw + 20, fx + fw + 8, -10
        else:
            gx, mx, inner = fx - 20, fx - 8, 10
        for a, ex, sy, by in items:
            # 遷移（to つき）は色を変えて区別する
            col = th["nav"] if a.get("to") else th["callout"]
            svg.path(f"M{ex:.1f},{sy:.1f} H{mx:.1f} V{by:.1f} H{gx + inner:.1f}",
                     stroke=col, sw=1.0)
            svg.circle(ex, sy, 2.0, col)
            if a.get("to"):
                svg.rect(gx - 9.5, by - 9.5, 19, 19, col, r=5)
            else:
                svg.circle(gx, by, 9.5, col)
            svg.text(gx, by + 3.8, str(a["n"]), 11, "#ffffff", "middle", "700")


def legend_height(anns, w):
    h = 0.0
    for a in anns:
        h += 15.5 * len(wrap_text(legend_text(a), 10.5, w - 22)) + 5
    return h


def draw_connector(svg, letter, cx, y, h, ctx, mode):
    """画面の続きを示す記号。

    mode="out" … 枠の下。枠から下向きの矢印が出て、その先にアルファベットのバッジ。
    mode="in"  … 枠の上。アルファベットのバッジから下向きの矢印が枠へ伸びる。
    """
    th = ctx["th"]
    col = th["ink"]
    r = 9.5
    if mode == "out":
        svg.line(cx, y + 2, cx, y + 15, col, 1.5, cap="round")
        svg.path(f"M{cx - 4.5:.1f},{y + 11:.1f} L{cx:.1f},{y + 16:.1f} "
                 f"L{cx + 4.5:.1f},{y + 11:.1f}", stroke=col, sw=1.5)
        by = y + 16 + r + 3
    else:
        by = y + r + 1
        svg.line(cx, by + r, cx, y + h - 1, col, 1.5, cap="round")
        svg.path(f"M{cx - 4.5:.1f},{y + h - 6:.1f} L{cx:.1f},{y + h - 1:.1f} "
                 f"L{cx + 4.5:.1f},{y + h - 6:.1f}", stroke=col, sw=1.5)
    svg.circle(cx, by, r, th["paper"], col, 1.6)
    svg.text(cx, by + 4, letter, 12, col, "middle", "700")


def legend_text(a):
    return (f"→ {a['to']}：{a.get('text', '')}" if a.get("to")
            else a.get("text", ""))


def draw_legend(svg, anns, x, y, w, ctx):
    th = ctx["th"]
    cy = y
    for a in anns:
        col = th["nav"] if a.get("to") else th["callout"]
        if a.get("to"):
            svg.rect(x + 0.5, cy, 15, 15, col, r=4)
        else:
            svg.circle(x + 8, cy + 7, 7.5, col)
        svg.text(x + 8, cy + 10.5, str(a["n"]), 9, "#ffffff", "middle", "700")
        lines = wrap_text(legend_text(a), 10.5, w - 22)
        for i, ln in enumerate(lines):
            svg.text(x + 22, cy + 11 + i * 15.5, ln, 10.5, th["ink"])
        cy += 15.5 * len(lines) + 5
    return cy - y


# ============================================================== キャンバス

def walk_nodes(node, out):
    """screen 以下のノードを再帰的に集める（条件の抽出用）。"""
    if isinstance(node, dict):
        out.append(node)
        ld = node.get("leading")
        if isinstance(ld, dict):
            out.append(ld)
        elif isinstance(ld, list):
            out.extend(e for e in ld if isinstance(e, dict))
        for k in ("children", "body", "items", "actions"):
            for c in node.get(k, []) or []:
                walk_nodes(c, out)
    elif isinstance(node, list):
        for c in node:
            walk_nodes(c, out)
    return out


def conditions_of(sc):
    """表示条件・活性条件が書かれた要素を拾う。

    `show_if` … その条件を満たすときだけ表示される
    `enable_if` … 表示はされるが、その条件を満たさないと非活性
    """
    rows = []
    seen = set()
    for n in walk_nodes(sc.get("body", []), []) + \
            walk_nodes([sc.get("appbar"), sc.get("bottom"), sc.get("overlay")], []):
        if not isinstance(n, dict):
            continue
        if not (n.get("show_if") or n.get("enable_if")):
            continue
        key = id(n)
        if key in seen:
            continue
        seen.add(key)
        name = (n.get("id") or n.get("label") or n.get("title")
                or n.get("text") or n.get("icon") or n.get("type", ""))
        rows.append((name, n.get("show_if", "—"), n.get("enable_if", "—")))
    for a in sc.get("actions_cond", []):
        rows.append((a.get("target", ""), a.get("show_if", "—"),
                     a.get("enable_if", "—")))
    return rows


def write_markdown(spec, path, svg_name):
    """図に載せない文言（見出し・キャプション・凡例・注記）を Markdown に書き出す。"""
    screens = spec.get("screens") or [spec]
    L = []
    if spec.get("title"):
        L.append(f"# {spec['title']}")
        L.append("")
    if spec.get("subtitle"):
        L.append(f"> {spec['subtitle']}")
        L.append("")
    L.append(f"![{spec.get('title', '画面ラフ画')}]({svg_name})")
    L.append("")
    multi = len(screens) > 1
    # 続き記号（A, B, C…）の割り当ては図と同じ規則
    cont_out, cont_in, li = [None] * len(screens), [None] * len(screens), 0
    for i, sc in enumerate(screens):
        if sc.get("continues"):
            letter = sc["continues"] if isinstance(sc["continues"], str) \
                else chr(ord("A") + li)
            li += 1
            cont_out[i] = letter
            if i + 1 < len(screens):
                cont_in[i + 1] = letter
    for i, sc in enumerate(screens):
        if multi or sc.get("name") or sc.get("step"):
            num = sc.get("step") or str(i + 1)
            L.append(f"## {num}. {sc.get('name', '画面')}")
            L.append("")
        if cont_in[i]:
            L.append(f"**{cont_in[i]}** の続き（前の枠を下へスクロールした状態）")
            L.append("")
        if sc.get("arrow"):
            L.append(f"前の画面からの遷移：**{sc['arrow']}**")
            L.append("")
        if sc.get("caption"):
            L.append(sc["caption"])
            L.append("")
        anns = sc.get("annotations", [])
        if anns:
            nav = any(a.get("to") for a in anns)
            if nav:
                L.append("| No. | 対象 | 遷移先 | 説明 |")
                L.append("|---|---|---|---|")
            else:
                L.append("| No. | 対象 | 説明 |")
                L.append("|---|---|---|")
            for a in anns:
                cells = [str(a["n"]), f"`{a.get('target', '')}`"]
                if nav:
                    cells.append(a.get("to", "—"))
                cells.append(a.get("text", ""))
                L.append("| " + " | ".join(cells) + " |")
            L.append("")
        conds = conditions_of(sc)
        if conds:
            L.append("**表示・活性条件**")
            L.append("")
            L.append("| 対象 | 表示条件 | 活性条件 |")
            L.append("|---|---|---|")
            for name, show, enable in conds:
                L.append(f"| {name} | {show} | {enable} |")
            L.append("")
        if cont_out[i]:
            L.append(f"↓ この画面はさらに下に続く（**{cont_out[i]}**）")
            L.append("")
    if spec.get("notes"):
        L.append("## 注記")
        L.append("")
        for s in spec["notes"]:
            L.append(f"- {s}")
        L.append("")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(L))
    print(f"wrote {path}")


def main():
    ap = argparse.ArgumentParser(description="UI ラフ画を SVG で生成する")
    ap.add_argument("spec")
    ap.add_argument("-o", "--out", default=None)
    ap.add_argument("--md", nargs="?", const="", default=None,
                    help="文言を Markdown に分離する（図には UI と採番だけ残る）。"
                         "パス省略時は出力 SVG と同名の .md")
    args = ap.parse_args()

    spec = load_spec(args.spec)
    fig = args.md is not None   # 図から文言を外すか
    th = load_theme(spec)
    dev = dict(DEVICES[spec.get("device", "phone")])
    if spec.get("size"):
        dev["w"], dev["h"] = spec["size"]

    screens = spec.get("screens") or [spec]
    ow = dev["w"] + dev["bezel"] * 2
    oh = dev["h"] + dev["bezel"] * 2
    margin = 26
    gap = 64 if spec.get("flow") else 32

    # 注釈がある画面は枠の外にバッジ用の余白を取る（side ごと）
    sides = [a.get("side", "right")
             for sc in screens for a in sc.get("annotations", [])]
    gut_l = GUTTER if "left" in sides else 0
    gut_r = GUTTER if "right" in sides else 0
    cw = gut_l + ow + gut_r

    # 事前に各画面の見出し／キャプション／凡例の高さを測る
    # 続き記号：continues を書いた画面から A, B, C… を順に振り、次の画面が受ける
    warns = []
    cont_out = [None] * len(screens)
    cont_in = [None] * len(screens)
    li = 0
    for i, sc in enumerate(screens):
        c = sc.get("continues")
        if not c:
            continue
        letter = c if isinstance(c, str) else chr(ord("A") + li)
        li += 1
        cont_out[i] = letter
        if i + 1 < len(screens):
            cont_in[i + 1] = letter
        else:
            warns.append(f"最後の画面に continues が付いています（続き先がありません）: "
                         f"{sc.get('name') or i + 1}")
    out_h = CONT_OUT if any(cont_out) else 0
    in_h = CONT_IN if any(cont_in) else 0

    tw_ = ow + gut_r      # 見出し・キャプション・凡例の折り返し幅
    head_h, cap_h, leg_h = [], [], []
    for sc in screens:
        # --md では枠の上は採番バッジだけ残し、画面名・キャプション・凡例は外す
        head_h.append(22 if (sc.get("step") or (sc.get("name") and not fig)) else 0)
        cap_h.append(0 if fig or not sc.get("caption")
                     else 15.5 * len(wrap_text(sc["caption"], 10.5, tw_)) + 8)
        leg_h.append(0 if fig or not sc.get("annotations")
                     else legend_height(sc["annotations"], tw_) + 8)

    title_h = 34 if (spec.get("title") and not fig) else 0
    notes = [] if fig else spec.get("notes", [])
    # 枠の上端が全画面で揃うよう、見出しと続き記号は最大値で場所を取る
    head_top = max(head_h)
    band = head_top + in_h + oh + out_h
    col_h = band + max(cap_h[i] + leg_h[i] for i in range(len(screens)))
    width = margin * 2 + cw * len(screens) + gap * (len(screens) - 1)
    notes_h = 0
    if notes:
        notes_h = 10 + sum(15.5 * len(wrap_text(s, 10.5, width - margin * 2 - 12))
                           for s in notes)
    height = margin * 2 + title_h + col_h + notes_h

    svg = SVG(width, height, th, sketch=(spec.get("style") == "sketch"))
    y0 = margin
    if title_h:
        svg.text(margin, base(y0, 16), spec["title"], 16, th["ink"], weight="700")
        if spec.get("subtitle"):
            svg.text(margin + text_width(spec["title"], 16) + 12, base(y0, 11) + 3,
                     spec["subtitle"], 11, th["soft"])
        y0 += title_h

    x = margin
    for i, sc in enumerate(screens):
        ctx = {"th": th, "rects": {}, "seq": i * 100, "warn": warns}
        y = y0
        fx = x + gut_l
        if head_h[i]:
            label = "" if fig else sc.get("name", "")
            tx = fx
            if sc.get("step"):
                sw_ = text_width(str(sc["step"]), 10) + 16
                svg.rect(fx, y, sw_, 17, th["accent"], r=8.5)
                svg.text(fx + sw_ / 2, y + 12, str(sc["step"]), 10, "#ffffff",
                         "middle", "700")
                tx = fx + sw_ + 8
            if label:
                svg.text(tx, y + 13, ellipsize(label, 12.5, tw_ - (tx - fx)), 12.5,
                         th["ink"], weight="700")
        y = y0 + head_top
        if cont_in[i]:
            draw_connector(svg, cont_in[i], fx + ow / 2, y, in_h, ctx, "in")
        y += in_h
        draw_screen(svg, sc, fx, y, dev, ctx)
        if sc.get("annotations"):
            draw_callouts(svg, sc["annotations"], ctx, fx, y, ow, oh)
        y += oh
        if cont_out[i]:
            draw_connector(svg, cont_out[i], fx + ow / 2, y, out_h, ctx, "out")
        y += out_h
        if cap_h[i]:
            y += 8
            for j, ln in enumerate(wrap_text(sc["caption"], 10.5, tw_)):
                svg.text(fx, y + j * 15.5 + 8, ln, 10.5, th["soft"])
            y += cap_h[i] - 8
        if leg_h[i]:
            y += 8
            draw_legend(svg, sc["annotations"], fx, y, tw_, ctx)

        # 画面遷移の矢印
        if spec.get("flow") and i < len(screens) - 1:
            ax = x + cw + 12
            ay = y0 + head_top + in_h + oh / 2
            svg.line(ax, ay, ax + gap - 26, ay, th["faint"], 1.6, cap="round")
            svg.path(f"M{ax + gap - 32:.1f},{ay - 5:.1f} l6,5 l-6,5",
                     stroke=th["faint"], sw=1.6)
            lab = None if fig else screens[i + 1].get("arrow")
            if lab:
                svg.text(ax + (gap - 26) / 2, ay - 9,
                         ellipsize(lab, 9.5, gap - 18), 9.5, th["soft"], "middle",
                         "600")
        x += cw + gap

    if notes:
        ny = margin + title_h + col_h + 10
        for s in notes:
            for ln in wrap_text(s, 10.5, width - margin * 2 - 12):
                svg.text(margin, ny + 10, ln, 10.5, th["soft"])
                ny += 15.5

    out = args.out or "sketch.svg"
    write_svg(svg, out, spec.get("title"))
    if fig:
        md = args.md or (out[:-4] if out.endswith(".svg") else out) + ".md"
        write_markdown(spec, md, os.path.basename(out))
    for w_ in warns:
        print(f"⚠️  {w_}", file=sys.stderr)


if __name__ == "__main__":
    main()
