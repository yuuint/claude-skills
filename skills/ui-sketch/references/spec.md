# 画面構造 JSON の仕様

`render_sketch.py` が読む JSON の全項目。`examples/` をコピーして差し替えるのが最短。

## コマンド

```bash
python3 scripts/render_sketch.py spec.json -o out.svg [--md [out.md]]
```

`--md` を付けると、図に描かれるのは**画面と番号バッジだけ**になり、以下は Markdown に分離される。

| 項目 | `--md` なし | `--md` あり |
|---|---|---|
| `title` / `subtitle` | 図の左上 | `#` 見出しと引用 |
| `step` | 枠の上のバッジ | バッジは図に残り、`##` の番号にもなる |
| `name` | 枠の上 | `##` 見出し |
| `arrow` | 矢印のラベル | 「前の画面からの遷移」の行（矢印は図に残る） |
| `caption` | 枠の下 | 見出し直下の本文 |
| `annotations` | バッジ＋枠下の凡例 | バッジは図に残り、本文は No./対象/遷移先/説明の表 |
| `continues` | 枠の外の ↓ とアルファベット | 「↓ この画面はさらに下に続く（A）」「A の続き」 |
| `show_if` / `enable_if` | （図には出ない） | 「表示・活性条件」の表 |
| `notes` | 図の最下部 | 「注記」の箇条書き |

## トップレベル

```json
{
  "title": "支払い登録画面",
  "subtitle": "画面仕様書 3.2",
  "device": "phone",
  "size": [300, 640],
  "accent": "#3f6bd8",
  "style": "clean",
  "flow": false,
  "screens": [ { ... } ],
  "notes": ["図の下に小さく置く補足"]
}
```

| キー | 既定 | 内容 |
|---|---|---|
| `title` / `subtitle` | なし | 図の左上の見出し |
| `device` | `phone` | `phone` / `tablet` / `web` / `bare`（枠なし） |
| `size` | 端末既定 | `[幅, 高さ]` で内側サイズを上書き |
| `accent` | 青 | 操作要素の色。ブランド色を1色だけ入れられる |
| `style` | `clean` | `sketch` にすると枠線が二重になり手描き感が出る |
| `flow` | `false` | `true` で画面の間に遷移の矢印を描く |
| `screens` | 必須 | 画面の配列。左から順に横並びになる |
| `notes` | なし | 図の最下部の注記 |

## screen

```json
{
  "step": "1",
  "name": "グループ画面",
  "arrow": "招待",
  "bg": "#ffffff",
  "appbar": { "leading": "back", "title": "支払いを登録", "actions": ["保存"], "align": "left", "id": "bar" },
  "body": [ ...ノード... ],
  "bottom": { "type": "nav", "items": ["ホーム", "履歴", "設定"], "active": 0 },
  "fab": { "id": "add" },
  "overlay": { "type": "dialog", "title": "...", "children": [ ... ] },
  "scroll": true,
  "caption": "枠のすぐ下に置く1〜2文",
  "annotations": [ { "n": 1, "target": "amount", "text": "..." } ]
}
```

- `step` … 枠の上に付ける番号バッジ。手順書で使う
- `continues` … **1画面が長くて複数の枠に分かれるとき**に付ける。`true` なら A, B, C… を自動で採番。
  文字を直接書いてもよい（`"continues": "A"`）
- `arrow` … `flow: true` のとき、**この画面に入る矢印**に付くラベル
- `appbar.title_style` … `"large"` にすると、ツールバーの下に大きな見出しが1行ぶら下がる。
  **iOS の `.navigationTitle` は既定でこれ**（`.toolbarTitleDisplayMode(.inline)` を書いていなければ large）。
  Material の large app bar も同じ。`title_h` で高さを変えられる（既定 40）
- `appbar.leading` … `back` / `menu` / `close`、または任意のアイコン名。
  **注釈を付けたいときは `{"icon": "help-circle", "id": "help"}` と書く**（ヘルプボタンなど、左上から別画面へ移る導線は多い）。
  **配列も渡せる**：`["chevron-left", {"icon":"help-circle","id":"help"}]`。
  システムの戻る + 独自ボタンが左上に並ぶ画面は多いので、戻るを省くと実機と別物になる
- `appbar.actions` … 文字列。1文字ならアイコン枠、2文字以上ならテキストボタンとして描く。
  `{"icon": "...", "id": "..."}` / `{"label": "...", "id": "..."}` で id を振れる
- `bottom.type` … `nav`（タブバー）または `buttons`（`children` にノード）。`nav` は `ids` で各タブに注釈用 id を振れる。
  `buttons` の `children` には `row` も置けるので、「トグル＋主ボタン」のような並びも作れる

```json
"bottom": { "type": "buttons", "children": [
  { "type": "row", "gap": 10, "align": "center", "children": [
    { "type": "toggle", "label": "連続登録", "on": false, "w": 110, "id": "cont" },
    { "type": "button", "label": "記録する", "shape": "pill", "flex": 1, "id": "submit" }
  ]}
]}
```

- `overlay.type` … `dialog` / `sheet` / `toast`。`dialog` と `sheet` は背面が暗くなる
- `scroll` … `true` で下端に破線を引き「下に続く」ことを示す。**本文が枠に収まらないときは警告が出るので、要素を削るかこれを付ける**

## 長い画面を分ける（続き記号）

1画面がスマホの高さに収まらないときは、枠を複数に分けて `continues` でつなぐ。

```json
"screens": [
  { "name": "設定", "continues": true, "scroll": true, "body": [ ... ] },
  { "name": "設定（続き）", "body": [ ... ] }
]
```

- 続く側の枠の**下**に「↓ ⓐ」、受ける側の枠の**上**に「ⓐ ↓」が出て、枠へ矢印が伸びる
- 文字は `continues` を書いた順に A, B, C… 3枚以上に分けても続く
- **「上」「下」のような日本語の見出しに頼らない。** 枠が3つ以上、または縦に折り返して並ぶと意味が通らなくなる
- `scroll: true` も併せて付けると、枠の下端に破線が出て「下に続く」ことが二重に伝わる
- Markdown 側にも「↓ この画面はさらに下に続く（**A**）」「**A** の続き」が入る

**画面遷移（`flow` と `arrow`）とは別物。** 続き記号は同じ画面のスクロール、
遷移の矢印は別画面への移動を表す。1枚の図で混ぜてもよいが、意味を取り違えないこと。

## ノード

すべてのノードは `type` が必須。`id` を付けると `annotations` の `target` に指定できる。

どのノードにも次の共通キーを付けられる。

| キー | 効果 |
|---|---|
| `id` | `annotations` の `target` から参照できる |
| `disabled` | 不透明度 42% で描く（非活性の見た目） |
| `show_if` | **図には出ないが Markdown の「表示・活性条件」表に載る。**条件付きで表示/非表示になる要素にだけ書く |
| `enable_if` | 同上。条件を満たさないと非活性になる要素に書く |

| type | 主なキー | 描かれるもの |
|---|---|---|
| `text` | `text`, `variant`(`h1`/`h2`/`body`/`label`/`caption`), `align`, `color`, `max_lines`, `strike` | 文字。折り返しは自動。`strike: true` で取り消し線（済み・無効の表現） |
| `filler` | `lines`, `last` | 文言未確定の段落を表すグレーのバー |
| `button` | 下記 | ボタン。既定は幅いっぱい |
| `field` | `label`, `placeholder`, `value`, `trailing`, `icon`(`search`), `box_h` | 入力欄。`value` があれば入力済みの表示 |
| `image` | `h`, `label` | 対角線入りの画像・図の領域 |
| `list` | `items[]`（`title`,`subtitle`,`leading`,`trailing`,`id`）または `count`, `dividers`, `subtitle_lines` | 一覧。`count` だけ渡すと中身なしの行になる |
| `card` | `title`, `children`, `pad`, `gap`, `bg`, `fg` | 枠付きのまとまり。`bg` を塗ると中の文字が `fg` になる（1枚だけ強調するカード用） |
| `row` | `children`, `gap`, `align`(`top`/`center`/`bottom`) | 横並び。子に `w`（px）か `flex`（比率）を付ける |
| `column` | `children`, `gap` | 縦並び（入れ子用） |
| `chips` | `items[]`, `active`, `variant` | 丸いタグ。幅で自動的に折り返す。`variant:"icon"` で円形アイコンチップ |
| `tabs` | `items[]`, `active`(index) | 下線付きタブ |
| `segmented` | `items[]`, `active`(index) | セグメンテッドコントロール |
| `toggle` | `label`, `on` | ラベル＋スイッチの行 |
| `check` | `label`, `checked`, `shape`(`radio`) | チェック／ラジオの行 |
| `divider` | `label`, `h` | 区切り線。`label` を入れると中央に文字が入る |
| `table` | `columns[]`, `rows[][]`, `widths[]` | 表。`widths` は合計 1.0 の比率 |
| `notice` | `text`, `tone`(`info`/`warn`) | 注意書きのボックス |
| `avatar` | `size`, `label` | 円形のプレースホルダ |
| `icon` | `size`, `label` | アイコンの置き場所（形は描かない）＋説明 |
| `box` | `h`, `label`, `dash` | 中身を描かない任意の領域 |
| `dots` | `count`, `active`, `align` | ページインジケータ（PageView / TabView のドット） |
| `spacer` | `h` または `flex: true` | 余白。`flex` は残り全部を埋める |

`list` の `leading` は `avatar` / `check` / `radio` / **アイコン名**。`trailing` に `">"` を入れると矢印になる。
`subtitle` は行の幅に合わせて**2行まで折り返す**（`subtitle_lines` で変更可、`1` にすると1行で丸める）。
一覧の説明文は実機でも折り返すので、**短く言い換えずコードの文言をそのまま入れてよい**。

### button の指定

```json
{ "type": "button", "label": "記録", "variant": "filled", "icon": "plus-box",
  "shape": "pill", "bg": "#d64545", "fg": "#ffffff", "align": "center" }
```

| キー | 値 | 既定 |
|---|---|---|
| `variant` | `filled` / `outlined` / `text` / `danger` | `filled` |
| `shape` | `rounded` / `pill`（左右が半円） / `square` | `rounded` |
| `radius` | `rounded` のときの角丸（px） | 8 |
| `align` | `center` / `left` / `right`（ラベルの寄せ） | `center` |
| `bg` / `fg` / `border` | 色を直接指定（16進）。グラデーションは非対応 | テーマ由来 |
| `icon` | アイコン名。ラベルの左に入る | なし |
| `w` | 幅（px）。省略時は親の幅いっぱい | 親幅 |
| `font_size` / `weight` | 文字サイズ・太さ | 12.5 / `600` |

### chips の `variant: "icon"`（円形アイコンチップ）

カテゴリ選択・メンバー選択のように、**丸が横に並ぶ選択 UI** を表す。
`items` は `{"label": ..., "icon": ..., "id": ..., "color": ...}`。`icon` を省くとラベルだけの丸になる（メンバーのアバター選択など）。

```json
{ "type": "chips", "variant": "icon", "active": 0, "items": [
  { "label": "飲食", "icon": "silverware-fork-knife" },
  { "label": "交通", "icon": "car-back" },
  { "label": "宿泊", "icon": "bed" }
]}
```

| キー | 内容 |
|---|---|
| `active` | 選択中。**インデックス／ラベル／その配列**（複数選択のとき） |
| `active_color` | 選択中の丸の色。既定は `accent`。**要素ごとに選択色が違う UI で使う**（メンバー＝ピンク、カテゴリ＝アクセント色 など） |
| `scroll` | `true` で折り返さず1行に並べ、右端で切る。**実機が横スクロールする列はこれ**（切れた丸が「まだ続く」ことを示す） |
| `items[].color` | その丸だけ色を変える。円形のアクションボタンが色分けされている画面で使う |

- `scroll` を付けない場合は幅で折り返す。**実機がスクロールするのに折り返して全件並べると、実機より場所を取る図になる**

### アイコン

`icon` ノード、`button.icon`、`list.leading`、`appbar.leading` / `appbar.actions`、
`bottom`(nav) の `items`、`fab.icon` でアイコン名を指定できる。

```json
{ "type": "icon", "name": "cog", "size": 26, "label": "設定" }
{ "leading": "account-plus", "title": "メンバーの設定" }
"actions": [{ "icon": "share-variant", "id": "share" }, { "label": "保存" }]
```

- 名前は **MDI のケバブケース**（`cog`, `share-variant`, `map-marker` …）が正
- **SF Symbols（`square.and.arrow.up`, `person.crop.circle`）と Flutter の `Icons.*`（`check_circle_outline`）はそのまま書いてよい。**エイリアスで MDI 名に寄せる。`_outline` / `.fill` などの語尾は無視される
- 収録は約70個。未収録の名前は角丸の面で代用し、警告（stderr）で名前を知らせる。収録一覧は `scripts/icons.py` の `ICONS`
- **生活カテゴリ**（家計簿・旅行・EC のカテゴリ選択で使う）も収録済み:
  `silverware-fork-knife`（飲食）/ `cart`（買い物）/ `car-back`（交通）/ `airplane`（飛行機）/
  `train`（鉄道）/ `bed`（宿泊）/ `pool`（アクティビティ）/ `bank`（金融・集金）/ `dots-horizontal-circle`（その他）。
  `fork.knife` `car` `bed.double.fill` `figure.open.water.swim` `yensign.bank.building` `ellipsis.circle`
  などの SF Symbols 名、`restaurant` `shopping_cart` `directions_car` などの Material 名からも引ける
- `appbar.actions` の文字列は、アイコン名として解決できればアイコン、できなければテキストボタンになる

## annotations

```json
{ "n": 1, "target": "amount", "text": "数値のみ。3桁ごとに区切る。", "side": "right" }
{ "n": 2, "target": "submit", "to": "確認ダイアログ", "text": "押すと確認へ。" }
```

- `target` は同じ画面内のノードの `id`。見つからないとエラーで止まる
- `n` は**図全体で通し番号**。画面をまたいでも 1 から続けて振る（2枚目が 1 に戻ると凡例と対応が取れない）
- バッジは**枠の外**に出て、引き出し線で要素とつながる。番号と本文は枠の下に凡例として並ぶ
- 番号が近すぎるときは自動で下にずらす
- `side` は `right`（既定）か `left`。引き出し線は要素の端から水平に出るので、
  **`row` の左側の要素に右向きの線を引くと右隣を横切る**。その場合は `side: "left"` にする
- **3つ以上並んだ `row` の「真ん中」の要素には注釈を付けられない。** 左右どちらに出しても隣を横切る。
  この場合は個々の子ではなく **`row` 自体に `id` を振って1つの注釈にまとめる**
  （本文で「左＝…／中＝…／右＝…」と書き分ける）
- **`to` を書くと「画面遷移」扱いになり、バッジが丸（赤）から四角（緑）に変わる。**
  Markdown の表にも「遷移先」列が増える。**別画面・シート・ダイアログへ移る導線には必ず `to` を付ける**
- 1つの要素に複数の番号を振ってよい（同じ `target` を複数の注釈から指せる）

## 端末サイズ

| device | 内側サイズ | 用途 |
|---|---|---|
| `phone` | 300 × 640 | スマホ画面 |
| `tablet` | 440 × 620 | タブレット・iPad |
| `web` | 620 × 430 | ブラウザ枠つき（`url` を指定するとアドレスバーに入る） |
| `bare` | 320 × 640 | 端末枠なし。部分図・コンポーネント単体 |
