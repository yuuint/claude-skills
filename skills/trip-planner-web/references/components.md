# 部品とセクションの割り当て

`assets/web.html` に入っている部品の一覧と、計画書（trip-planner の Markdown 一式）のどこを、どのセクションのどの部品に入れるか。**新しい CSS を足す前にここを見る。**

## 目次

1. セクションの並びと Markdown の割り当て
2. ページの骨格（ヒーロー・パネル・見出し）
3. セクションごとの部品
4. 共通の部品
5. ルート図の仕様（`scripts/route_map.py`）
6. ビルド設定（`scripts/build.py`）

---

## 1. セクションの並びと Markdown の割り当て

上から順に並べる。計画書に無い章は**セクションごと削る**（空のセクションを残さない）。メニュー（`#menu`）のリンクも合わせて消す。

| id | 英字見出し | 日本語 | 中身の出どころ | 主な部品 |
|---|---|---|---|---|
| `top` | （ヒーロー） | 旅行名・日程 | 00_サマリー 冒頭 | `.hero` `.quick` `.hero-card` |
| `pickup` | PICK UP! | この旅ならでは | 00 の「この日ならでは」 | `.picks` > `.pick`（2 列） |
| `overview` | OVERVIEW | 旅程サマリー | 00 の基本情報・参加者・決まっていないこと、やりたいこと | `.member` `.facts` `.steps` `.wishes` |
| `map` | ROUTE MAP | ルート図 | 地図（route_map.py）＋01 の移動時間の目安 | `.mapcard` `.tbl` `.facts.one` |
| `schedule` | SCHEDULE | 日別工程表 | 01_日別工程表、崩れたときの備え | `.tabs` `.day` `.tbl.sched` `.opts` `details.more` |
| `calendar` | CALENDAR | 期限と期間中の出来事 | 00 のカレンダー・イベント、07 の期限 | `.cal` `.dl-list` `.tbl` |
| `weather` | WEATHER | 天気と服装 | 00 の時期の特性 | `.stats` `.wear` |
| `activity` | ACTIVITY | アクティビティ | 05_アクティビティ | `.cards2` `.tbl` `.note`（競合） `.dl-list`（予約期限） |
| `food` | GOURMET | グルメ | 04_グルメ | `.card.fx`（確定の食事） `.area` > `.rail` > `.shop` |
| `stay` | STAY & MOVE | 宿と交通 | 06_宿とレンタカー | `.card.fx` > `.facts` `.card.td` `.tbl` |
| `budget` | BUDGET | 予算 | 02_予算、03 の個人別負担 | `.figs` `.trio` > `.person` `.tbl` |
| `settle` | SETTLEMENT | 精算ルール | 03_精算ルール（割り勘アプリのルームがあれば） | `.rules` `.split-box` `.points` `.tbl` |
| `todo` | TODO | 決めること・やること | 07_TODO | `.prio` `.todo` |
| （footer） | — | 出典・共有の注意 | 各章の出典、リサーチ資料 | `.foot` |

**パネルの色**は上から `mist`（無指定）と `white` を交互に置く。精算だけ `sea`（青）にして区切りを付け、フッターは `navy`。色付きパネルの中に表を置くときは、必ず白いカード（`.card`）か `.tw` の中に入れる（文字色が紺に戻る）。

## 2. ページの骨格

```html
<section class="panel white" id="schedule">
  <div class="wrap split">
    <div class="sh">                       <!-- 左：PC では追従、スマホでは上に積む -->
      <p class="sh-en">SCHEDULE</p>        <!-- 英字見出し。10 文字前後なら class="sh-en long" -->
      <p class="sh-ja">日別工程表</p>
      <p class="sh-desc">青と橙の予定だけ守れば、<br>旅程は成り立ちます。</p>  <!-- 結論を 1〜2 行。<br> はスマホで消える -->
      <p class="sh-note">補足（読み方・調査日など）</p>
    </div>
    <div class="body"> … 中身 … </div>   <!-- 右：本文。縦に gap で並ぶ -->
  </div>
</section>
```

- `sh-desc` には**そのセクションの結論**を書く（例：「10/21 までに、2 泊目の宿を押さえる」）。見出しの言い換えにしない
- ヒーローの `.hero-card` は日程と、出発までの**カウントダウン（日・時間・分・秒を毎秒更新）**。`#countdown` の `data-start` / `data-end` から JS が計算する
  - 書式は ISO（`2026-06-13T13:50`）。時差を省くと日本時間（+09:00）として扱うので、見る人の端末の時差に左右されない。時刻を省くと start は 0:00、end は 23:59:59
  - `data-start` は**最初の便の出発・集合の時刻**まで書く（日付だけだと 0:00 に向けて数えてしまう）。`data-end` は最後の人が帰り着く時刻
  - 見出しの日付（`[data-cd="when"]`）は `data-start` から JS が書き直す。横の `<small>` に何の時刻か（「神戸発 NH2527」など）を書く
  - 旅行中は「DAYn 旅行中」、終わったら「おかえりなさい。精算は済みましたか？」に切り替わる
  - 数字は等幅（`tabular-nums`）で、毎秒書き換えても幅が揺れない。`role="timer"` なので読み上げは毎秒割り込まない
  - 数字は**めくり時計（パタパタ）**。`b.fl[data-u]` の中に JS が桁ごとのカード（`i.dg`）を作り、変わった桁だけ上半分が倒れて下半分が起き上がる（0.24 秒×2）。日は珊瑚色、時・分・秒は紺。日は 2 桁以上（09 日）。`prefers-reduced-motion` と裏に回ったタブではめくらずに切り替える。読み上げ用に `b.fl` の `aria-label` に今の値を入れ、カードは `aria-hidden`
- `.quick` のボタンは 3〜4 個（日程・お金・やること・ルート）。リンク先はセクションの id
- ヒーロー写真のクレジットは `.hero-credit` に、ほかの写真と地図の出典はフッターに書く

## 3. セクションごとの部品

### PICK UP — `.picks` > `.pick`

写真（`.ph` に `<img>`）か SVG のイラストを上に、`tag`（`DAY2 ｜ PLACE` のような英字）・見出し・2〜3 文を下に。**PC もスマホも 2 列**。4〜6 枚が目安。写真が無いトピックは SVG で描き、`preserveAspectRatio="xMidYMid slice"` を付ける（16:9 の枠いっぱいに広げるため）。

### OVERVIEW

- `.card.member`：アバター（頭文字の丸）＋名前＋出発地、`<dl>` で往路・復路・担当。区分は `.st`（`fx` 確定／`td` 未手配／`uk` 未確認）
- `.facts`：2 列の「項目・値」タイル。`fx`／`td` で背景を区分色に
- `.steps`：決まっていないことを番号つきで（橙）。`.steps.blue` で青
- `.wishes` > `.wish`：やりたいこと。誰がいつ言ったか（`q`）と、どこで叶えるか（`a`）。叶ったものは `.wish.fx`＋`確定`

### SCHEDULE — DAY タブ＋小さめの表

```html
<div class="tabs" role="tablist" aria-label="日付">
  <button class="tab" role="tab" id="tab-d1" aria-controls="d1" aria-selected="true"><span class="en">DAY1</span><small>6/13 土</small></button>
</div>
<div class="day" id="d1" role="tabpanel" aria-labelledby="tab-d1">
  <div class="day-head"><div><p class="en">DAY 1</p><h3>日付と行程</h3></div><p class="stay">泊：宿名 <span class="st fx">確定</span></p></div>
  <div class="tw"><table class="tbl sched">
    <thead><tr><th class="t">時刻</th><th class="c">区分</th><th>予定</th><th>メモ</th></tr></thead>
    <tbody>
      <tr class="fx"><td class="t">9:00</td><td class="c"><span class="st fx">確定</span></td><td class="p"><span class="ic">✈</span><b>予定</b></td><td class="m">メモ <span class="ref">TODO-01</span></td></tr>
    </tbody>
  </table></div>
  <p class="dnote"><b>この日の注意：</b>…</p>
</div>
```

- 行の class（`fx` / `td` / `ai`）と区分ラベル（確定／未手配／AI提案）を**必ず揃える**。工程表 Markdown の区分をそのまま写す
- 行は時刻の昇順。「未定」は先頭
- スマホでは区分の列を隠し、「時刻｜予定＋その下にメモ」の 2 列に畳む（CSS が自動でやる）
- 同じ時間帯にしか入らない 2 案は `.opts` > `.opt`（推す方に `.rec`）で並べ、`.dnote` に判断材料と判断期限を書く
- 崩れたときの備え・前提（地震・火山など）は `details.more` に畳む
- タブは `role="tablist"` ごとに独立して動く。工程表のほかに、宿の候補（日ごと）などにも同じ `.tabs` > `.tab` を使ってよい（パネルの id は重ならないように）

### CALENDAR

- `.cal`：7 列。曜日見出し `.h`、月の見出し `.mon`、日のマス `.d`（`sun` `sat` `hol` `trip`）、予定 `.e`（`dl` 期限＝橙／`in` 予定＝淡色／`hol` 祝日＝緑）
- 日のマスには `data-d="YYYY-MM-DD"` を付ける。開いた日のマスに JS が `today`（水色の枠）を付けるので、**HTML に today を書かない**（書くと作った日のまま残る）
- **ラベルは 6〜8 文字に縮める**（「2泊目の宿 予約」「宿 無料取消〆 22:59※」）。スマホでは 8.5px の小さい文字で表示する。色の帯だけにしない
- `.dl-list`：期限の一覧。`td`（これから）／`fx`（済み）

### WEATHER

- `.stats`：最高・最低気温、日の入、月齢など 4 枚
- `.wear`：服装のイラスト 4 種（人のアイコン 2 種＋持ち物 2 種）。SVG はテンプレートのものを色だけ変えて使ってよい。説明は 1 行 10 文字前後に収める（長いと 1 文字だけ改行される）

### GOURMET — `.area` > `.rail` > `.shop`

エリアごとに見出し（英字＋日本語＋いつ）と、横スクロールの店カード。`.score` に点数と口コミ件数（`<small>`）。定休日でその日行けない店は `.closed` で赤く。確定している食事（宿の夕食など）は上に `.card.fx` で。

### BUDGET

- `.figs` > `.fig`：確定・見込・合計の 3 枚（合計は `.fig.sum`）。スマホでも 3 列
- `.cards3.trio` > `.card.person`：1 人あたり。スマホでも 3 列
- 内訳は `.tbl`。分担記号は `.sym` + `sA`（Ⓐ）`sB`（Ⓑ）`sB2`（Ⓑ を一部の人で等分する場合）`sC`（Ⓒ）。合計行は `tr.tot`

### SETTLEMENT（`.panel.sea`）

- `.rules` > `.card`（`a` / 無印 / `c`）：ⒶⒷⒸ の 3 枚
- `.split-box`：割り勘アプリのルーム（名前・メンバー・記録件数・URL・未登録の警告）。URL を載せる版はメンバー内に限る
- 立替バランスの表（`.pos` 受取／`.neg` 支払）、論点 `.points`

### TODO

`.prio`（`p r` NOW／`p y` SOON／`p g` BEFORE GO）で区切り、`.todo` の各行は `chk`・`meta`（番号・担当）・`w`（やること＋詳細）。期限が近いものは `li.hot`、済んだものは `li.done`。

### お知らせダイアログ（重要な変更）

改訂で**3人の行動が変わる変更**（便の時刻変更・台風や運休・宿の変更・新しい期限）があったら、開いたときにダイアログで知らせる。テンプレートの `<dialog class="notice" id="notice" data-id="YYYY-MM-DD">`。

- 1 項目＝`li.ntc`：左に 60×60 の SVG イラスト（`.ill`）、右に見出し `b` と2〜3文。警戒は `li.ntc.warn`（橙）
- 変更は**前後を並べる**：`<s>12:50→13:55</s> <b>12:35→13:40</b>（15分早い）`。行程への影響（空港に着く時刻、返却時刻など）を `.sm` で1行
- 未確認のことは未確認と書く（「便名・時刻はまだ入っていません」）。ダイアログでも計画書に無いことは書かない
- **`data-id` を改訂日に変える**と、前に「わかった」を押した人にももう一度出る。既読は `localStorage['notice-seen']` に `data-id` を入れて覚える（読めないブラウザでは毎回出る）
- 右上のベル（`#news-btn`）でいつでも開き直せる。未読のあいだは赤い点
- 閉じ方は「わかった」・Esc・背景のクリック。2つ目のボタンは関係するセクションへのリンク（`data-close` を付けると閉じてから移動する）
- 本文側にも同じ変更を反映し、変えた箇所には `<b class="chg">10/16 振替で 12:50 → 12:35</b>` のように注記する。ダイアログだけに書かない
- 伝えることが無い改訂では `<dialog>` ごと消す（ベルも出なくなる）。3〜4項目まで。多いときは大事な順に絞る

### 案の切り替え（下部メニュー `#dock`）

旅程が**2 つ以上の案に分かれている**とき（初日の過ごし方 A／B、行き先の素案 A〜E、パックか単品か など）に使う。案ごとのタブや表を縦に並べると、どれが今見ている案か分からなくなるので、**画面の下にいつも案のボタンを出し、選んだ案の中身だけを見せる**。案が 1 つなら使わない（テンプレートのコメントごと消す）。

```html
<nav class="dock" id="dock" aria-label="案の切り替え" data-jump="schedule" hidden>
  <p class="dock-lb">案を切り替える（タップでその案の工程表へ）</p>
  <div class="dock-row">
    <button class="dk" type="button" data-plan="a" style="--pc:#0d7ea3" aria-pressed="true"><i>A</i><b>海辺の町</b><small>約5.2万円</small></button>
    <button class="dk" type="button" data-plan="b" style="--pc:#e2664a" aria-pressed="false"><i>B</i><b>山の温泉</b><small>約4.8万円</small></button>
  </div>
</nav>
<!-- 本文側：案ごとに違う要素だけに data-plan-show -->
<button class="tab" role="tab" id="tab-d1a" aria-controls="d1a" data-plan-show="a" data-day="1">…</button>
<button class="tab" role="tab" id="tab-d1b" aria-controls="d1b" data-plan-show="b" data-day="1">…</button>
<div class="day" id="d1a" role="tabpanel" data-plan-show="a">…</div>
<div class="day" id="d1b" role="tabpanel" data-plan-show="b">…</div>
```

- 置き場所は `</footer>` の後・`<script>` の前。`hidden` のまま書く（JS が動いたときだけ出す。JS が動かないときは全案が縦に並ぶ）
- ボタン（`.dk`）は 2〜5 個。`data-plan` に案の id、`style="--pc:…"` に案の色、`<i>` に記号（A・B…）、`<b>` に**6 文字前後の短い名前**、`<small>` に比べる数字（1 人あたりの金額、PP など）。第一案は `aria-pressed="true"`
- 案の色は、テンプレートの色から選ぶ（青 `#0d7ea3`・珊瑚 `#e2664a`・緑 `#1e8f6e`・紫 `#7a5ea8`・金 `#b8860b`）。区分の色（確定・未手配・AI提案）と同じ意味に読まれないよう、本文の区分バッジはそのまま使う
- 本文で**案によって中身が違う要素**に `data-plan-show="a"`（複数の案で共通なら `"a b"`）を付ける。付いていない要素は全案で出る。セクションごと・表の行ごと・カードごと、どの単位でもよい
- 工程表で案ごとに違う日は、**タブとパネルの両方**に `data-plan-show` を付け、タブに同じ `data-day="1"` を付ける。案を切り替えると、同じ日のタブに自動で移る。タブの文言は「DAY1｜6/13 A 海辺」のように案の記号を入れる
- 本文の中で「この案だけ」を示したいときは `<span class="pl" style="--pc:#e2664a">B案</span>`
- `data-jump` は、ボタンを押したときにスクロールする先のセクション id（既定は `schedule`）
- 選んだ案は `localStorage['plan:<ページのパス>']` に覚え、次に開いたときもその案から出す（読めないブラウザでは第一案）
- 下へスクロールしている間は、上のバーと下部メニューが小さくなる（`body.compact`）。上へ戻す・ページの端では元に戻る
- ページの下に `body.has-dock` の余白が付くので、フッターが隠れない
- **URL の `#` を書き換えない。** アーティファクトのプレビューでは `location.hash` の書き換えが止められ、スクリプトが落ちる

## 4. 共通の部品

| 部品 | 用途 |
|---|---|
| `.card`（`.fx` `.td`） | 白いカード。区分色の背景にもできる |
| `.cards2` / `.cards3` | 2・3 列のカード並び（760px 以下で 1 列。`.trio` を足すとスマホでも 3 列） |
| `.st`（`fx` `td` `ai` `uk` `ok` `sk`） | 区分のバッジ。`sk` は「スキップ」「旧案」（灰色） |
| `tr.sk`・`.shop.sk` | **スキップした案・旧案は消さずに残す**。工程表の行・表の行・店カードに `sk` を付けると灰色＋取り消し線になる。区分バッジは `<span class="st sk">スキップ</span>`（行かないと決めた）か `旧案`（計画が変わって使わなくなった）。メモに理由（誰が何と言ったか）を書く。工程表の凡例にも `スキップ` を足す。スマホでは区分の列が隠れるので、工程表の行は題名の前に `<span class="st sk sk-m">スキップ</span>` も入れる（スマホだけ表示） |
| `.ref` | `TODO-01` などの参照（橙の英字） |
| `.note`（`.ok`） | 注意書き（砂色）／済んだこと・削れるポイント（緑） |
| `.tw` > `.tbl` | 表。狭い画面では `.tw` の中で横スクロール（`min-width:480px`）。工程表だけは `.tbl.sched` で横スクロールさせない |
| `.facts`（`.one`） | 項目・値のタイル（2 列／1 列） |
| `.steps`（`.blue`） | 番号つきの手順 |
| `.btn`（`.light`） | 紺のボタン（色付きパネルの上では `.light`） |
| `details.more` | 畳める補足 |
| `.h3` | 本文中の小見出し（水色の丸つき） |
| `.cap` | 図表の注記・出典 |

## 5. ルート図の仕様（`scripts/route_map.py`）

出発地から解散地までを 1 枚で見せる地図。**旅行先の地方全体が入るまで引く**（市街だけの拡大図にしない）。`examples/route.json` が実例。

| キー | 説明 |
|---|---|
| `bbox` / `size` | `[西, 南, 東, 北]` と `[幅, 高さ]`。本文幅いっぱいに置くので幅 900 前後 |
| `land_fill` | 陸地の塗り色（Natural Earth 50m）。地方の形が分かるので基本は付ける |
| `labels` | 地方名・海の名前・県名など |
| `points[]` | `id` `kind`（`airport` / `stay`（`fixed:true` で塗り）/ `station` / `minor` / `stop`）`name` `note` `anchor` `dx` `dy` |
| `drive[].via` | 車のルート（地点 id の順）。寄り道は別の折れ線で `dash` |
| `day_tags` | ルート上の DAY ラベル |
| `rails[]` | 鉄道。`status`（`fixed` / `todo`）`via` `label` `label_at` |
| `flights[]` | 飛行機。図の外の空港は `from_lonlat` / `to_lonlat`。`status`、曲がり方は `bend` か `ctrl`（制御点の経緯度）、ラベルは自動で画面の端に置く（`label_dx` `label_dy` で微調整、`label_at` で固定） |
| `legend` | `bottom-right`（既定）/ `bottom-left` / `top-left` / `top-right` / `false` |

同じ方向へ出る 2 便は `ctrl` をずらして線とラベルを離す。生成したら必ず画像にして重なりを確かめる（地名・ラベル・凡例・ほかの線）。

## 6. ビルド設定（`scripts/build.py`）

`assets/build.example.json` をコピーして書く。`images` / `svgs` / `snippets` のキーが web.html のプレースホルダ。`private` には**共有版に出てはいけない文字列**（本名、予約番号、マイレージ番号）を並べる。差し替え忘れの `{{...}}` と `private` の混入があれば止まる。
