# HTML コンポーネント集

`assets/proposal.css` が用意しているクラスの一覧。**新しいクラスを増やす前に、ここにある組み合わせで表現できないか検討する。**

## 章

```html
<section class="chapter page-break">   <!-- page-break で章の先頭から改ページ -->
  <h2>4. 予算<span class="en">BUDGET</span></h2>
  ...
</section>
```

- `page-break` は章単位で付ける。付けすぎると余白だらけになるので、短い章は前の章に続けて流す
- `h2` の英語併記（`.en`）は元の計画書の作法。省いてもよいが、付けるなら全章に統一して付ける

## 区分バッジ

```html
<span class="st st-fixed">確定</span>
<span class="st st-todo">未手配</span>
<span class="st st-idea">提案</span>
```

凡例は各章の先頭に置く。

```html
<div class="legend">
  <span><span class="st st-fixed">確定</span> 予約済み・時刻が動かない項目</span>
  <span><span class="st st-todo">未手配</span> これから予約・決定が必要</span>
  <span><span class="st st-idea">提案</span> 動線から組んだ案（差し替え自由）</span>
</div>
```

## DAY ブロック（工程表）

```html
<div class="day">
  <div class="day-head">
    <span class="no">DAY 2 ｜ ○月○日（日）</span>
    <span class="route">X市 → Y島</span>
  </div>
  <div class="stay">宿泊：△△リゾート（3名） <span class="st st-fixed">確定</span></div>
  <table class="itinerary">
    <thead><tr><th>時刻</th><th>区分</th><th>予定</th><th>詳細</th></tr></thead>
    <tbody>
      <tr><td>12:50</td><td><span class="st st-fixed">確定</span></td>
          <td>✈ X市 → Y島 ○○便</td><td>3名。所要1時間05分</td></tr>
    </tbody>
  </table>
</div>
```

`.day` は `page-break-inside: avoid` が効いている。1日の予定が長くページに収まらない場合は、その DAY だけ `<div class="day" style="page-break-inside:auto">` で解除する。

## 表

| クラス | 用途 |
|---|---|
| （なし） | 標準。ヘッダ濃紺・偶数行に薄い背景 |
| `.kv` | 縦2列の基本情報表。左列が見出し |
| `.itinerary` | 工程表。時刻列・区分列が固定幅 |
| `.calendar` | 月間カレンダー |
| `td.num` | 数値セル。右寄せ＋等幅数字 |
| `tr.group` | 「【確定分】」のような区切り行 |
| `tr.sub` | 小計行 |
| `tr.total` | 合計行。上罫線が太くなる |

```html
<table>
  <thead><tr><th>項目</th><th>対象者</th><th>立替者</th><th>金額</th><th>備考</th></tr></thead>
  <tbody>
    <tr class="group"><td colspan="5">【確定分】</td></tr>
    <tr><td>Ⓐ 航空券（神戸⇔X市）</td><td>A・B</td><td>Aさん</td><td class="num">44,040</td><td>発券済</td></tr>
    <tr class="total"><td colspan="3">確定分 小計</td><td class="num">130,599</td><td></td></tr>
  </tbody>
</table>
```

金額は必ず `class="num"` を付ける。桁が揃わない表は読めない。

## コールアウト

```html
<div class="callout">
  <span class="label">本書における金額の扱い</span>
  確定＝領収書で確認済み。見込＝相場からの試算値。
</div>

<div class="callout warn">
  <span class="label">⚠️ 人気店の予約は2ヶ月前から</span>
  電話のみ・開店前16〜17時が繋がりやすい。取れなければ代替店へ。
</div>

<div class="callout conclusion">
  <span class="label">結論</span>
  今回の日程に大型の祭りは重なりません。混雑・価格高騰を避けられる狙い目の日程です。
</div>
```

使い分け：`callout`＝補足・前提、`warn`＝期限・リスク・失敗しやすい点、`conclusion`＝調査結果の結論。
**結論は各章の冒頭に置く。** 表を読ませてから結論を書かない。

## カード

```html
<div class="cards">          <!-- 3列。two を足すと2列 -->
  <div class="card">
    <div class="title">🌕 満月</div>
    月齢14.5。星は見えにくいが、月明かりのビーチ散歩は満月期だけの体験。
  </div>
  ...
</div>
```

「この日ならでは」「精算ルールⒶⒷⒸ」など、**並列で3つ程度**の要素に使う。

## 2カラム

```html
<div class="two-col">
  <div><h3>基本情報</h3>...</div>
  <div><h3>この時期の○○</h3>...</div>
</div>
```

表と説明文を横に並べるときに使う。表が2つ入ると窮屈になるので、片側は文章にする。

## カレンダー

```html
<table class="calendar">
  <thead><tr><th>日</th><th>月</th><th>火</th><th>水</th><th>木</th><th>金</th><th>土</th></tr></thead>
  <tbody>
    <tr>
      <td><span class="date">18</span></td>
      <td><span class="date">19</span></td>
      <td><span class="date">20</span></td>
      <td><span class="date">21</span></td>
      <td><span class="date">22</span><span class="ev deadline">宿①無料キャンセル期限</span></td>
      <td><span class="date">23</span></td>
      <td class="trip"><span class="date">24</span><span class="ev">DAY1 X市泊</span></td>
    </tr>
  </tbody>
</table>
```

`.trip` で旅行期間のセルに色を敷き、`.deadline` で期限を赤くする。月齢・イベントも `.ev` で入れる。

## TODO

```html
<div class="prio p1">🔴 今週中（〜○月上旬）</div>
<table class="todo-p1">
  <thead><tr><th>✓</th><th>No.</th><th>担当</th><th>やること</th><th>詳細・判断基準</th></tr></thead>
  <tbody>
    <tr><td>☐</td><td>TODO-01</td><td>Cさん</td><td>福岡⇔X市の航空券を予約</td>
        <td>復路は A・B の便より後にすれば空港まで一緒に動ける</td></tr>
  </tbody>
</table>
```

`.prio` は `p1`（🔴 直近）／`p2`（🟡 中期）／`p3`（🟢 直前）。

## 画像

```html
<figure>
  <img src="images/map-area.png" alt="エリア地図">
  <figcaption>海岸線: © OpenStreetMap contributors (ODbL)</figcaption>
</figure>
```

- 画像は HTML と同じ階層の `images/` に置き、**相対パス**で参照する
- 単一ファイルで配布したい場合は `data:image/png;base64,...` に埋め込む（PDF 化には不要）
- **ライセンス表記を figcaption か表紙の `.credit` に必ず残す**。CC 素材は作者名とライセンス名、OpenStreetMap は ODbL、Natural Earth はパブリックドメイン
- 写真が用意できない場合は `.cover-photos` ブロックごと削除する。空の枠が残ると壊れて見える

## フッタ注記

```html
<div class="doc-footer">
  <span>X市・Y島 旅行計画書 Rev.3</span>
  <span>作成：2026年○月○日 ／ 金額はすべて税込・円</span>
</div>
```

文書末尾に1回だけ置く。全ページ共通のフッタとページ番号が必要な場合は `scripts/build-pdf.js` を使う。

## 改ページの制御

| 目的 | 書き方 |
|---|---|
| 章の頭で改ページ | `<section class="chapter page-break">` |
| 途中で強制改ページ | `<div style="page-break-before:always"></div>` |
| 分割させない | `page-break-inside: avoid`（`.day` `.card` `.callout` `tr` には既定で適用済み） |
| 見出しだけ取り残さない | `h2` `h3` `h4` は `page-break-after: avoid` を既定で適用済み |

長い表がページをまたぐときは `<thead>` が自動で繰り返される（`display: table-header-group`）。
