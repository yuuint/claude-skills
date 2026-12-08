#!/bin/sh
# claude.ai のチャットにアップロードする zip を作る。
# trip-map の geo.py を scripts/ に同梱し、単体で動くようにする。
# 使い方: sh scripts/package_claude_ai.sh [出力先ディレクトリ]
set -eu
here=$(cd "$(dirname "$0")/.." && pwd)
geo="${TRIP_MAP_SCRIPTS:-$here/../trip-map/scripts}/geo.py"
[ -f "$geo" ] || { echo "geo.py が見つかりません: $geo（TRIP_MAP_SCRIPTS で指定）" >&2; exit 1; }
out=$(cd "${1:-$here/../../out}" 2>/dev/null && pwd || { mkdir -p "${1:-$here/../../out}"; cd "${1:-$here/../../out}" && pwd; })
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cp -R "$here" "$work/trip-planner-web"
rm -f "$work/trip-planner-web/scripts/package_claude_ai.sh"
cp "$geo" "$work/trip-planner-web/scripts/geo.py"
find "$work" -name '__pycache__' -o -name '.DS_Store' | xargs rm -rf
rm -f "$out/trip-planner-web.zip"
(cd "$work" && zip -qr "$out/trip-planner-web.zip" trip-planner-web)
echo "$out/trip-planner-web.zip"
