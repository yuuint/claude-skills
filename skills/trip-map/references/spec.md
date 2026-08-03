# 仕様ファイル（JSON）の書き方

3種類のスクリプトはいずれも JSON を1つ受け取り、SVG を1つ出力する。
`examples/` に動作する実例がある。**まずコピーして数値を差し替えるのが早い。**

共通のキー：

| キー | 既定値 | 意味 |
|---|---|---|
| `title` | `""` | SVG の `<title>`。図のキャプションは HTML 側で付ける |
| `size` | 図ごと | `[幅, 高さ]`（px）。A4 の本文幅は 900px 相当で考えると収まりがよい |
| `pad` | 18〜20 | 描画領域の内側余白 |
| `attribution` | 図ごと | 出典表記。**消さない**（下記ライセンスの項を参照） |

---

## 1. route_map — 広域ルート図

```json
{
  "title": "移動ルート全体図",
  "bbox": [128.0, 31.0, 142.5, 37.0],
  "size": [900, 480],
  "graticule": 4,
  "resolution": "50m",
  "points": [
    { "name": "羽田空港", "code": "HND", "lon": 139.7811, "lat": 35.5533, "anchor": "right" }
  ],
  "routes": [
    { "from": "ITM", "to": "HND", "label": "DAY1 ○○便 09:00→10:10", "status": "fixed" },
    { "from": "FUK", "to": "HND", "label": "DAY1 福岡発（未手配）", "status": "todo",
      "bend": -0.1, "label_dy": 16 }
  ]
}
```

| キー | 説明 |
|---|---|
| `bbox` | `[西, 南, 東, 北]`。地点がすべて入るよう、上下左右に1度ほど余裕を持たせる |
| `graticule` | 経緯線の間隔（度）。広域は 4、狭域は 1〜2 |
| `resolution` | 陸地データの精度。`50m`（既定・日本列島の形が分かる）／`110m`（粗いが軽い）／`10m`（重い） |
| `points[].code` | 空港コードなど。`routes` の `from`/`to` はこの `code`（無ければ `name`）で参照する |
| `points[].anchor` | ラベルの向き。`right`（既定）/`left`/`top`/`bottom` |
| `routes[].status` | `fixed`＝実線（濃紺）／`todo`＝破線（赤）／`idea`＝点線（青緑）。工程表の区分と揃える |
| `routes[].bend` | 弧の曲がり具合。既定 0.12。**往復を描くときは片方を負値**にして線を分ける |
| `routes[].label_dy` | ラベルの上下微調整（px）。**ラベルが重なったらここで逃がす** |

初回実行時に Natural Earth のデータを取得し、`~/.cache/trip-map/` に保存する。2回目以降は通信しない。

---

## 2. area_map — エリア地図（海岸線つき）

```json
{
  "title": "エリア地図",
  "bbox": [134.13, 34.42, 134.62, 34.58],
  "size": [760, 380],
  "scale_km": 10,
  "simplify_px": 0.7,
  "labels": [ { "text": "小豆島", "lon": 134.30, "lat": 34.47, "size": 13 } ],
  "pois": [
    { "name": "土庄港", "lon": 134.1830, "lat": 34.4880, "note": "フェリー発着", "anchor": "left" },
    { "name": "寒霞渓", "lon": 134.2800, "lat": 34.5090, "note": "港から車約30分",
      "anchor": "top", "highlight": true }
  ],
  "links": [
    { "from": "土庄港", "to": "寒霞渓", "kind": "drive", "label": "約30分" }
  ]
}
```

| キー | 説明 |
|---|---|
| `bbox` | **狭くする。** 広いほど Overpass の応答が重く、海岸線も潰れる。島1つ＋周辺が目安 |
| `scale_km` | 縮尺バーの長さ（km）。省略すると描かない |
| `simplify_px` | 海岸線の間引き幅（px）。既定 0.7。大きくすると軽く・粗くなる |
| `pois[].note` | 名前の下に小さく出る補足。**所要時間を入れると計画書として機能する** |
| `pois[].highlight` | `true` で赤い大きめの点。その日の目玉に使う |
| `links[].kind` | `drive`（実線）／`ferry`（破線）／`walk`（点線） |
| `labels` | 点を伴わない地名。島名・地域名に使う |

海岸線は Overpass API から取得し、bbox ごとに `~/.cache/trip-map/` へキャッシュする。
繋がらないときは `--no-coast` で海岸線なし（位置関係のみ）の図を出せる。

---

## 3. transit_map — 路線模式図

```json
{
  "title": "市街の路線模式図",
  "size": [880, 290],
  "line": {
    "name": "○○モノレール", "color": "#e8710a", "width": 8,
    "stations": ["空港", "A駅", "B駅", "C駅", "D駅", "E駅"]
  },
  "highlights": ["B駅", "D駅"],
  "markers": [
    { "at": "B駅", "name": "宿泊ホテル", "note": "駅から徒歩約12分", "side": "top" }
  ],
  "notes": ["空港 → B駅 約11分・約270円"]
}
```

| キー | 説明 |
|---|---|
| `line.stations` | 駅名を順に並べる。**等間隔に描かれる**（実距離は反映しない） |
| `highlights` | 強調する駅（宿・目的地の最寄り）。赤い輪になる |
| `markers[].at` | 引き出し元の駅名。`stations` に無い名前はエラー |
| `markers[].side` | `top`（既定）／`bottom`。上下に振り分けると重ならない |
| `notes` | 図の下部に出る補足。所要時間・運賃を入れる |

座標を使わないため通信不要。**駅数が8を超えると窮屈**になるので、区間を絞るか `size` の幅を広げる。

---

## 座標の調べ方

- 地名から経緯度を得るには OpenStreetMap の Nominatim（https://www.openstreetmap.org/ で検索して URL の `#map=` を見る）が手軽
- **小数点以下4桁で十分**。それ以上の精度は図では区別できない
- 得た座標が意図した場所か、生成した図を見て必ず確認する。1桁間違えると海の上に点が出る

## ライセンス（守ること）

生成した SVG には出典表記が入る。**これを消して使ってはいけない。**

| データ | ライセンス | 表記 |
|---|---|---|
| Natural Earth（陸地） | パブリックドメイン | `陸域: Natural Earth (public domain)` |
| OpenStreetMap（海岸線） | ODbL | `海岸線: © OpenStreetMap contributors (ODbL)` |

`attribution` キーで文言は変えられるが、**出典そのものを削らない**こと。

## Overpass API を使うときの作法

公共の無料サービスなので、負荷をかけない。

- bbox は必要最小限にする
- 同じ bbox は自動でキャッシュされる。**キャッシュを消して繰り返し叩かない**
- 混雑時は 429／504 が返る。スクリプトは3回まで待って再試行し、それでも失敗したら中断する
- 大量・定期的な取得が必要になったら、Overpass ではなく地域抽出データ（Geofabrik など）を検討する
