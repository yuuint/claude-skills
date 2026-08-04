# ソースコードから画面構造 JSON を起こす

## 読む順番

1. **エントリを決める** — 画面クラスの `build()`（Flutter）／`var body: some View`（SwiftUI）／`viewDidLoad` + xib（UIKit）
2. **外枠を剥がす** — `Scaffold` / `NavigationStack` / `SafeArea` / `Padding` / `Center` / `ConstrainedBox` は構造であって見た目ではない。`appbar` `body` `bottom` の3つに振り分けるための手掛かりとしてだけ使う
3. **子ウィジェットを追う** — 別クラス・別ファイルに切り出された子（`_Slide1()` のような private widget、カスタム View）は定義まで読みに行く。**読まずに `box` で埋めない**
4. **文字列を拾う** — `Text('...')`、`labelText:`、`hintText:`、`.navigationTitle("...")` の実リテラルをそのまま JSON に入れる。ここが「ワイヤーフレーム以上」の要
5. **状態を1つ選ぶ** — 後述

## 状態と分岐の扱い

コードは複数の状態を持つが、**1枚の図は1つの状態しか描けない**。

- `if (isLoading)` / `if (error != null)` のような分岐は、**通常時（正常系）**を選ぶ。ローディングやエラーを図にしたいなら別の screen として並べる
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
| `Icon` | `icon`、または親ノードの一部 | 単独で置かれているときだけ `icon` にする |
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
| `NavigationStack` + `.navigationTitle` / `.toolbar` | `appbar` |
| `TabView`（ルート） | `bottom` (`nav`) |
| `VStack` | `column`（最上位なら `body` の配列） |
| `HStack` | `row`（`Spacer()` は `spacer` + `flex`） |
| `Text` | `text`（`.font(.title)` → `h1`、`.caption`/`.secondary` → `caption`） |
| `Button` | `button`（`.buttonStyle(.borderedProminent)` → `filled`、`.bordered` → `outlined`、既定 → `text`） |
| `TextField` / `SecureField` | `field` |
| `List` / `Form` の `Section` | `list`（`Section` の見出しは `divider` の `label`） |
| `NavigationLink` の行 | `list.items` に `trailing: ">"` |
| `Toggle` | `toggle` |
| `Picker(.segmented)` | `segmented` |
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

- 実際の色・影・フォントを再現しない。`accent` に1色入れる以外はグレースケールに保つ
- ピクセル単位の余白の再現をしない。`gap` の既定に任せる
- アイコンの形を描かない。`icon` ノードは置き場所とラベルだけ
- 1画面に載っていないものを描き足さない。コードに無い要素を「あった方が自然だから」と足さない
