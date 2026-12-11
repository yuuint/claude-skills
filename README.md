# claude-skills

Claude Code / Claude アプリで使える **Agent Skills** の公開コレクションです。
旅行、プログラム開発、日常作業など、用途別のスキルを順次追加していきます。

> Agent Skills とは：`SKILL.md` にまとめた手順書を Claude に読み込ませ、特定のタスクで自動的に専門的な振る舞いをさせる仕組みです。関連する作業が来たときだけ Claude が自分で読み込むため、常時コンテキストを消費しません。

## スキル一覧

| スキル | カテゴリ | 説明 |
|---|---|---|
| [trip-planner](skills/trip-planner/) | 旅行 | 複数人の国内旅行の計画書を Markdown 一式で作成・改訂。日別工程表（確定／未手配／提案の区分）、確定額と見込額を分けた予算、出発地の違いを考慮した割り勘精算、グルメ・アクティビティ候補、期限を逆算した TODO まで。 |
| [trip-planner-pdf](skills/trip-planner-pdf/) | 旅行 | 上記の Markdown 一式を A4 の提案書スタイル PDF に組み上げる。印刷用 CSS とコンポーネント集つき。Chrome のヘッドレス印刷を使うため追加インストール不要。 |
| [trip-planner-web](skills/trip-planner-web/) | 旅行 | 上記の Markdown 一式を、印刷用のページ区切りのない Web 版のしおり（スマホ対応の 1 枚のページ）に組み上げる。全面写真のヒーロー、角丸パネルのセクション、DAY タブ付きの小さめの工程表、案が分かれたときに画面下で案を切り替える下部メニュー、横スクロールの店カード、地方全体と飛行機の線を描いたルート図。アーティファクト用と単体で開ける HTML を同時に出力し、375px／1280px でのはみ出し・高さを自動で検品する。 |
| [trip-map](skills/trip-map/) | 旅行 | 旅程に載せる地図を SVG で生成。広域ルート図（Natural Earth）、海岸線つきエリア地図（OpenStreetMap）、路線模式図の3種類。Python 標準ライブラリのみで動作。 |
| [app-store-submission](skills/app-store-submission/) | アプリ開発 | App Store Connect / Google Play Console の全入力項目を、値付きのチェックリストに落とす。コード外の申請ブロッカー（プライバシーポリシー、プライバシーマニフェスト、フィーチャーグラフィック）を先に洗い出し、広告・解析 SDK とプライバシー申告の矛盾を潰す。一般アプリが実際に落ちるリジェクト条項の事例集つき。 |
| [aso-store-copy](skills/aso-store-copy/) | アプリ開発 | ストア掲載コピー（アプリ名・サブタイトル・キーワード・説明文）を作成。App Store と Google Play で検索インデックスの仕組みが違う点を踏まえて欄ごとに語を配分し、実在しない機能を書かないための禁則を先に決める。 |
| [spec-driven-dev](skills/spec-driven-dev/) | 開発プロセス | 実装前に仕様書（spec）を書き、設計判断は ADR に1枚ずつ残す進め方。spec は常に「現在の仕様」だけを書き、変更時は差分を追記せず本文を書き換える。テンプレートと運用ルールつき。 |
| [flutter-lean-architecture](skills/flutter-lean-architecture/) | アプリ開発 | コード生成を使わない Flutter 構成。feature-first + 軽量レイヤード、Riverpod の手書き provider、`--dart-define-from-file` による環境切替、余白・角丸・duration のトークン集約。コード生成を限定解禁する条件も規定。 |
| [exam-prep](skills/exam-prep/) | 学習 | 資格試験の対策を「要点まとめ → 即時採点の単一 HTML 模擬試験 → 採点結果から間違いの《型》を分析 → 型を逆向きから問う追加問題」のループで回す。集計ではなく、複数の誤答に共通するパターンを言語化することに主眼を置く。依存なしの模試テンプレートつき。 |
| [ui-sketch](skills/ui-sketch/) | アプリ開発 | Flutter/Dart・SwiftUI/Swift の UI コードから、画面のラフ画（ワイヤーフレーム以上・モック未満）を SVG/PNG で生成。要素の採番、画面遷移の区別、長い画面の続き記号（A/B/C）に対応し、`--md` で図には UI と採番だけ残して文言・遷移先・表示/活性条件を Markdown に分離する。アイコンは MDI 名で指定（SF Symbols・`Icons.*` はエイリアスで解決）。Python 標準ライブラリのみ（PNG 化のみ Chrome）。 |
| [app-design-philosophy](skills/app-design-philosophy/) | 設計・UX | アプリの UI/UX 判断の基準を1枚のドキュメントにまとめる。ヒアリングからトレードオフ表・避ける語彙・良い文言/悪い文言の実例を引き出し、生成される UI がフレームワークのデフォルトに落ちるのを防ぐ。 |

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
