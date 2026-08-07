# ソースコードから画面構造 JSON を起こす

## 読む順番

1. **エントリを決める** — 画面クラスの `build()`（Flutter）／`var body: some View`（SwiftUI）／`viewDidLoad` + xib（UIKit）
2. **外枠を剥がす** — `Scaffold` / `NavigationStack` / `SafeArea` / `Padding` / `Center` / `ConstrainedBox` は構造であって見た目ではない。`appbar` `body` `bottom` の3つに振り分けるための手掛かりとしてだけ使う
3. **子ウィジェットを追う** — 別クラス・別ファイルに切り出された子（`_Slide1()` のような private widget、カスタム View）は定義まで読みに行く。**読まずに `box` で埋めない**
4. **文字列を拾う** — `Text('...')`、`labelText:`、`hintText:`、`.navigationTitle("...")` の実リテラルをそのまま JSON に入れる。ここが「ワイヤーフレーム以上」の要
5. **状態を1つ選ぶ** — 後述

## 遷移と条件は必ず拾う

コードを読むときに、次の2つは**図に描く見た目より優先して**書き出す。

**1. 別画面・シート・ダイアログへ移る導線 → 注釈に `to` を付ける**

| 見つけ方（Flutter） | 見つけ方（SwiftUI / UIKit） |
|---|---|
| `Navigator.push` / `context.go` / `context.push` | `NavigationLink` / `.navigationDestination` |
| `showDialog` / `showModalBottomSheet` / `showGeneralDialog` | `.sheet` / `.fullScreenCover` / `.alert` / `.confirmationDialog` |
| `GoRoute` の `path`（遷移先はパスで書く） | `dismiss()` / `popToRoot`（「前の画面へ戻る」も遷移） |

`to` には遷移先の**画面クラス名かルート**を書く（`RoomTrans`、`/rooms/:id`、`確認ダイアログ` など）。
**押しても何も起きない要素と、画面が変わる要素は、読み手にとって別物である。** 混ぜない。

**2. 条件付きで出る／押せる要素 → `show_if` / `enable_if` を付ける**

| コードの形 | 書くキー |
|---|---|
| `if (cond) Widget(...)` / `if cond { View() }` / `.opacity(0)` | `show_if` |
| `Visibility` / `if (x) ... else ...` の片側だけ描く | `show_if` |
| `onPressed: cond ? f : null` / `.disabled(!cond)` / `enabled:` | `enable_if` |
| `.opacity(cond ? 1.0 : 0.4)` と `.disabled` の併用 | `enable_if`（不透明度も本文に書く） |

**常に表示・常に活性の要素には書かない。** 全要素に条件を書くと、本当に条件付きの要素が埋もれる。
条件の文言はコードの式そのままではなく、**読み手が判断できる日本語**にする
（`!wariModel.isRoomOwner` → 「オーナーのみ操作できる」）。

図の側で非活性を見せたいときは、そのノードに `disabled: true` を足す（不透明度が落ちる）。

## 状態と分岐の扱い

コードは複数の状態を持つが、**1枚の図は1つの状態しか描けない**。

- `if (isLoading)` / `if (error != null)` のような分岐は、**通常時（正常系）**を選ぶ。ローディングやエラーを図にしたいなら別の screen として並べる
- `SingleChildScrollView` / `ScrollView` / `List` で縦に長い画面は、1枚の枠に押し込まず**枠を分けて `continues` でつなぐ**。無理に詰めると文字が潰れて図の意味がなくなる
- `ListView.builder` は**3件**を目安に固定件数で描く（`list` の `items` を3つ、または `count: 3`）
- ダークモード分岐（`Theme.of(context).brightness`）は無視してライトを描く
- 文言がサーバ由来・変数で決まる場合は、代表的な値を入れて `caption` に「文言は API 由来」と書く。**架空の実データ（実在の人名・金額・予約番号など）は入れない**

## Flutter / Dart → ノード

| Flutter | ノード | 備考 |
|---|---|---|
| `Scaffold(appBar: AppBar(...))` | `appbar` | `title` の `Text`、`leading`、`actions` を拾う |
| `AppBar.actions` の `IconButton` | `appbar.actions` に1文字 | アイコンは形を描かないので `"＋"` などの1文字で十分 |
| `Scaffold(bottomNavigationBar:)` | `bottom` | `NavigationBar`/`BottomNavigationBar` → `type: "nav"`、`SafeArea(Padding(ElevatedButton))` → `type: "buttons"` |
| `Scaffold(floatingActionButton:)` | `fab` | |
| `Column` / `ListView`（直下） | `body` の配列 | `body` 自体が縦並びなので `column` で包まない |
| `Column`（入れ子） | `column` | |
| `Row` | `row` | `Expanded(flex: n)` → 子の `flex: n`、`SizedBox(width: n)` → 子の `w: n` |
| `Text` | `text` | `style.fontSize` が大きい → `variant: "h1"`／`h2`、小さい・グレー → `caption` |
| `ElevatedButton` / `FilledButton` | `button` (`filled`) | |
| `OutlinedButton` | `button` (`outlined`) | |
| `TextButton` | `button` (`text`) | |
| `TextField` / `TextFormField` | `field` | `decoration.labelText` → `label`、`hintText` → `placeholder`、`suffixText` → `trailing` |
| `Card` / `Container(decoration: BoxDecoration(border/borderRadius))` | `card` | |
| `ListTile` | `list.items` の1件 | `leading` / `title` / `subtitle` / `trailing` がそのまま対応 |
| `ListView.builder` / `ListView.separated` | `list` | `count: 3` |
| `Image` / `CachedNetworkImage` / `Map` 系 | `image` | `label` に「地図」「写真」など何が入るかを書く |
| `Icon(Icons.settings)` | `icon` の `name`（`settings`） | `Icons.*` の名前をそのまま書けばエイリアスで解決される |
| `IconButton` | `appbar.actions` の `{"icon": "..."}`、または `button` の `icon` | |
| `CircleAvatar` | `avatar` | |
| `Chip` / `FilterChip` / `ChoiceChip` の並び | `chips` | |
| `TabBar` | `tabs` | |
| `SegmentedButton` / `CupertinoSegmentedControl` | `segmented` | |
| `SwitchListTile` / `Row(Text, Switch)` | `toggle` | |
| `CheckboxListTile` / `RadioListTile` | `check`（`shape: "radio"`） | |
| `Divider` | `divider` | |
| `DataTable` / `Table` | `table` | |
| `SnackBar` | `overlay` (`toast`) | |
| `showDialog` / `AlertDialog` | `overlay` (`dialog`) | |
| `showModalBottomSheet` | `overlay` (`sheet`) | |
| `SizedBox(height: n)` | `spacer` (`h: n`) | 12 前後なら既定の `gap` に任せて省く |
| `Spacer()` / `Expanded()`（縦） | `spacer` (`flex: true`) | |
| `PageView` | 画面を複数の `screens` に分ける | 1枚に重ねない |
| ページインジケータ（ドットの `List.generate`） | `dots` | `count` は表示ページ数 |

## SwiftUI → ノード

| SwiftUI | ノード |
|---|---|
| `NavigationStack` + `.navigationTitle` / `.toolbar` | `appbar`。**`.toolbarTitleDisplayMode(.inline)` が無ければ `"title_style": "large"`**（iOS の既定は大きな見出し。inline と決めつけると実機と別物になる） |
| 横スクロールする丸アイコンの選択列（`ScrollView(.horizontal)` + `Circle().overlay{Image+Text}`） | `chips` の `variant: "icon"` + `scroll: true`。選択色が accent と違うなら `active_color` |
| 丸いアクションボタンが色違いで並ぶ（`Circle().foregroundColor(...)` + アイコン + ラベル） | `chips` の `variant: "icon"` に `items[].color` |
| `.navigationTitle` の既定の寄せ | iOS の inline タイトルは**中央**。`"align": "center"` を明示する（このスキルの既定は左寄せ） |
| `TabView`（ルート） | `bottom` (`nav`) |
| `VStack` | `column`（最上位なら `body` の配列） |
| `HStack` | `row`（`Spacer()` は `spacer` + `flex`） |
| `Text` | `text`（`.font(.title)` → `h1`、`.caption`/`.secondary` → `caption`） |
| `Button` | `button`（`.buttonStyle(.borderedProminent)` → `filled`、`.bordered` → `outlined`、既定 → `text`） |
| `TextField` / `SecureField` | `field` |
| `List` / `Form` の `Section` | `list`。**見出しは `{"type":"text","variant":"label","color":"soft"}`**（左寄せの小見出しになる。`divider` は中央寄せの区切り線なので iOS の見出しには向かない） |
| `Section` の見出しの右にボタンがある | `row` に `text`(`flex:1`) と `button`(`w` 指定) を並べる |
| `NavigationLink` の行 | `list.items` に `trailing: ">"` |
| `.sheet` の中身（`NavigationStack` を持たない） | `appbar` を使わず、`body` の先頭に `text`(`h1`) で見出しを置く |
| `Toggle` | `toggle` |
| `Picker(.segmented)` | `segmented` |
| `Image(systemName: "gear")` | `icon` の `name`（`gear`） |
| `Image` / `AsyncImage` / `Map` | `image` |
| `GroupBox` / `.background(...).cornerRadius(...)` | `card` |
| `.sheet` | `overlay` (`sheet`) |
| `.alert` / `.confirmationDialog` | `overlay` (`dialog`) |
| `Divider` | `divider` |
| `.padding` / `.frame` | ノードにしない（余白は既定の `gap` に任せる） |

## UIKit / Storyboard

Storyboard・xib は XML なので、`<label>` `<button>` `<textField>` `<tableView>` の要素と `text=` 属性を拾えばそのまま対応が付く。
ただし**制約（Auto Layout）から正確な位置は起こさない**。上から下への並び順だけ取り、あとは `body` の縦並びとして描く。ラフ画なのでそれで足りる。

## やらないこと

- 影・グラデーション・カスタムフォントを再現しない
- ピクセル単位の余白の再現をしない。`gap` の既定に任せる
- アイコンを厳密に再現しない。収録の線画で近いものを当て、無ければ角丸の面で済ませる
- 1画面に載っていないものを描き足さない。コードに無い要素を「あった方が自然だから」と足さない

色は例外的に、**ボタンなど「色が意味を持つ要素」だけ** `bg` / `fg` で指定してよい
（削除＝赤、主操作＝アクセント色など）。背景全体や文字色まで塗り始めるとモックになる。
