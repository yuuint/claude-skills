"""地図生成の共通処理：Web メルカトル投影・SVG 組み立て・データ取得。

標準ライブラリのみで動く（Python 3.8+）。外部パッケージは一切不要。
"""

import json
import math
import os
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

CACHE_DIR = Path(os.environ.get("TRIP_MAP_CACHE", Path.home() / ".cache" / "trip-map"))
UA = "trip-map/1.0 (https://github.com/yuuint/claude-skills)"

# proposal.css と揃えた配色
C = {
    "ink": "#1a2330",
    "soft": "#55616f",
    "faint": "#8b95a1",
    "accent": "#0f4c81",
    "accent_sub": "#2e7d9a",
    "land": "#eaeef2",
    "coast": "#93a7ba",
    "line": "#d8dee6",
    "todo": "#c62828",
    "sea": "#f7fafc",
    "paper": "#ffffff",
}


# --- 投影 -------------------------------------------------------------------

def mercator(lon, lat):
    """経緯度 → Web メルカトルの平面座標（単位は任意）。"""
    lat = max(min(lat, 85.0), -85.0)
    return math.radians(lon), math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))


class Projector:
    """bbox [west, south, east, north] を width×height の矩形に収める。"""

    def __init__(self, bbox, width, height, pad=16):
        self.bbox = bbox
        self.width, self.height = width, height
        w, s, e, n = bbox
        x0, y0 = mercator(w, s)
        x1, y1 = mercator(e, n)
        self.x0, self.y0, self.x1, self.y1 = x0, y0, x1, y1
        dx, dy = (x1 - x0) or 1e-9, (y1 - y0) or 1e-9
        self.scale = min((width - 2 * pad) / dx, (height - 2 * pad) / dy)
        # 余った側を中央に寄せる
        self.ox = (width - dx * self.scale) / 2
        self.oy = (height - dy * self.scale) / 2

    def __call__(self, lon, lat):
        x, y = mercator(lon, lat)
        return (self.ox + (x - self.x0) * self.scale,
                self.oy + (self.y1 - y) * self.scale)

    def km_to_px(self, km, at_lat=None):
        """指定緯度での km → px（メルカトルは高緯度ほど拡大するため補正する）。"""
        if at_lat is None:
            at_lat = (self.bbox[1] + self.bbox[3]) / 2
        deg = km / 111.32 / math.cos(math.radians(at_lat))
        x0, _ = mercator(0, at_lat)
        x1, _ = mercator(deg, at_lat)
        return (x1 - x0) * self.scale


# --- SVG --------------------------------------------------------------------

def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


class SVG:
    def __init__(self, width, height, background=None):
        self.w, self.h = width, height
        self.parts = []
        if background:
            self.rect(0, 0, width, height, fill=background)

    def add(self, s):
        self.parts.append(s)
        return self

    def rect(self, x, y, w, h, fill="none", stroke="none", rx=0, sw=1):
        return self.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" '
                        f'rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

    def line(self, x1, y1, x2, y2, stroke, sw=1, dash=None, cap="round"):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        return self.add(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
                        f'stroke="{stroke}" stroke-width="{sw}" stroke-linecap="{cap}"{d}/>')

    def path(self, d, fill="none", stroke="none", sw=1, dash=None, join="round"):
        da = f' stroke-dasharray="{dash}"' if dash else ""
        return self.add(f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" '
                        f'stroke-linejoin="{join}" stroke-linecap="round"{da}/>')

    def circle(self, cx, cy, r, fill, stroke="none", sw=1):
        return self.add(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="{fill}" '
                        f'stroke="{stroke}" stroke-width="{sw}"/>')

    def text(self, x, y, s, size=10, fill=None, anchor="start", weight="400", halo=True):
        """白フチ付きの文字。地図上でも読めるようにするため既定でフチを付ける。"""
        fill = fill or C["ink"]
        halo_attr = ('stroke="#ffffff" stroke-width="3" paint-order="stroke" '
                     'stroke-linejoin="round"' if halo else "")
        return self.add(
            f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" '
            f'text-anchor="{anchor}" font-weight="{weight}" {halo_attr}>{esc(s)}</text>')

    def multiline(self, x, y, lines, size=10, fill=None, anchor="start", lh=1.35, weight="400"):
        for i, ln in enumerate(lines):
            self.text(x, y + i * size * lh, ln, size=size, fill=fill, anchor=anchor,
                      weight=weight if i == 0 else "400")
        return self

    def render(self, title=""):
        font = ('"Hiragino Sans","Hiragino Kaku Gothic ProN","Noto Sans JP",'
                '"Yu Gothic","Meiryo",sans-serif')
        t = f"<title>{esc(title)}</title>" if title else ""
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
                f'viewBox="0 0 {self.w} {self.h}" font-family=\'{font}\'>{t}'
                + "".join(self.parts) + "</svg>\n")


def scale_bar(svg, proj, km, x, y, label=None):
    """右下などに置く縮尺バー。"""
    px = proj.km_to_px(km)
    svg.line(x, y, x + px, y, C["ink"], sw=2, cap="butt")
    svg.line(x, y - 4, x, y + 4, C["ink"], sw=2, cap="butt")
    svg.line(x + px, y - 4, x + px, y + 4, C["ink"], sw=2, cap="butt")
    svg.text(x + px / 2, y - 7, label or f"{km} km", size=9, anchor="middle", fill=C["soft"])


def attribution(svg, text, y=None):
    """出典表記。地図データのライセンス上、消してはいけない。"""
    svg.text(8, y if y is not None else svg.h - 7, text, size=8, fill=C["faint"], halo=True)


# --- データ取得 --------------------------------------------------------------

def _cache_path(name):
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    return CACHE_DIR / name


def http_get(url, data=None, timeout=90):
    req = urllib.request.Request(url, data=data, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def natural_earth_land(resolution="110m"):
    """Natural Earth の陸地ポリゴン（パブリックドメイン）を取得してキャッシュする。"""
    name = f"ne_{resolution}_land.geojson"
    path = _cache_path(name)
    if not path.exists():
        url = ("https://raw.githubusercontent.com/nvkelso/natural-earth-vector/"
               f"master/geojson/{name}")
        print(f"取得中: {url}")
        path.write_bytes(http_get(url))
    return json.loads(path.read_text())


def osm_coastline(bbox, timeout=90):
    """Overpass API で海岸線（natural=coastline）を取得してキャッシュする。

    bbox は [west, south, east, north]。戻り値は [[(lon,lat), ...], ...]。
    """
    w, s, e, n = bbox
    key = "coast_" + re.sub(r"[^0-9a-zA-Z-]", "_", f"{w:.4f}_{s:.4f}_{e:.4f}_{n:.4f}") + ".json"
    path = _cache_path(key)

    if not path.exists():
        query = (f'[out:json][timeout:{timeout}];'
                 f'way["natural"="coastline"]({s},{w},{n},{e});out geom;')
        print(f"Overpass API に問い合わせ中… bbox={bbox}")
        for attempt in range(3):
            try:
                body = urllib.parse.urlencode({"data": query}).encode()
                path.write_bytes(http_get("https://overpass-api.de/api/interpreter",
                                          data=body, timeout=timeout + 30))
                break
            except Exception as err:                      # 混雑時は 429/504 が返る
                if attempt == 2:
                    raise SystemExit(
                        f"Overpass API から取得できませんでした: {err}\n"
                        "時間をおいて再実行するか、area_map.py --no-coast で海岸線なしにしてください。")
                time.sleep(5 * (attempt + 1))

    data = json.loads(path.read_text())
    ways = []
    for el in data.get("elements", []):
        geom = el.get("geometry")
        if geom:
            ways.append([(p["lon"], p["lat"]) for p in geom])
    return ways


# --- 入出力 ------------------------------------------------------------------

def load_spec(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def write_svg(path, content):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(content, encoding="utf-8")
    kb = len(content.encode()) / 1024
    print(f"✅ {path}（{kb:.0f} KB）")
