#!/usr/bin/env python3
"""しおり Web 版の見た目を、スマホ幅と PC 幅で機械的に確かめる（Chrome のヘッドレス実行）。

    python3 check_layout.py <html> [--widths 375,1280] [--shots <dir>] [--slice 2400]

各幅について次を出力する：
  - 横スクロールの有無（document の scrollWidth が画面幅を超えていないか）
  - 画面幅からはみ出している要素（意図して横スクロールにしている .rail / .tw / .tabs と SVG の中は除く）
  - ページ全体の高さと、セクション（section / header / footer）ごとの高さ
--shots を付けると、ページを上から --slice px ずつ切った PNG を幅ごとに保存する（目視確認用）。

なぜ iframe を使うか：
  ヘッドレス Chrome はウィンドウ幅を 500px 未満にできない（375 を指定しても 500 で描画される）。
  そこで幅 W の iframe にページを読み込み、その中で計測・撮影する。
  撮影時は iframe を translateY でずらして、上から順に切り出す。

Chrome の場所は環境変数 CHROME_PATH で上書きできる。Python 標準ライブラリのみ。
"""
import argparse
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

CANDIDATES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge",
]

PROBE = r"""<script>
addEventListener('load',function(){setTimeout(function(){
  var vw=innerWidth, bad=[];
  document.querySelectorAll('body *').forEach(function(e){
    if(e.closest('svg')||e.closest('.rail')||e.closest('.tw')||e.closest('.tabs'))return;
    var r=e.getBoundingClientRect();
    if(r.width&&r.right>vw+1)bad.push([Math.round(r.right),e.tagName+'.'+(typeof e.className==='string'?e.className:'')+' '+(e.textContent||'').trim().replace(/\s+/g,' ').slice(0,30)]);
  });
  bad.sort(function(a,b){return b[0]-a[0]});
  var secs=[].map.call(document.querySelectorAll('body > section, body > header, body > footer, main > section'),function(e){return [e.id||e.tagName.toLowerCase(),Math.round(e.getBoundingClientRect().height)]});
  parent.postMessage(JSON.stringify({vw:vw,sw:document.documentElement.scrollWidth,h:document.documentElement.scrollHeight,sections:secs,overflow:bad.slice(0,15)}),'*');
},500)});
</script>"""


def find_chrome():
    if os.environ.get("CHROME_PATH"):
        return os.environ["CHROME_PATH"]
    for c in CANDIDATES:
        if os.path.isabs(c) and os.access(c, os.X_OK):
            return c
        w = shutil.which(c)
        if w:
            return w
    sys.exit("Chrome / Chromium / Edge が見つかりません。CHROME_PATH で指定してください。")


def run(chrome, args, timeout=120):
    return subprocess.run([chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                           "--allow-file-access-from-files", "--no-first-run",
                           "--no-default-browser-check"] + args,
                          capture_output=True, text=True, timeout=timeout)


def main():
    ap = argparse.ArgumentParser(description="しおり Web 版のはみ出し・高さを確認する")
    ap.add_argument("html")
    ap.add_argument("--widths", default="375,1280")
    ap.add_argument("--shots", help="スライス画像を保存するディレクトリ")
    ap.add_argument("--slice", type=int, default=2400, help="1 枚あたりの高さ（px）")
    a = ap.parse_args()

    chrome = find_chrome()
    src = os.path.abspath(a.html)
    tmp = tempfile.mkdtemp(prefix="trip-web-check-")
    page = os.path.join(tmp, "page.html")
    body = open(src, encoding="utf-8").read()
    # アーティファクト用（doctype なし）でもそのまま開けるよう、最低限の文書に包む
    if "<html" not in body[:500].lower():
        body = '<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8"></head><body>' + body + "</body></html>"
    img_dir = os.path.join(os.path.dirname(src), "img")
    if os.path.isdir(img_dir):
        shutil.copytree(img_dir, os.path.join(tmp, "img"))
    open(page, "w", encoding="utf-8").write(body)
    open(os.path.join(tmp, "probe.html"), "w", encoding="utf-8").write(body.replace("</body>", PROBE + "</body>"))

    ok = True
    for w in [int(x) for x in a.widths.split(",")]:
        frame = os.path.join(tmp, "frame-%d.html" % w)
        open(frame, "w", encoding="utf-8").write(
            '<!doctype html><html><body style="margin:0"><pre id="out">no-result</pre>'
            '<iframe src="probe.html" style="width:%dpx;height:900px;border:0"></iframe>'
            '<script>addEventListener("message",function(e){document.getElementById("out").textContent=e.data})</script>'
            '</body></html>' % w)
        r = run(chrome, ["--window-size=%d,1000" % max(w + 20, 520), "--virtual-time-budget=9000",
                         "--dump-dom", "file://" + frame])
        m = re.search(r'<pre id="out">(.*?)</pre>', r.stdout, re.S)
        if not m or m.group(1) == "no-result":
            print("[%dpx] 計測できませんでした（Chrome の出力: %s）" % (w, (r.stderr or "")[-200:]))
            ok = False
            continue
        res = json.loads(html.unescape(m.group(1)))
        flag = "OK" if res["sw"] <= res["vw"] and not res["overflow"] else "NG"
        if flag == "NG":
            ok = False
        print("[%dpx] %s  横幅 %d / 画面 %d ・ 高さ %d px" % (w, flag, res["sw"], res["vw"], res["h"]))
        print("   sections: " + " | ".join("%s %d" % (k, v) for k, v in res["sections"]))
        for right, what in res["overflow"]:
            print("   はみ出し: right=%d  %s" % (right, what))

        if a.shots:
            os.makedirs(a.shots, exist_ok=True)
            total = res["h"]
            for i, y in enumerate(range(0, total, a.slice)):
                f = os.path.join(tmp, "shot-%d-%d.html" % (w, i))
                open(f, "w", encoding="utf-8").write(
                    '<!doctype html><html><body style="margin:0;overflow:hidden;background:#fff">'
                    '<iframe src="page.html" style="width:%dpx;height:%dpx;border:0;transform:translateY(-%dpx)"></iframe>'
                    '</body></html>' % (w, total + 100, y))
                out = os.path.join(os.path.abspath(a.shots), "%d-%02d.png" % (w, i))
                run(chrome, ["--window-size=%d,%d" % (max(w, 500), a.slice), "--virtual-time-budget=6000",
                             "--screenshot=" + out, "file://" + f])
            print("   画像: %s/%d-*.png（%d 枚）" % (a.shots, w, (total + a.slice - 1) // a.slice))

    shutil.rmtree(tmp, ignore_errors=True)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
