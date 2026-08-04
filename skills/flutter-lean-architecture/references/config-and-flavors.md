# 環境切替（dev / stg / prod）

Flutter の flavor を native 側で作り込まず、**`--dart-define-from-file` の JSON 1 枚**で切り替える。
ビルド設定の分岐が Xcode / Gradle に散らないのが利点。

## config/dev.json（例）

```json
{
  "APP_ENV": "dev",
  "API_BASE_URL": "https://api-dev.example.com",
  "ENABLE_LOGGING": "true"
}
```

`config/stg.json` / `config/prod.json` も同じキー構成で用意する。**キーを増やしたら 3 つ全部に足す**
（片方だけ足すと、その環境で無言の既定値に落ちて事故る）。

## core/config/app_config.dart（例）

```dart
/// --dart-define-from-file で渡された環境値の唯一の読み取り口。
/// 各画面や repository が String.fromEnvironment を直接呼ばない。
abstract final class AppConfig {
  static const String env = String.fromEnvironment('APP_ENV', defaultValue: 'dev');
  static const String apiBaseUrl = String.fromEnvironment('API_BASE_URL');
  static const bool enableLogging =
      bool.fromEnvironment('ENABLE_LOGGING', defaultValue: false);

  static bool get isProd => env == 'prod';
}
```

- `String.fromEnvironment` は **const コンテキストでしか解決されない**。`final` で受けると空になるので
  必ず `static const` にする。
- 既定値は「開発時に安全な側」に倒す（本番 URL を既定値にしない）。

## 秘密情報の扱い

**`config/*.json` に秘密鍵を書かない。** `--dart-define` の値はビルド成果物に埋め込まれ、
アプリバイナリから読み取れる。

| 入れてよい | 入れてはいけない |
|---|---|
| API のベース URL | API のシークレット、サーバ側の署名鍵 |
| 公開前提のクライアント ID | データベースの認証情報 |
| 機能フラグ | 第三者に使われると課金される鍵 |

`prod.json` に本番の値を書く場合、そのファイルをリポジトリに含めるかはユーザーに確認する。
含めない運用にするなら `config/prod.json` を `.gitignore` に入れ、サンプルとして
`config/prod.example.json` を置く。

## デバッグ用フラグ

スクリーンショット撮影やデモ用のフラグも同じ仕組みで渡せる。

```bash
flutter run --dart-define-from-file=config/dev.json --dart-define=HIDE_ADS=true
```

**リリースビルドでは付けない。** 付けたまま提出する事故を防ぐため、リリース手順のチェックリストに
「デバッグフラグを付けていないこと」を入れる（→ `app-store-submission` スキル）。

## コマンド早見

```bash
# 実行
flutter run --dart-define-from-file=config/dev.json
flutter run -d chrome --dart-define-from-file=config/dev.json

# ビルド
flutter build apk    --dart-define-from-file=config/prod.json
flutter build appbundle --dart-define-from-file=config/prod.json
flutter build ipa    --dart-define-from-file=config/prod.json
flutter build web    --dart-define-from-file=config/prod.json

# テスト（テストからも AppConfig を参照するので必要）
flutter test --dart-define-from-file=config/dev.json
```
