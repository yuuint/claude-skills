#!/usr/bin/env bash
# HTML → PDF（Chrome ヘッドレス印刷／追加インストール不要）
#
#   ./build-pdf.sh <input.html> [output.pdf]
#   ./build-pdf.sh --preview <input.html> [output.png]   # 目視確認用の PNG を出力
#
# Chrome の場所は $CHROME_PATH で上書きできる。
# ページ番号・ヘッダフッタが必要な場合は build-pdf.js（puppeteer-core）を使う。

set -euo pipefail

preview=0
if [ "${1:-}" = "--preview" ]; then preview=1; shift; fi

in="${1:-}"
if [ -z "$in" ] || [ ! -f "$in" ]; then
  echo "使い方: $0 [--preview] <input.html> [output]" >&2
  exit 1
fi

# 入力を絶対パスに（Chrome は file:// の絶対 URL を要求する）
in_abs="$(cd "$(dirname "$in")" && pwd)/$(basename "$in")"
default_ext=$([ "$preview" = 1 ] && echo png || echo pdf)
out="${2:-${in_abs%.html}.$default_ext}"
case "$out" in /*) ;; *) out="$(pwd)/$out" ;; esac

# --- Chrome を探す ---------------------------------------------------------
find_chrome() {
  if [ -n "${CHROME_PATH:-}" ]; then echo "$CHROME_PATH"; return; fi
  local candidates=(
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    "/Applications/Chromium.app/Contents/MacOS/Chromium"
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"
    "google-chrome" "google-chrome-stable" "chromium" "chromium-browser" "microsoft-edge"
  )
  for c in "${candidates[@]}"; do
    if [ -x "$c" ]; then echo "$c"; return; fi
    if command -v "$c" >/dev/null 2>&1; then command -v "$c"; return; fi
  done
  return 1
}

chrome="$(find_chrome || true)"
if [ -z "$chrome" ]; then
  echo "Chrome / Chromium / Edge が見つかりません。CHROME_PATH で明示してください。" >&2
  exit 1
fi

profile="$(mktemp -d)"
trap 'rm -rf "$profile"' EXIT

common=(
  --headless=new
  --disable-gpu
  --no-first-run
  --no-default-browser-check
  --user-data-dir="$profile"
  --virtual-time-budget=3000   # Web フォント・画像の読み込み待ち
  --hide-scrollbars
)

TIMEOUT="${TIMEOUT:-60}"

# 一部の Chrome は出力後もプロセスが終了しない。
# ファイルサイズが安定した時点で完了とみなし、プロセスを落とす。
run_chrome() {
  rm -f "$out"
  "$chrome" "$@" >/dev/null 2>&1 &
  local pid=$! waited=0 prev=-1 cur
  while [ "$waited" -lt "$TIMEOUT" ]; do
    sleep 1; waited=$((waited + 1))
    cur=$(stat -f%z "$out" 2>/dev/null || stat -c%s "$out" 2>/dev/null || echo 0)
    if [ "$cur" -gt 0 ] && [ "$cur" = "$prev" ]; then break; fi   # サイズが安定＝書き込み完了
    prev="$cur"
    kill -0 "$pid" 2>/dev/null || break                            # 正常終了した
  done
  kill -9 "$pid" 2>/dev/null || true
  wait "$pid" 2>/dev/null || true
}

if [ "$preview" = 1 ]; then
  run_chrome "${common[@]}" --window-size=1240,1754 --screenshot="$out" "file://$in_abs"
else
  # --no-pdf-header-footer は新しめの Chrome。古い版は --print-to-pdf-no-header
  run_chrome "${common[@]}" --no-pdf-header-footer --print-to-pdf="$out" "file://$in_abs"
  if [ ! -s "$out" ]; then
    run_chrome "${common[@]}" --print-to-pdf-no-header --print-to-pdf="$out" "file://$in_abs"
  fi
fi

if [ ! -f "$out" ]; then
  echo "出力に失敗しました: $out" >&2
  exit 1
fi

size=$(du -h "$out" | cut -f1 | tr -d ' ')

# ページ数（macOS の Spotlight → 失敗したら PDF の /Count を読む）
page_count() {
  local p=""
  p=$(mdls -name kMDItemNumberOfPages -raw "$1" 2>/dev/null || true)
  case "$p" in ''|'(null)'|*[!0-9]*) p="" ;; esac
  if [ -z "$p" ] && command -v python3 >/dev/null 2>&1; then
    p=$(python3 -c "import re,sys;d=open(sys.argv[1],'rb').read();m=re.findall(rb'/Count\s+(\d+)',d);print(m[0].decode() if m else '')" "$1" 2>/dev/null || true)
  fi
  echo "$p"
}

if [ "$preview" = 1 ]; then
  echo "✅ $out（${size}）"
else
  pages=$(page_count "$out")
  [ -n "$pages" ] && echo "✅ $out（${pages}ページ・${size}）" || echo "✅ $out（${size}）"
fi
