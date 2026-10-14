#!/usr/bin/env python3
"""旅のしおり Web 版（web.html）から、配布用の HTML を 2 つ作る。

    python3 build.py [build.json]

  1. out_web … アーティファクト（claude.ai の Artifact）用。写真は img/ を参照し、
               out_web の隣に img/ を作って写真をコピーする。doctype・head・body は書かない
               （Artifact 側が付けるため）
  2. out_one … 単体で開ける HTML。写真を base64、SVG をインラインで埋め込み、
               doctype・viewport 付きの完全な文書にする。LINE や共有フォルダで配ってブラウザで開く用

build.json（build.py と同じフォルダに置く。パスはこのファイルからの相対）:

  {
    "src": "web.html",
    "title": "グループ名 旅行名",
    "out_web": "../web/しおり.html",
    "out_one": "../しおり.html",
    "images":   {"{{COVER}}": "pics/cover.jpg", "{{T1}}": "pics/t1.jpg"},
    "svgs":     {"{{MAP}}": "geo/route-map.svg"},
    "snippets": {"{{WEAR}}": "wear.html"},
    "private":  ["<メンバーの本名>", "<予約番号の文字列>"]
  }

- images / svgs / snippets のキーは web.html 側のプレースホルダ。使っていないキーは警告だけ出す
- 差し替え後に {{...}} が残っていたら止める（書き忘れの検出）
- private に並べた文字列が出力に含まれていたら止める（リンクで共有する版への個人情報の混入防止）

Python 標準ライブラリのみ。
"""
import base64
import json
import mimetypes
import os
import re
import shutil
import sys


def main():
    cfg_path = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.getcwd(), "build.json"))
    base = os.path.dirname(cfg_path)
    cfg = json.load(open(cfg_path, encoding="utf-8"))

    def p(rel):
        return os.path.normpath(os.path.join(base, rel))

    src = open(p(cfg.get("src", "web.html")), encoding="utf-8").read()
    src = src.replace("{{TRIP_TITLE}}", cfg.get("title", "旅のしおり"))

    def use(key, label):
        if key not in src:
            print("  [warn] %s のプレースホルダ %s は web.html に無い" % (label, key))
            return False
        return True

    for key, rel in cfg.get("snippets", {}).items():
        if use(key, "snippets"):
            src = src.replace(key, open(p(rel), encoding="utf-8").read())
    for key, rel in cfg.get("svgs", {}).items():
        if use(key, "svgs"):
            src = src.replace(key, open(p(rel), encoding="utf-8").read())

    images = {k: v for k, v in cfg.get("images", {}).items() if use(k, "images")}

    left = sorted(set(re.findall(r"\{\{[A-Z0-9_:]+\}\}", src) ) - set(images))
    if left:
        sys.exit("差し替えていないプレースホルダがあります: " + ", ".join(left))

    private = cfg.get("private", [])

    def check(text, label):
        hit = [w for w in private if w and w in text]
        if hit:
            sys.exit("%s に共有してはいけない文字列が残っています: %s" % (label, ", ".join(hit)))

    # 1. アーティファクト用（img/ 参照）
    out_web = cfg.get("out_web")
    if out_web:
        web = src
        img_dir = os.path.join(os.path.dirname(p(out_web)), "img")
        os.makedirs(img_dir, exist_ok=True)
        for key, rel in images.items():
            name = os.path.basename(rel)
            shutil.copyfile(p(rel), os.path.join(img_dir, name))
            web = web.replace(key, "img/" + name)
        check(web, "Web 版")
        open(p(out_web), "w", encoding="utf-8").write(web)
        print("wrote %s (%d KB) + img/ %d files" % (p(out_web), len(web.encode()) // 1024, len(images)))

    # 2. 単体で開ける HTML（埋め込み）
    out_one = cfg.get("out_one")
    if out_one:
        one = src
        for key, rel in images.items():
            mime = mimetypes.guess_type(rel)[0] or "image/jpeg"
            data = base64.b64encode(open(p(rel), "rb").read()).decode()
            one = one.replace(key, "data:%s;base64,%s" % (mime, data))
        check(one, "単体 HTML")
        cut = one.index("</style>") + len("</style>")
        doc = ('<!DOCTYPE html>\n<html lang="ja">\n<head>\n<meta charset="utf-8">\n'
               '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
               + one[:cut] + "\n</head>\n<body>\n" + one[cut:] + "\n</body>\n</html>\n")
        open(p(out_one), "w", encoding="utf-8").write(doc)
        print("wrote %s (%d KB)" % (p(out_one), len(doc.encode()) // 1024))


if __name__ == "__main__":
    main()
