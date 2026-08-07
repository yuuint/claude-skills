#!/usr/bin/env python3
"""ラフ画用のアイコン線画。24×24 の単位系で定義し、任意サイズに拡大縮小して描く。

外部のアイコンフォントやパスデータは持たない（ライセンスと再現性のため）。
名前は **MDI（Material Design Icons）のケバブケース** を正とし、
SF Symbols / Flutter の Icons.* の名前はエイリアスで寄せる。

    draw_icon(svg, "cog", cx, cy, 24, "#333")   -> True / 未知の名前なら False
"""

import math

SW = 1.9        # 24単位系での線幅
_LOOSE = ("-outline", "-outlined", "_outline", "_outlined", "_rounded",
          "-rounded", ".fill", "-fill", "_alt", ".circle.fill")


class _C:
    """24×24 の単位系から実座標へ変換しながら描くヘルパ。"""

    def __init__(self, svg, cx, cy, size, color):
        self.s = svg
        self.k = size / 24.0
        self.x0 = cx - size / 2
        self.y0 = cy - size / 2
        self.c = color
        self.sw = SW * self.k

    def X(self, x):
        return self.x0 + x * self.k

    def Y(self, y):
        return self.y0 + y * self.k

    def line(self, x1, y1, x2, y2):
        self.s.line(self.X(x1), self.Y(y1), self.X(x2), self.Y(y2), self.c,
                    self.sw, cap="round")

    def poly(self, pts, close=False):
        d = "M" + " L".join(f"{self.X(x):.2f},{self.Y(y):.2f}" for x, y in pts)
        if close:
            d += " Z"
        self.s.path(d, "none", self.c, self.sw)

    def fillpoly(self, pts):
        d = "M" + " L".join(f"{self.X(x):.2f},{self.Y(y):.2f}" for x, y in pts) + " Z"
        self.s.path(d, self.c, self.c, self.sw * 0.6)

    def rect(self, x, y, w, h, r=0):
        self.s.rect(self.X(x), self.Y(y), w * self.k, h * self.k, "none", self.c,
                    self.sw, r=r * self.k)

    def circle(self, cx, cy, r, fill=False):
        self.s.circle(self.X(cx), self.Y(cy), r * self.k,
                      self.c if fill else "none", self.c,
                      self.sw * (0.6 if fill else 1.0))

    def arc(self, cx, cy, r, a0, a1, close=False):
        """角度は度。画面座標（y は下向き）で cx+r·cos, cy+r·sin。"""
        n = max(int(abs(a1 - a0) / 12) + 2, 3)
        pts = []
        for i in range(n + 1):
            a = math.radians(a0 + (a1 - a0) * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        self.poly(pts, close)


# ------------------------------------------------------------------ 図形定義

def _home(c):
    c.poly([(3, 11.5), (12, 3.5), (21, 11.5)])
    c.poly([(5.8, 10), (5.8, 20.5), (18.2, 20.5), (18.2, 10)])


def _account(c):
    c.circle(12, 8.2, 3.7)
    c.arc(12, 21, 7.2, 180, 360)


def _account_group(c):
    c.circle(9, 8.5, 3.2)
    c.arc(9, 20.5, 6.2, 180, 360)
    c.circle(17.5, 8, 2.4)
    c.arc(17.8, 19.5, 4.6, 200, 340)


def _account_plus(c):
    c.circle(9.5, 8.2, 3.5)
    c.arc(9.5, 20.5, 6.6, 180, 340)
    c.line(17.5, 13, 17.5, 19)
    c.line(14.5, 16, 20.5, 16)


def _cog(c):
    c.circle(12, 12, 6.6)
    c.circle(12, 12, 2.7)
    for i in range(8):
        a = math.radians(i * 45)
        c.line(12 + 6.2 * math.cos(a), 12 + 6.2 * math.sin(a),
               12 + 9.2 * math.cos(a), 12 + 9.2 * math.sin(a))


def _share(c):
    c.poly([(7.5, 9.5), (4.5, 9.5), (4.5, 20.5), (19.5, 20.5), (19.5, 9.5),
            (16.5, 9.5)])
    c.line(12, 3.5, 12, 15)
    c.poly([(8, 7.5), (12, 3.5), (16, 7.5)])


def _lock(c):
    c.rect(4.8, 10.5, 14.4, 10, 2)
    c.arc(12, 10.5, 4.2, 180, 360)


def _lock_open(c):
    c.rect(4.8, 10.5, 14.4, 10, 2)
    c.arc(15.5, 10.5, 4.2, 180, 330)


def _delete(c):
    c.line(3.8, 6.2, 20.2, 6.2)
    c.poly([(6.4, 6.2), (7.4, 20.5), (16.6, 20.5), (17.6, 6.2)])
    c.poly([(9.4, 6.2), (9.4, 3.6), (14.6, 3.6), (14.6, 6.2)])
    c.line(10.4, 9.5, 10.7, 17)
    c.line(13.6, 9.5, 13.3, 17)


def _plus(c):
    c.line(12, 4.5, 12, 19.5)
    c.line(4.5, 12, 19.5, 12)


def _minus(c):
    c.line(4.5, 12, 19.5, 12)


def _magnify(c):
    c.circle(10.5, 10.5, 6.2)
    c.line(15, 15, 20.5, 20.5)


def _calendar(c):
    c.rect(3.5, 5, 17, 15.5, 2)
    c.line(3.5, 10, 20.5, 10)
    c.line(8, 2.8, 8, 6.6)
    c.line(16, 2.8, 16, 6.6)


def _chart_bar(c):
    c.line(3.5, 20.5, 20.5, 20.5)
    c.rect(5, 13, 3.6, 7.5)
    c.rect(10.2, 9, 3.6, 11.5)
    c.rect(15.4, 5, 3.6, 15.5)


def _chart_line(c):
    c.poly([(3.5, 3.5), (3.5, 20.5), (20.5, 20.5)])
    c.poly([(5.5, 17), (10, 12), (13.5, 15), (19.5, 6)])


def _file(c):
    c.poly([(6, 3.5), (14, 3.5), (18, 7.5), (18, 20.5), (6, 20.5)], True)
    c.poly([(14, 3.5), (14, 7.5), (18, 7.5)])
    c.line(8.5, 12, 15.5, 12)
    c.line(8.5, 15.5, 15.5, 15.5)


def _table(c):
    c.rect(3.5, 4.5, 17, 15, 1.5)
    c.line(3.5, 9.5, 20.5, 9.5)
    c.line(3.5, 14.5, 20.5, 14.5)
    c.line(12, 4.5, 12, 19.5)


def _help(c):
    c.circle(12, 12, 8.8)
    c.arc(12, 9.0, 3.1, 195, 350)
    a = math.radians(350)
    c.line(12 + 3.1 * math.cos(a), 9.0 + 3.1 * math.sin(a), 12, 14.2)
    c.circle(12, 17.2, 0.95, True)


def _arrow_left(c):
    c.line(20, 12, 4.5, 12)
    c.poly([(10.5, 6), (4.5, 12), (10.5, 18)])


def _arrow_right(c):
    c.line(4, 12, 19.5, 12)
    c.poly([(13.5, 6), (19.5, 12), (13.5, 18)])


def _arrow_up(c):
    c.line(12, 20, 12, 4.5)
    c.poly([(6, 10.5), (12, 4.5), (18, 10.5)])


def _arrow_down(c):
    c.line(12, 4, 12, 19.5)
    c.poly([(6, 13.5), (12, 19.5), (18, 13.5)])


def _chevron_left(c):
    c.poly([(15, 4.5), (7.5, 12), (15, 19.5)])


def _chevron_right(c):
    c.poly([(9, 4.5), (16.5, 12), (9, 19.5)])


def _close(c):
    c.line(5, 5, 19, 19)
    c.line(19, 5, 5, 19)


def _check(c):
    c.poly([(4.5, 12.5), (9.5, 18), (19.5, 6)])


def _check_circle(c):
    c.circle(12, 12, 8.8)
    c.poly([(7.6, 12.4), (10.8, 15.8), (16.6, 8.6)])


def _bell(c):
    c.arc(12, 11.5, 6.2, 180, 360)
    c.line(5.8, 11.5, 5.8, 17)
    c.line(18.2, 11.5, 18.2, 17)
    c.line(4, 17, 20, 17)
    c.arc(12, 17.6, 2.3, 0, 180)
    c.line(12, 3.2, 12, 5.4)


def _star(c):
    pts = []
    for i in range(10):
        a = math.radians(-90 + i * 36)
        r = 9.0 if i % 2 == 0 else 3.9
        pts.append((12 + r * math.cos(a), 12 + r * math.sin(a)))
    c.poly(pts, True)


def _heart(c):
    c.arc(8.7, 9.6, 4.5, 168, 360)
    c.arc(15.3, 9.6, 4.5, 180, 372)
    c.poly([(4.3, 10.4), (12, 20.4), (19.7, 10.4)])


def _camera(c):
    c.rect(3.2, 7, 17.6, 13, 2.5)
    c.circle(12, 13.5, 4)
    c.poly([(8.8, 7), (10, 4.4), (14, 4.4), (15.2, 7)])


def _image(c):
    c.rect(3.5, 4.5, 17, 15, 2)
    c.circle(8.4, 9.4, 1.8)
    c.poly([(5, 17.5), (10, 11.5), (13.8, 15.8), (16.4, 13.2), (19.5, 17.5)])


def _map_marker(c):
    c.arc(12, 10, 5.8, 145, 395)
    c.poly([(12 + 5.8 * math.cos(math.radians(35)),
             10 + 5.8 * math.sin(math.radians(35))), (12, 21),
            (12 + 5.8 * math.cos(math.radians(145)),
             10 + 5.8 * math.sin(math.radians(145)))])
    c.circle(12, 10, 2.3)


def _clock(c):
    c.circle(12, 12, 8.8)
    c.line(12, 12, 12, 6.6)
    c.line(12, 12, 16, 14)


def _filter(c):
    c.poly([(3.5, 5), (20.5, 5), (14, 12.5), (14, 20.5), (10, 17.8),
            (10, 12.5)], True)


def _pencil(c):
    c.poly([(4, 20), (5.6, 15.4), (16, 5), (19, 8), (8.6, 18.4)], True)
    c.line(14, 7, 17, 10)


def _download(c):
    c.line(12, 3.5, 12, 15.5)
    c.poly([(7, 10.5), (12, 15.5), (17, 10.5)])
    c.line(4.5, 20, 19.5, 20)


def _upload(c):
    c.line(12, 15.5, 12, 3.5)
    c.poly([(7, 8.5), (12, 3.5), (17, 8.5)])
    c.line(4.5, 20, 19.5, 20)


def _link(c):
    c.line(9.2, 14.8, 14.8, 9.2)
    c.arc(7.6, 16.4, 4.6, -35, 215)
    c.arc(16.4, 7.6, 4.6, 145, 395)


def _qrcode(c):
    for x, y in ((3.5, 3.5), (14.5, 3.5), (3.5, 14.5)):
        c.rect(x, y, 6, 6, 1)
        c.circle(x + 3, y + 3, 1.1, True)
    c.line(14.5, 14.5, 14.5, 17)
    c.line(18, 14.5, 20.5, 14.5)
    c.line(17, 18, 20.5, 18)
    c.line(14.5, 20.5, 18, 20.5)


def _menu(c):
    for y in (6.5, 12, 17.5):
        c.line(4, y, 20, y)


def _dots_h(c):
    for x in (5.6, 12, 18.4):
        c.circle(x, 12, 1.5, True)


def _dots_v(c):
    for y in (5.6, 12, 18.4):
        c.circle(12, y, 1.5, True)


def _refresh(c):
    c.arc(12, 12, 7.6, 55, 340)
    a = math.radians(55)
    c.poly([(12 + 7.6 * math.cos(a) - 1.5, 12 + 7.6 * math.sin(a) - 3.6),
            (12 + 7.6 * math.cos(a), 12 + 7.6 * math.sin(a)),
            (12 + 7.6 * math.cos(a) + 3.4, 12 + 7.6 * math.sin(a) - 1.4)])


def _logout(c):
    c.poly([(13, 3.5), (4.5, 3.5), (4.5, 20.5), (13, 20.5)])
    c.line(9.5, 12, 20, 12)
    c.poly([(16.2, 8), (20.2, 12), (16.2, 16)])


def _login(c):
    c.poly([(11, 3.5), (19.5, 3.5), (19.5, 20.5), (11, 20.5)])
    c.line(4, 12, 14.5, 12)
    c.poly([(10.7, 8), (14.7, 12), (10.7, 16)])


def _credit_card(c):
    c.rect(2.5, 5, 19, 14, 2.5)
    c.line(2.5, 9.8, 21.5, 9.8)
    c.rect(6, 13, 5.2, 2.6, 0.6)


def _tag(c):
    c.poly([(3.5, 3.5), (11, 3.5), (20.5, 13), (13, 20.5), (3.5, 11)], True)
    c.circle(7.6, 7.6, 1.7)


def _folder(c):
    c.poly([(3, 20), (3, 4.8), (9.4, 4.8), (11.6, 7.6), (21, 7.6), (21, 20)],
           True)


def _email(c):
    c.rect(2.5, 5, 19, 14, 2)
    c.poly([(2.5, 6.2), (12, 13.6), (21.5, 6.2)])


def _information(c):
    c.circle(12, 12, 8.8)
    c.circle(12, 7.6, 1.0, True)
    c.line(12, 10.8, 12, 16.6)


def _alert(c):
    c.poly([(12, 3.4), (21.6, 20.2), (2.4, 20.2)], True)
    c.line(12, 9.4, 12, 14.6)
    c.circle(12, 17.3, 1.0, True)


def _eye(c):
    c.arc(12, 19.5, 10.5, 238, 302)
    c.arc(12, 4.5, 10.5, 58, 122)
    c.circle(12, 12, 3.0)


def _copy(c):
    c.rect(8, 3.5, 12.5, 15, 2)
    c.poly([(15, 20.5), (3.5, 20.5), (3.5, 7), (5, 7)])


def _jpy(c):
    c.line(12, 13.4, 12, 20.5)
    c.poly([(6.8, 4.5), (12, 13.4), (17.2, 4.5)])
    c.line(7.6, 14.8, 16.4, 14.8)
    c.line(7.6, 17.8, 16.4, 17.8)


def _printer(c):
    c.rect(6.2, 3.5, 11.6, 5)
    c.rect(2.8, 8.5, 18.4, 8.5, 2)
    c.rect(6.2, 13.5, 11.6, 7)


def _paperclip(c):
    c.poly([(17.5, 8.5), (10, 16), (7.5, 13.5), (16, 5), (19.5, 8.5),
            (10, 18), (5.5, 13.5)])


def _plus_box(c):
    c.rect(3.5, 3.5, 17, 17, 3)
    c.line(12, 7.5, 12, 16.5)
    c.line(7.5, 12, 16.5, 12)


def _swap(c):
    c.line(4, 9, 19, 9)
    c.poly([(15.5, 5.5), (19, 9), (15.5, 12.5)])
    c.line(20, 15.5, 5, 15.5)
    c.poly([(8.5, 12), (5, 15.5), (8.5, 19)])


def _hourglass(c):
    c.line(5.5, 3.5, 18.5, 3.5)
    c.line(5.5, 20.5, 18.5, 20.5)
    c.poly([(7, 3.5), (7, 8), (12, 12), (7, 16), (7, 20.5)])
    c.poly([(17, 3.5), (17, 8), (12, 12), (17, 16), (17, 20.5)])


def _door(c):
    c.rect(5.5, 3.5, 13, 17, 1.5)
    c.circle(15, 12, 1.2, True)
    c.line(3.5, 20.5, 20.5, 20.5)


# --- 生活カテゴリ（家計簿・旅行・EC のカテゴリ選択で必ず要るもの） ---

def _fork_knife(c):
    for x in (5.2, 7.4, 9.6):
        c.line(x, 3.2, x, 8.0)
    c.line(5.2, 8.0, 9.6, 8.0)
    c.line(7.4, 8.0, 7.4, 20.8)
    c.poly([(15.4, 3.4), (18.6, 6.6), (18.6, 12.2), (15.4, 12.2)], True)
    c.line(17.0, 12.2, 17.0, 20.8)


def _cart(c):
    c.poly([(2.4, 4.2), (5.2, 4.2), (7.0, 8.0)])
    c.poly([(7.0, 8.0), (21.4, 8.0), (19.2, 15.0), (9.6, 15.0)], True)
    c.circle(10.2, 19.2, 1.5)
    c.circle(17.6, 19.2, 1.5)


def _car(c):
    c.rect(2.6, 11.4, 18.8, 6.6, 2.0)
    c.poly([(5.6, 11.4), (7.4, 6.6), (16.6, 6.6), (18.4, 11.4)])
    c.circle(7.0, 18.4, 1.5)
    c.circle(17.0, 18.4, 1.5)


def _airplane(c):
    c.poly([(12, 2.4), (13.5, 4.3), (13.5, 9.6), (21.6, 14.0), (21.6, 15.9),
            (13.5, 13.5), (13.5, 18.6), (16.0, 20.6), (16.0, 21.8),
            (12, 20.7), (8.0, 21.8), (8.0, 20.6), (10.5, 18.6),
            (10.5, 13.5), (2.4, 15.9), (2.4, 14.0), (10.5, 9.6),
            (10.5, 4.3)], True)


def _train(c):
    c.rect(5.4, 2.8, 13.2, 13.4, 2.6)
    c.rect(7.8, 5.8, 8.4, 4.2, 0.8)
    c.circle(9.6, 13.2, 1.1, True)
    c.circle(14.4, 13.2, 1.1, True)
    c.line(8.4, 16.2, 6.2, 20.9)
    c.line(15.6, 16.2, 17.8, 20.9)


def _bed(c):
    c.line(2.5, 7.2, 2.5, 20.6)
    c.rect(2.5, 12.2, 19.0, 4.8, 1.4)
    c.line(21.5, 17.0, 21.5, 20.6)
    c.rect(4.9, 9.2, 4.8, 3.0, 1.0)


def _pool(c):
    c.circle(7.2, 6.6, 2.0)
    c.line(9.6, 9.0, 15.0, 6.2)
    c.line(4.6, 12.2, 13.4, 9.8)
    for y in (16.6, 20.4):
        c.arc(6.0, y, 3.3, 200, 340)
        c.arc(12.4, y, 3.3, 20, 160)
        c.arc(18.8, y, 3.3, 200, 340)


def _bank(c):
    c.poly([(2.4, 9.4), (12, 3.6), (21.6, 9.4)])
    for x in (6.0, 9.9, 14.1, 18.0):
        c.line(x, 11.2, x, 18.2)
    c.line(3.8, 11.2, 20.2, 11.2)
    c.line(3.8, 18.2, 20.2, 18.2)
    c.line(2.6, 20.6, 21.4, 20.6)


def _dots_h_circle(c):
    c.circle(12, 12, 9.0)
    for x in (7.7, 12, 16.3):
        c.circle(x, 12, 1.15, True)


ICONS = {
    "silverware-fork-knife": _fork_knife, "cart": _cart, "car-back": _car,
    "airplane": _airplane, "train": _train, "bed": _bed, "pool": _pool,
    "bank": _bank, "dots-horizontal-circle": _dots_h_circle,
    "home": _home, "account": _account, "account-group": _account_group,
    "account-plus": _account_plus, "cog": _cog, "share-variant": _share,
    "lock": _lock, "lock-open": _lock_open, "delete": _delete, "plus": _plus,
    "minus": _minus, "magnify": _magnify, "calendar": _calendar,
    "chart-bar": _chart_bar, "chart-line": _chart_line,
    "file-document": _file, "table": _table, "help-circle": _help,
    "arrow-left": _arrow_left, "arrow-right": _arrow_right,
    "arrow-up": _arrow_up, "arrow-down": _arrow_down,
    "chevron-left": _chevron_left, "chevron-right": _chevron_right,
    "close": _close, "check": _check, "check-circle": _check_circle,
    "bell": _bell, "star": _star, "heart": _heart, "camera": _camera,
    "image": _image, "map-marker": _map_marker, "clock": _clock,
    "filter": _filter, "pencil": _pencil, "download": _download,
    "upload": _upload, "link": _link, "qrcode": _qrcode, "menu": _menu,
    "dots-horizontal": _dots_h, "dots-vertical": _dots_v, "refresh": _refresh,
    "logout": _logout, "login": _login, "credit-card": _credit_card,
    "tag": _tag, "folder": _folder, "email": _email,
    "information": _information, "alert": _alert, "eye": _eye,
    "content-copy": _copy, "currency-jpy": _jpy, "printer": _printer,
    "paperclip": _paperclip, "plus-box": _plus_box,
    "swap-horizontal": _swap, "timer-sand": _hourglass, "door": _door,
}

# SF Symbols / Flutter Icons.* / 別名 → 上の名前
ALIAS = {
    # 図形として同じもの
    "house": "home", "person": "account", "person-crop-circle": "account",
    "person-2": "account-group", "person-3": "account-group",
    "groups": "account-group", "group": "account-group",
    "person-crop-circle-badge-checkmark": "account-plus",
    "person-badge-plus": "account-plus", "how-to-reg": "account-plus",
    "person-add": "account-plus", "person-off": "account",
    "gear": "cog", "gearshape": "cog", "settings": "cog", "tune": "cog",
    "square-and-arrow-up": "share-variant", "share": "share-variant",
    "ios-share": "share-variant",
    "trash": "delete", "delete-forever": "delete", "bin": "delete",
    "add": "plus", "remove": "minus",
    "magnifyingglass": "magnify", "search": "magnify",
    "calendar-month": "calendar", "event": "calendar",
    "event-repeat": "calendar", "calendar-view-week": "calendar",
    "date-range": "calendar", "today": "calendar",
    "chart-bar-xaxis": "chart-bar", "bar-chart": "chart-bar",
    "view-timeline": "chart-bar", "insert-chart": "chart-bar",
    "chart-line-uptrend-xyaxis": "chart-line", "show-chart": "chart-line",
    "doc": "file-document", "doc-text": "file-document",
    "doc-richtext": "file-document", "description": "file-document",
    "article": "file-document", "inbox": "file-document",
    "assignment": "file-document", "assignment-return": "file-document",
    "file-pdf-box": "file-document", "file-delimited": "table",
    "tablecells": "table", "grid-on": "table", "table-rows": "table",
    "numbers": "table", "list-alt": "table",
    "questionmark-circle": "help-circle", "help": "help-circle",
    "help-outline": "help-circle",
    "arrow-back": "arrow-left", "arrow-forward": "arrow-right",
    "arrow-backward": "arrow-left", "back": "chevron-left",
    "arrow-left-rounded": "arrow-left", "arrow-forward-rounded": "arrow-right",
    "xmark": "close", "cancel": "close", "clear": "close",
    "checkmark": "check", "done": "check",
    "checkmark-circle": "check-circle", "check-circle-outline": "check-circle",
    "verified": "check-circle", "task-alt": "check-circle",
    "notifications": "bell", "star-border": "star",
    "favorite": "heart", "photo": "image", "photo-library": "image",
    "mappin": "map-marker", "mappin-and-ellipse": "map-marker",
    "place": "map-marker", "location-on": "map-marker", "map": "map-marker",
    "access-time": "clock", "schedule": "clock", "timer": "clock",
    "hourglass-empty": "timer-sand", "hourglass": "timer-sand",
    "line-3-horizontal-decrease": "filter", "filter-list": "filter",
    "filter-variant": "filter",
    "edit": "pencil", "pencil-and-scribble": "pencil",
    "square-and-pencil": "pencil", "create": "pencil", "mode-edit": "pencil",
    "file-download": "download", "save-alt": "download",
    "arrow-down-circle": "download", "arrow-up-circle": "upload",
    "file-upload": "upload", "ios-share-up": "upload",
    "line-3-horizontal": "menu", "hamburger": "menu",
    "ellipsis": "dots-horizontal", "ellipsis-circle": "dots-horizontal-circle",
    # 生活カテゴリ（SF Symbols / Material / Flutter の別名）
    "fork-knife": "silverware-fork-knife", "silverware": "silverware-fork-knife",
    "silverware-variant": "silverware-fork-knife",
    "restaurant": "silverware-fork-knife", "local-dining": "silverware-fork-knife",
    "cutlery": "silverware-fork-knife", "food": "silverware-fork-knife",
    "cart-outline": "cart", "shopping-cart": "cart", "basket": "cart",
    "shopping-bag": "cart", "storefront": "cart", "bag": "cart",
    "car": "car-back", "car-side": "car-back", "directions-car": "car-back",
    "taxi": "car-back", "local-taxi": "car-back", "bus": "car-back",
    "airplane-departure": "airplane", "airplane-arrival": "airplane",
    "paperplane": "airplane", "flight": "airplane", "plane": "airplane",
    "train-car": "train", "tram": "train", "railway": "train",
    "directions-transit": "train", "subway": "train",
    "bed-double": "bed", "bed-king": "bed", "king-bed": "bed",
    "hotel": "bed", "lodging": "bed", "house-lodge": "bed",
    "figure-open-water-swim": "pool", "swim": "pool", "pool-outline": "pool",
    "figure-run": "pool", "sports": "pool", "beach": "pool",
    "yensign-bank-building": "bank", "account-balance": "bank",
    "building-columns": "bank", "landmark": "bank",
    "more-horiz": "dots-horizontal", "more-vert": "dots-vertical",
    "arrow-clockwise": "refresh", "sync": "refresh", "autorenew": "refresh",
    "rectangle-portrait-and-arrow-right": "logout",
    "door-left-hand-open": "logout", "exit-to-app": "logout",
    "creditcard": "credit-card", "creditcard-circle": "credit-card",
    "payment": "credit-card", "wallet": "credit-card",
    "local-offer": "tag", "label": "tag",
    "folder-open": "folder", "envelope": "email", "mail": "email",
    "info-circle": "information", "info": "information",
    "exclamationmark-triangle": "alert", "warning": "alert",
    "error-outline": "alert", "error": "alert",
    "visibility": "eye", "doc-on-doc": "content-copy", "copy": "content-copy",
    "yensign-circle": "currency-jpy", "yen": "currency-jpy",
    "cash": "currency-jpy", "attach-money": "currency-jpy",
    "attachment": "paperclip", "attach-file": "paperclip",
    "plus-square-on-square": "plus-box", "add-box": "plus-box",
    "lock-outline": "lock", "lock-open-outline": "lock-open",
    "lock-open-variant": "lock-open",
    "swap-horiz": "swap-horizontal", "compare-arrows": "swap-horizontal",
    "auto-awesome": "star", "sparkles": "star",
    # 記号の直書き（appbar の actions などで使いやすいように）
    "+": "plus", "-": "minus", "x": "close", "×": "close", "?": "help-circle",
    "<": "chevron-left", ">": "chevron-right", "=": "menu",
}


def normalize(name):
    """SF Symbols / Flutter の名前ゆれを吸収して正規名を返す。"""
    n = str(name).strip()
    if n in ALIAS:
        return ALIAS[n]
    n = n.lower().replace("_", "-").replace(".", "-")
    for suf in _LOOSE:
        s = suf.replace("_", "-").replace(".", "-")
        while n.endswith(s):
            n = n[:-len(s)]
    n = n.strip("-")
    if n in ICONS:
        return n
    return ALIAS.get(n)


def has_icon(name):
    return normalize(name) is not None


def draw_icon(svg, name, cx, cy, size, color):
    """中心 (cx, cy)・一辺 size で描く。未知の名前なら False。"""
    key = normalize(name)
    if key is None:
        return False
    ICONS[key](_C(svg, cx, cy, size, color))
    return True
