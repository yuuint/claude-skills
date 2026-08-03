# claude-skills

Claude Code / Claude アプリで使える **Agent Skills** の公開コレクションです。
旅行、プログラム開発、日常作業など、用途別のスキルを順次追加していきます。

> Agent Skills とは：`SKILL.md` にまとめた手順書を Claude に読み込ませ、特定のタスクで自動的に専門的な振る舞いをさせる仕組みです。関連する作業が来たときだけ Claude が自分で読み込むため、常時コンテキストを消費しません。

## スキル一覧

| スキル | カテゴリ | 説明 |
|---|---|---|
| [trip-planner](skills/trip-planner/) | 旅行 | 複数人の国内旅行の計画書を Markdown 一式で作成・改訂。日別工程表（確定／未手配／提案の区分）、確定額と見込額を分けた予算、出発地の違いを考慮した割り勘精算、グルメ・アクティビティ候補、期限を逆算した TODO まで。 |
| [trip-planner-pdf](skills/trip-planner-pdf/) | 旅行 | 上記の Markdown 一式を A4 の提案書スタイル PDF に組み上げる。印刷用 CSS とコンポーネント集つき。Chrome のヘッドレス印刷を使うため追加インストール不要。 |
| [trip-map](skills/trip-map/) | 旅行 | 旅程に載せる地図を SVG で生成。広域ルート図（Natural Earth）、海岸線つきエリア地図（OpenStreetMap）、路線模式図の3種類。Python 標準ライブラリのみで動作。 |

## インストール

### 個人用（全プロジェクトで使う）

```bash
git clone https://github.com/yuuint/claude-skills.git
cp -r claude-skills/skills/<skill-name> ~/.claude/skills/
```

### プロジェクト単位（チームで共有する）

```bash
cp -r claude-skills/skills/<skill-name> <your-project>/.claude/skills/
```

### 最新版に追従する（シンボリックリンク）

```bash
ln -s "$(pwd)/claude-skills/skills/<skill-name>" ~/.claude/skills/<skill-name>
```

インストール後、Claude Code で `/help` またはスキルに関連する依頼をすると自動的に読み込まれます。

## リポジトリ構成

```
claude-skills/
├── skills/                  # 公開スキル本体（1 ディレクトリ = 1 スキル）
│   └── <skill-name>/
│       ├── SKILL.md         # 必須。フロントマター + 手順
│       ├── reference.md     # 任意。詳細リファレンス
│       └── scripts/         # 任意。スキルが使う補助スクリプト
├── templates/SKILL.md       # 新規スキルのひな形
├── scripts/scan-secrets.sh  # 公開前の機密情報チェック
├── CLAUDE.md                # Claude への作業指示（機密情報禁止ルール等）
└── CONTRIBUTING.md          # スキル追加の手順
```

## 機密情報について

このリポジトリは公開です。**API キー・トークン・個人情報・絶対パス・実データは一切含めません。**
すべてのスキルはプレースホルダのみを使用し、コミット前に [`scripts/scan-secrets.sh`](scripts/scan-secrets.sh) と GitHub Actions による自動スキャンを通しています。

万一機密情報の混入を発見した場合は Issue でご連絡ください。

## ライセンス

[MIT](LICENSE)
