#!/usr/bin/env python3
"""ラフ画レンダラの共通部品：SVG 出力、文字幅計算、テーマ。

Python 標準ライブラリのみ。render_sketch.py から import して使う。
"""

import json
import unicodedata

# ---------------------------------------------------------------- テーマ

THEME = {
    "ink": "#1f2328",        # 本文・見出し
    "soft": "#6b7280",       # 補足文
    "faint": "#9aa3af",      # プレースホルダ文字
    "line": "#c3cad4",       # 主要な枠線
    "line_soft": "#e3e7ed",  # 区切り線
    "fill": "#f4f5f7",       # 面（入力欄・カード）
    "fill2": "#e8eaef",      # 面（濃いめ・画像プレースホルダ）
    "accent": "#3f6bd8",     # 操作要素・強調
    "accent_soft": "#e7edfb",
    "warn": "#b4700f",
    "warn_soft": "#fbf1de",
    "paper": "#ffffff",
    "canvas": "#ffffff",
    "callout": "#d1483b",    # 引き出し線・番号（説明）
    "nav": "#2b7a6f",        # 引き出し線・番号（画面遷移）
    "font": "-apple-system, BlinkMacSystemFont, 'Hiragino Sans', "
            "'Noto Sans JP', 'Yu Gothic', 'Segoe UI', sans-serif",
}

# 文字サイズ（variant -> (size, weight, line-height)）
TYPO = {
    "h1": (17.0, "700", 24.0),
    "h2": (14.5, "700", 21.0),
    "body": (12.5, "400", 19.0),
    "label": (11.0, "600", 16.0),
    "caption": (10.5, "400", 15.5),
}


def load_theme(spec):
    """spec の accent / style を反映したテーマを返す。"""
    th = dict(THEME)
    if spec.get("accent"):
        th["accent"] = spec["accent"]
        th["accent_soft"] = spec.get("accent_soft", "#eef2fc")
    return th


# ------------------------------------------------------------ 文字幅計算

def _is_wide(ch):
    return unicodedata.east_asian_width(ch) in ("W", "F")


def text_width(s, size):
    """おおよその描画幅。全角=1.0em、半角=0.52em で近似する。"""
    w = 0.0
    for ch in s:
        w += size * (1.0 if _is_wide(ch) else 0.52)
    return w


# 行頭に来てはいけない文字（行頭禁則）。直前のトークンにぶら下げる。
_NO_LINE_START = "、。，．・：；？！）］｝」』〉》〕｣…ー々"


def _tokens(s):
    """CJK は1文字、ASCII は単語単位で折り返し候補に分ける。

    句読点や閉じ括弧は直前のトークンにくっつけて、行頭に落ちないようにする
    （「〜します」「。」のように句点だけが次行に残るのを防ぐ）。
    """
    out, buf = [], ""
    for ch in s:
        if _is_wide(ch) or ch in "、。」）・":
            if buf:
                out.append(buf)
                buf = ""
            if ch in _NO_LINE_START and out:
                out[-1] += ch
            else:
                out.append(ch)
        elif ch == " ":
            if buf:
                out.append(buf)
                buf = ""
            out.append(" ")
        elif ch in _NO_LINE_START and not buf and out:
            out[-1] += ch
        else:
            buf += ch
    if buf:
        out.append(buf)
    return out


def wrap_text(s, size, maxw, max_lines=None):
    """maxw に収まるよう折り返した行のリストを返す。溢れた分は … で丸める。"""
    lines, cur = [], ""
    for tk in _tokens(s):
        cand = cur + tk
        if cur and text_width(cand, size) > maxw:
            lines.append(cur.rstrip())
            cur = "" if tk == " " else tk
        else:
            cur = cand
    if cur.strip():
        lines.append(cur.rstrip())
    if not lines:
        lines = [""]
    if max_lines and len(lines) > max_lines:
        lines = lines[:max_lines]
        last = lines[-1]
        while last and text_width(last + "…", size) > maxw:
            last = last[:-1]
        lines[-1] = last + "…"
    return lines


def ellipsize(s, size, maxw):
    """1行に収める。溢れたら末尾を … にする。"""
    if text_width(s, size) <= maxw:
        return s
    out = s
    while out and text_width(out + "…", size) > maxw:
        out = out[:-1]
    return out + "…"


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


# ------------------------------------------------------------ SVG ビルダ

class SVG:
    """必要最小限の SVG 組み立て。座標系は 1 単位 = 1px。"""

    def __init__(self, width, height, theme, background=None, sketch=False):
        self.w = width
        self.h = height
        self.th = theme
        self.sketch = sketch
        self.parts = []
        bg = background if background is not None else theme["canvas"]
        if bg:
            self.parts.append(
                f'<rect x="0" y="0" width="{width}" height="{height}" fill="{bg}"/>')

    # -- 図形 -------------------------------------------------------

    def rect(self, x, y, w, h, fill="none", stroke=None, sw=1.3, r=0, dash=None,
             opacity=None):
        a = [f'x="{x:.1f}"', f'y="{y:.1f}"', f'width="{max(w, 0):.1f}"',
             f'height="{max(h, 0):.1f}"', f'fill="{fill}"']
        if r:
            a.append(f'rx="{r:.1f}"')
        if stroke:
            a += [f'stroke="{stroke}"', f'stroke-width="{sw}"']
            if dash:
                a.append(f'stroke-dasharray="{dash}"')
        if opacity is not None:
            a.append(f'opacity="{opacity}"')
        self.parts.append(f'<rect {" ".join(a)}/>')
        if self.sketch and stroke:
            # 手描き感：わずかにずらした薄い二重線
            self.parts.append(
                f'<rect x="{x + 0.9:.1f}" y="{y + 0.7:.1f}" width="{max(w, 0):.1f}" '
                f'height="{max(h, 0):.1f}" rx="{r:.1f}" fill="none" '
                f'stroke="{stroke}" stroke-width="{sw}" opacity="0.32"/>')

    def line(self, x1, y1, x2, y2, stroke, sw=1.2, dash=None, cap="butt",
             opacity=None):
        a = [f'x1="{x1:.1f}"', f'y1="{y1:.1f}"', f'x2="{x2:.1f}"',
             f'y2="{y2:.1f}"', f'stroke="{stroke}"', f'stroke-width="{sw}"',
             f'stroke-linecap="{cap}"']
        if dash:
            a.append(f'stroke-dasharray="{dash}"')
        if opacity is not None:
            a.append(f'opacity="{opacity}"')
        self.parts.append(f'<line {" ".join(a)}/>')

    def circle(self, cx, cy, r, fill="none", stroke=None, sw=1.3):
        a = [f'cx="{cx:.1f}"', f'cy="{cy:.1f}"', f'r="{r:.1f}"', f'fill="{fill}"']
        if stroke:
            a += [f'stroke="{stroke}"', f'stroke-width="{sw}"']
        self.parts.append(f'<circle {" ".join(a)}/>')

    def path(self, d, fill="none", stroke=None, sw=1.3, dash=None, cap="round"):
        a = [f'd="{d}"', f'fill="{fill}"']
        if stroke:
            a += [f'stroke="{stroke}"', f'stroke-width="{sw}"',
                  f'stroke-linecap="{cap}"', 'stroke-linejoin="round"']
        if dash:
            a.append(f'stroke-dasharray="{dash}"')
        self.parts.append(f'<path {" ".join(a)}/>')

    # -- グループ / クリップ ----------------------------------------

    def clip(self, cid, x, y, w, h, r=0):
        self.parts.append(
            f'<defs><clipPath id="{cid}"><rect x="{x:.1f}" y="{y:.1f}" '
            f'width="{max(w, 0):.1f}" height="{max(h, 0):.1f}" rx="{r:.1f}"/>'
            f'</clipPath></defs>')

    def gopen(self, attrs=""):
        self.parts.append(f"<g {attrs}>")

    def gclose(self):
        self.parts.append("</g>")

    # -- 文字 -------------------------------------------------------

    def text(self, x, y, s, size=12.5, fill=None, anchor="start", weight="400",
             opacity=None, strike=False):
        """y はベースライン。strike=True で取り消し線（済み・無効の表現）。"""
        fill = fill or self.th["ink"]
        a = [f'x="{x:.1f}"', f'y="{y:.1f}"', f'font-size="{size}"',
             f'fill="{fill}"', f'font-family="{self.th["font"]}"',
             f'font-weight="{weight}"']
        if anchor != "start":
            a.append(f'text-anchor="{anchor}"')
        if opacity is not None:
            a.append(f'opacity="{opacity}"')
        if strike:
            a.append('text-decoration="line-through"')
        self.parts.append(f'<text {" ".join(a)}>{esc(s)}</text>')

    def para(self, x, y, s, maxw, size=12.5, fill=None, weight="400", lh=None,
             anchor="start", max_lines=None):
        """折り返し付きテキスト。y は1行目のベースライン。戻り値は消費した高さ。"""
        lh = lh or size * 1.5
        lines = wrap_text(s, size, maxw, max_lines)
        for i, ln in enumerate(lines):
            self.text(x, y + i * lh, ln, size, fill, anchor, weight)
        return lh * len(lines)

    # -- 出力 -------------------------------------------------------

    def tostring(self, title=None):
        head = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w:.0f}" '
                f'height="{self.h:.0f}" viewBox="0 0 {self.w:.0f} {self.h:.0f}">')
        t = f"<title>{esc(title)}</title>" if title else ""
        return head + t + "".join(self.parts) + "</svg>"


def write_svg(svg, path, title=None):
    with open(path, "w", encoding="utf-8") as f:
        f.write(svg.tostring(title))
    print(f"wrote {path}  ({svg.w:.0f}x{svg.h:.0f})")


def load_spec(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)
