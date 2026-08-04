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
| `annotations` | バッジ＋枠下の凡例 | バッジは図に残り、本文は No./対象/説明の表 |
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
- `arrow` … `flow: true` のとき、**この画面に入る矢印**に付くラベル
- `appbar.leading` … `back` / `menu` / `close`
- `appbar.actions` … 文字列。1文字ならアイコン枠、2文字以上ならテキストボタンとして描く
- `bottom.type` … `nav`（タブバー）または `buttons`（`children` にノード）。`nav` は `ids` で各タブに注釈用 id を振れる
- `overlay.type` … `dialog` / `sheet` / `toast`。`dialog` と `sheet` は背面が暗くなる
- `scroll` … `true` で下端に破線を引き「下に続く」ことを示す。**本文が枠に収まらないときは警告が出るので、要素を削るかこれを付ける**

## ノード

すべてのノードは `type` が必須。`id` を付けると `annotations` の `target` に指定できる。

| type | 主なキー | 描かれるもの |
|---|---|---|
| `text` | `text`, `variant`(`h1`/`h2`/`body`/`label`/`caption`), `align`, `color`, `max_lines` | 文字。折り返しは自動 |
| `filler` | `lines`, `last` | 文言未確定の段落を表すグレーのバー |
| `button` | `label`, `variant`(`filled`/`outlined`/`text`/`danger`), `w`, `align` | ボタン。既定は幅いっぱい |
| `field` | `label`, `placeholder`, `value`, `trailing`, `icon`(`search`), `box_h` | 入力欄。`value` があれば入力済みの表示 |
| `image` | `h`, `label` | 対角線入りの画像・図の領域 |
| `list` | `items[]`（`title`,`subtitle`,`leading`,`trailing`,`id`）または `count`, `dividers` | 一覧。`count` だけ渡すと中身なしの行になる |
| `card` | `title`, `children`, `pad`, `gap` | 枠付きのまとまり |
| `row` | `children`, `gap`, `align`(`top`/`center`/`bottom`) | 横並び。子に `w`（px）か `flex`（比率）を付ける |
| `column` | `children`, `gap` | 縦並び（入れ子用） |
| `chips` | `items[]`, `active` | 丸いタグ。幅で自動的に折り返す |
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

`list` の `leading` は `avatar` / `check` / それ以外（角丸の箱）。`trailing` に `">"` を入れると矢印になる。

## annotations

```json
{ "n": 1, "target": "amount", "text": "数値のみ。3桁ごとに区切る。", "side": "right" }
```

- `target` は同じ画面内のノードの `id`。見つからないとエラーで止まる
- バッジは**枠の外**に出て、引き出し線で要素とつながる。番号と本文は枠の下に凡例として並ぶ
- 番号が近すぎるときは自動で下にずらす
- `side` は `right`（既定）か `left`。引き出し線は要素の端から水平に出るので、
  **`row` の左側の要素に右向きの線を引くと右隣を横切る**。その場合は `side: "left"` にする

## 端末サイズ

| device | 内側サイズ | 用途 |
|---|---|---|
| `phone` | 300 × 640 | スマホ画面 |
| `tablet` | 440 × 620 | タブレット・iPad |
| `web` | 620 × 430 | ブラウザ枠つき（`url` を指定するとアドレスバーに入る） |
| `bare` | 320 × 640 | 端末枠なし。部分図・コンポーネント単体 |
