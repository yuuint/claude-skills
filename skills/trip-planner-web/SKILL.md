---
name: trip-planner-web
description: trip-planner が作成した旅行計画書の Markdown 一式を、印刷用のページ区切りのない Web 版のしおり（スマホ対応の 1 枚のページ）に組み上げる。全面写真のヒーロー、角丸パネルを重ねたセクション、左に英字見出し・右に中身の 2 列、DAY タブ付きの工程表、横スクロールの店カード、旅行先の地方全体と飛行機の線を描いたルート図などを持ち、claude.ai のアーティファクト用と、単体で開ける HTML の 2 種類を同時に出力する。ユーザーが旅行計画書やしおりを Web ページ・HTML・アーティファクトにしたい、スマホで見られる形にしたい、LINE で配りたい、サイトのような見た目にしたいと言ったときに使う。Use when the user wants to turn a trip plan or itinerary into a web page, mobile-friendly travel guide, single-file HTML, or artifact.
---

# 旅行計画書 → Web 版のしおり

`trip-planner` の Markdown 一式（00_サマリー〜07_TODO）を、**画面で読むためのしおり**にする。旅行中にスマホで「今日の予定」「店」「期限」をすぐ引けること、PC で計画を詰めるときにも全体が見渡せることが目的。印刷して配る PDF は `trip-planner-pdf` が別に作る。

## 大原則

1. **変換ではなく組み直し。** Markdown をそのまま HTML にしない。内容を読み、`assets/web.html` の部品に割り当て直す（`references/components.md` の割り当て表）。
2. **内容は足さない・減らさない。** 計画書に無い予定・金額・評価を書かない。区分（確定／未手配／AI提案）、金額（確定／見込）、※未確認、出典と調査日の書き方は Markdown と同じにする。紙面の都合で情報を落とすときはユーザーに確認する。
3. **見やすいが、縦に長くなりすぎない。** 文字を大きくしすぎない。スマホでも並べられるものは 2〜3 列にし、工程表は表、カレンダーは小さい文字で残す（`references/design.md` の 4 章）。
4. **ユーザーの既存のテイストを優先する。** 過去の旅行フォルダに web.html や CLAUDE.md、メモがあれば、それを複製して中身だけ差し替える。テンプレートの配色に勝手に戻さない。
5. **リンクで共有される前提で書く。** 予約番号・本名・マイレージ番号は載せない（`build.json` の `private` で機械的に止める）。立替の金額や割り勘ルームの URL を載せるなら、メンバー内限定だとユーザーに伝える。

## 成果物

```
<旅行フォルダ>/出力/
├── tools/
│   ├── web.html          # 編集する元（assets/web.html をコピーして中身を差し替える）
│   ├── build.json        # assets/build.example.json をコピーして書く
│   ├── pics/             # 写真（ヒーロー 1 枚＋PICK UP 用 2〜5 枚）
│   └── geo/              # ルート図の仕様 JSON と生成した SVG
├── web/<名前>.html + img/  # アーティファクト用（img/ を参照）
└── <名前>.html             # 単体で開ける HTML（写真・地図を埋め込み済み）
```

## 手順

### 1. 入力を読む

- Markdown 一式を全部読む。Rev・更新日・未確認の項目・TODO 番号を控える
- `出力/tools/` に既存の web.html があるか、隣の旅行フォルダに過去の web.html・CLAUDE.md があるかを見る（あればそれを土台にする）
- 印刷版（trip-planner-pdf の template.html）があれば、内容をそれと揃える

### 2. 作業フォルダを用意する

```bash
mkdir -p 出力/tools/pics 出力/tools/geo
cp <skill>/assets/web.html 出力/tools/web.html
cp <skill>/assets/build.example.json 出力/tools/build.json
```

### 3. 写真と地図

- **写真**：ライセンスを表記できるもの（Wikimedia Commons など）を選ぶ。**ダウンロードする前に、ファイル名・出典・おおよそのサイズを示してユーザーの許可を取る。** まず小さいサムネイルで候補を見比べ、採用分だけ長辺 1400px 前後で取得して `pics/` へ。クレジット（撮影者・ライセンス）はヒーローとフッターに書く
- **地図**：`scripts/route_map.py` で、**旅行先の地方全体が入るまで引いた**ルート図を作る。車のルート、予約済みの便（青）、未確認の便・鉄道（橙の破線）、宿（塗り＝確定／白抜き＝未手配）。図の外の空港へ向かう便は弧の向きだけ描く。仕様は `references/components.md` の 5 章、実例は `examples/route.json`

  ```bash
  python3 <skill>/scripts/route_map.py 出力/tools/geo/route.json -o 出力/tools/geo/route-map.svg
  ```

  海岸線は OpenStreetMap（Overpass API）から初回だけ取得する（データの取得なので、写真と同じくユーザーに一言断ってから）。取れないときは `--no-coast`。生成したら画像にしてラベルの重なりを直す。

### 4. web.html を書き換える

- セクションの並びと中身の出どころは `references/components.md` の 1 章。計画書に無い章はセクションごと消し、メニューのリンクも消す
- 各セクションの `sh-desc` には**そのセクションの結論**を 1〜2 行で（「10/21 までに 2 泊目の宿を押さえる」）
- 工程表は行の class（`fx` / `td` / `ai`）と区分ラベルを Markdown の区分どおりに。時刻の昇順
- カレンダーのラベルは 6〜8 文字に縮める。マスには `data-d="YYYY-MM-DD"` を付け、`today` は書かない（JS が付ける）
- **重要な変更（便の時刻・台風・宿の変更・新しい期限）は `#notice` のダイアログでも知らせる。**改訂日を `data-id` に入れ、イラスト付きで前後を並べる（`references/components.md` の「お知らせダイアログ」）。無ければ `<dialog>` ごと消す
- **旅程が 2 つ以上の案に分かれているとき**（初日の A／B、行き先の素案、買い方の違いなど）は、下部メニュー `#dock` のコメントを外して案のボタンを書き、案ごとに違う要素に `data-plan-show` を付ける（`references/components.md` の「案の切り替え」）。案ごとのタブを並べて済ませない
- ヒーローのカウントダウンは `#countdown` の `data-start` に**最初の便・集合の時刻まで**書く（`2026-10-24T13:50`、日本時間）。日・時間・分・秒のめくり時計で毎秒動く
- サンプルの文言（Aさん、X市、◯◯、「一言で」など）が残っていないか、最後に grep で確かめる

### 5. ビルドする

```bash
python3 <skill>/scripts/build.py 出力/tools/build.json
```

アーティファクト用（`web/<名前>.html`＋`img/`）と単体 HTML ができる。差し替え忘れのプレースホルダや `private` の文字列があれば止まる。

### 6. 検品する

```bash
python3 <skill>/scripts/check_layout.py 出力/<名前>.html --shots <作業用の一時ディレクトリ>
```

- 375px と 1280px で「はみ出し 0 件・横スクロールなし」になるまで直す
- ページの高さとセクションごとの高さを見る（数万 px のセクションがあれば列が潰れている）
- 出力された画像を上から全部見る。ヒーロー、PICK UP、工程表、カレンダー、色付きパネルの中の文字、地図
- 区分の色と金額の合計が Markdown と一致しているか

CSS を直すときは `references/design.md` の 6 章（実際に起きた不具合）を先に読む。後から足した上書きがメディアクエリを打ち消すなど、同じ失敗をしやすい。

### 7. 公開・共有する

- **アーティファクト**：`web/<名前>.html` を公開し、`img/*.jpg` を `files` で一緒に載せる。既に公開済みなら**同じ URL を更新**する（リンクを配り直さずに済む）
- **単体 HTML**：`出力/<名前>.html` をユーザーに渡す。LINE や共有フォルダでそのまま配れる
- 共有範囲の注意（立替の金額・割り勘 URL が入っていること）を一言添える

### 8. 改訂する

計画が変わったら **Markdown → 印刷版（あれば）→ web.html** の順に直し、Rev と更新日を上げて build → check をやり直す。旅行フォルダの CLAUDE.md にビルドと検品のコマンドを書いておくと、次の改訂で迷わない。

## よくある修正依頼

| 依頼 | 対処 |
|---|---|
| 文字が大きい・スマホで縦に長い | design.md 4 章の密度表まで下げる。スマホでも並べられる部品を 2〜3 列に |
| PICK UP を 2 列に | テンプレートは既定で 2 列（スマホも 2 列） |
| 工程表を表で見たい | `.tbl.sched`（既定）。カードに戻さない |
| カレンダーを文字で見たい | ラベルを短くして 8.5px で残す（色の帯だけにしない） |
| 地図が近すぎる | bbox を地方全体まで広げ、`land_fill` を付ける。飛行機の線も入れる |
| 服装を絵で | `.wear` の人のアイコン 2 種＋持ち物 2 種 |
| 大事な変更をすぐ気づかせたい | `#notice` のダイアログ（イラスト＋変更前後）。`data-id` を改訂日にすると全員にもう一度出る |
| 「あと何日」を秒まで | テンプレートは既定で日・時間・分・秒のカウントダウン（めくり時計で 1 桁ずつパタパタめくれる）。`data-start` に便の時刻まで入れる |
| 案が分かれて見にくい・今どの案か分からない | 下部メニュー `#dock`（案のボタンを画面の下に常に出す）。案ごとの要素に `data-plan-show`、DAY タブには `data-day` も |
| スクロール中は上下のバーを小さく | `#dock` を使うページでは既定で `body.compact` になる |
| 印刷したい | trip-planner-pdf で A4 版を作る（Web 版には印刷用の区切りを入れない） |

## 環境

| 必要なもの | 用途 |
|---|---|
| Python 3.8+ | build.py・route_map.py・check_layout.py（標準ライブラリのみ） |
| trip-map スキル | route_map.py が scripts/geo.py を使う（同じフォルダ、同じリポジトリ、`~/.claude/skills/trip-map` の順に探す。`TRIP_MAP_SCRIPTS` で指定可） |
| Google Chrome / Chromium / Edge | check_layout.py の計測・撮影（`CHROME_PATH` で指定可） |

### claude.ai のチャット（Code 以外）で使うとき

`scripts/package_claude_ai.sh` で、trip-map の `geo.py` を同梱した zip を作り、claude.ai の設定の「スキル」からアップロードする。チャットの実行環境には次の制約がある。

- Chrome が無いので、6 の check_layout.py は動かない。代わりに、公開したアーティファクトをスマホと PC で開いて確かめる。
- 外部への通信が制限されていることがある。写真は、ユーザーが会話に添付したものを使う。海岸線は `--no-coast` で描く。
- 旅行フォルダが無いので、計画書の Markdown は会話に添付してもらう。出力は作業フォルダに作り、ダウンロードできる形で渡す。
