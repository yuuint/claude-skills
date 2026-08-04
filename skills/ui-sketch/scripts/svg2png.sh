#!/usr/bin/env bash
# SVG → PNG（Chrome ヘッドレス／追加インストール不要）
#
#   ./svg2png.sh <input.svg> [output.png] [scale]
#
# scale の既定は 2（Retina / 印刷用）。Chrome の場所は $CHROME_PATH で上書きできる。
# Word や Confluence など SVG を貼れないツールに図を入れるときに使う。

set -euo pipefail

in="${1:-}"
if [ -z "$in" ] || [ ! -f "$in" ]; then
  echo "使い方: $0 <input.svg> [output.png] [scale]" >&2
  exit 1
fi

in_abs="$(cd "$(dirname "$in")" && pwd)/$(basename "$in")"
out="${2:-${in_abs%.svg}.png}"
case "$out" in /*) ;; *) out="$(pwd)/$out" ;; esac
scale="${3:-2}"

# SVG のルート要素から幅・高さを読む
read -r w h < <(python3 - "$in_abs" <<'PY'
import re, sys
head = open(sys.argv[1], encoding="utf-8").read(600)
def attr(name):
    m = re.search(rf'{name}="([0-9.]+)"', head)
    return int(float(m.group(1))) if m else None
print(attr("width") or 1200, attr("height") or 900)
PY
)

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
rm -f "$out"

# 一部の Chrome は書き出し後もプロセスが終了しない。
# 出力サイズが安定した時点で完了とみなしてプロセスを落とす。
TIMEOUT="${TIMEOUT:-40}"
"$chrome" --headless=new --disable-gpu --no-first-run --no-default-browser-check \
  --user-data-dir="$profile" --hide-scrollbars --virtual-time-budget=2000 \
  --force-device-scale-factor="$scale" --window-size="$w,$h" \
  --screenshot="$out" "file://$in_abs" >/dev/null 2>&1 &
pid=$!
waited=0; prev=-1
while [ "$waited" -lt "$TIMEOUT" ]; do
  sleep 1; waited=$((waited + 1))
  cur=$(stat -f%z "$out" 2>/dev/null || stat -c%s "$out" 2>/dev/null || echo 0)
  if [ "$cur" -gt 0 ] && [ "$cur" = "$prev" ]; then break; fi
  prev="$cur"
  kill -0 "$pid" 2>/dev/null || break
done
kill -9 "$pid" 2>/dev/null || true
wait "$pid" 2>/dev/null || true

if [ ! -s "$out" ]; then
  echo "出力に失敗しました: $out" >&2
  exit 1
fi
echo "✅ $out（$((w * scale))x$((h * scale)) px）"
