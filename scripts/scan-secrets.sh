#!/usr/bin/env bash
# 公開前の機密情報チェック / Pre-publish secret scan
#
#   ./scripts/scan-secrets.sh          # 追跡対象ファイル全体をスキャン
#   ./scripts/scan-secrets.sh --staged # ステージ済みファイルのみスキャン
#
# ERROR が 1 件でもあれば exit 1（コミット・CI を止める）
# WARN は目視確認用（exit code には影響しない）

set -uo pipefail
cd "$(dirname "$0")/.."

SELF="scripts/scan-secrets.sh"
errors=0
warns=0

# --- スキャン対象の決定 ---------------------------------------------------
if [ "${1:-}" = "--staged" ]; then
  list_files() { git diff --cached --name-only --diff-filter=ACM; }
else
  list_files() { git ls-files; }
fi

# 自分自身とバイナリを除外（macOS の bash 3.2 でも動くよう mapfile は使わない）
targets=()
while IFS= read -r f; do
  [ -n "$f" ] || continue
  [ -f "$f" ] || continue
  [ "$f" = "$SELF" ] && continue
  case "$f" in
    LICENSE) continue ;;
  esac
  if file --mime "$f" 2>/dev/null | grep -q 'charset=binary'; then continue; fi
  targets+=("$f")
done < <(list_files)

if [ ${#targets[@]} -eq 0 ]; then
  echo "スキャン対象ファイルがありません。"
  exit 0
fi

report() { # report <LEVEL> <label> <regex>
  local level="$1" label="$2" re="$3" hits
  hits=$(grep -rEn --binary-files=without-match "$re" "${targets[@]}" 2>/dev/null)
  [ -z "$hits" ] && return 0
  if [ "$level" = "ERROR" ]; then
    echo "❌ ERROR: $label"
    errors=$((errors + 1))
  else
    echo "⚠️  WARN : $label"
    warns=$((warns + 1))
  fi
  echo "$hits" | sed 's/^/     /'
  echo
}

echo "=== 機密情報スキャン (${#targets[@]} files) ==="
echo

# --- ERROR: 実在しうるキー / 秘密鍵 ---------------------------------------
report ERROR "Anthropic API key"      'sk-ant-[A-Za-z0-9_-]{16,}'
report ERROR "OpenAI API key"         'sk-(proj-)?[A-Za-z0-9]{32,}'
report ERROR "AWS access key id"      'AKIA[0-9A-Z]{16}'
report ERROR "GitHub token"           'gh[pousr]_[A-Za-z0-9]{30,}'
report ERROR "Google API key"         'AIza[0-9A-Za-z_-]{35}'
report ERROR "Slack token"            'xox[baprs]-[A-Za-z0-9-]{10,}'
report ERROR "Stripe key"             '[sr]k_(live|test)_[A-Za-z0-9]{20,}'
report ERROR "JWT"                    'eyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.'
report ERROR "秘密鍵ブロック"          '-----BEGIN [A-Z ]*PRIVATE KEY-----'

# key/secret/password に実値らしき文字列が代入されている
# （YOUR_..., <...>, ${...}, example, xxx などのプレースホルダは除外）
assign_hits=$(grep -rEn --binary-files=without-match \
  '(api[_-]?key|secret|password|passwd|access[_-]?token|auth[_-]?token)["'"'"']?\s*[:=]\s*["'"'"'][^"'"'"']{8,}["'"'"']' \
  "${targets[@]}" 2>/dev/null \
  | grep -viE 'YOUR_|<[^>]+>|\$\{|example|placeholder|dummy|sample|xxx|redact|\.\.\.|changeme|token_here|key_here')
if [ -n "$assign_hits" ]; then
  echo "❌ ERROR: キー/パスワードらしき値の代入"
  errors=$((errors + 1))
  echo "$assign_hits" | sed 's/^/     /'
  echo
fi

# --- WARN: 個人情報 / 環境依存 --------------------------------------------
mail_hits=$(grep -rEn --binary-files=without-match \
  '[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}' "${targets[@]}" 2>/dev/null \
  | grep -viE '@example\.(com|org|net)|@(your|my)-?domain|noreply@|@users\.noreply')
if [ -n "$mail_hits" ]; then
  echo "⚠️  WARN : メールアドレス（example.com 以外）"
  warns=$((warns + 1))
  echo "$mail_hits" | sed 's/^/     /'
  echo
fi

path_hits=$(grep -rEn --binary-files=without-match \
  '(/Users/|/home/|C:\\\\Users\\\\)[A-Za-z0-9._-]+' "${targets[@]}" 2>/dev/null \
  | grep -viE '/(Users|home)/(\$|<|\{|you|user|username|name)|C:\\\\Users\\\\(<|you|user)')
if [ -n "$path_hits" ]; then
  echo "⚠️  WARN : 個人環境の絶対パス（~/ や相対パスに置き換えてください）"
  warns=$((warns + 1))
  echo "$path_hits" | sed 's/^/     /'
  echo
fi

report WARN "プライベート IP アドレス" '(^|[^0-9.])(10\.[0-9]{1,3}|192\.168|172\.(1[6-9]|2[0-9]|3[01])\.)[0-9.]+'

# --- 結果 ------------------------------------------------------------------
echo "=========================================="
if [ "$errors" -gt 0 ]; then
  echo "❌ ERROR ${errors} 件 / WARN ${warns} 件 — 公開できません。上記を修正してください。"
  exit 1
fi
if [ "$warns" -gt 0 ]; then
  echo "⚠️  WARN ${warns} 件 — 内容を目視確認してください（意図的なら無視可）。"
  exit 0
fi
echo "✅ 機密情報は検出されませんでした。"
