# スキルの追加・変更ガイド

## 1. 大前提：機密情報を含めない

このリポジトリは公開です。次のものは**絶対に**コミットしないでください。

- API キー、トークン、パスワード、秘密鍵
- 氏名、メールアドレス、電話番号、住所
- 個人環境の絶対パス（`/Users/<name>/...` など）
- 社内 URL、内部ホスト名、プライベート IP
- 顧客データ、予約番号、口座情報などの実データ

代わりに `YOUR_API_KEY`、`user@example.com`、`~/`、`<project-root>` のようなプレースホルダを使います。

コミット前に必ず：

```bash
./scripts/scan-secrets.sh
```

`git commit` のたびに自動チェックしたい場合（任意・ローカル設定）：

```bash
ln -s ../../scripts/scan-secrets.sh .git/hooks/pre-commit
```

## 2. スキルを作る

```bash
mkdir -p skills/<skill-name>
cp templates/SKILL.md skills/<skill-name>/SKILL.md
```

- `<skill-name>` は小文字ケバブケース（例: `travel-itinerary`, `code-review-ja`）
- ディレクトリ名とフロントマターの `name` を一致させる
- Claude と対話しながら作る場合は、そのまま「`skills/<skill-name>` にスキルを作りたい」と依頼してください。`CLAUDE.md` のルールに従って作成されます。

### SKILL.md の必須要件

```yaml
---
name: skill-name
description: 何をするスキルか。いつ使うか（トリガーとなる語や状況）。Use when ...
---
```

- `description` が起動精度を決めます。「何を」だけでなく「**いつ使うか**」を必ず入れてください。
- 本体は簡潔に。長い手順やリファレンスは同ディレクトリの `reference.md` などに分離し、SKILL.md から相対パスで参照します。
- 補助スクリプトは `skills/<skill-name>/scripts/` に配置します。

### 品質チェックリスト

- [ ] 特定の個人・組織・環境に依存しない汎用的な内容になっている
- [ ] プレースホルダ以外の実データが含まれていない
- [ ] 実際に Claude に読み込ませて意図通り起動・動作することを確認した
- [ ] `README.md` のスキル一覧に 1 行追加した
- [ ] `./scripts/scan-secrets.sh` が通る

## 3. 動作確認

```bash
cp -r skills/<skill-name> ~/.claude/skills/
```

Claude Code を再起動し、そのスキルが起動してほしい依頼を投げて、意図通り読み込まれるか確認します。

## 4. Pull Request

- 1 PR = 1 スキル（または関連する 1 つの変更）
- PR には「何のためのスキルか」「どう動作確認したか」を記載
- CI（GitHub Actions）で機密情報スキャンが自動実行されます。ERROR があるとマージできません。
