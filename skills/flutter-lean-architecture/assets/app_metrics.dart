import 'package:flutter/widgets.dart';

/// 余白・角丸・所要時間の基礎トークン。数値の散らばりをここに集約し、UI 全体の
/// 一貫性を担保する。8pt グリッド基調。
///
/// 使いどころ:
/// - `AppTheme`（角丸）と各画面（余白・アニメーション）が **同じ値** を参照する。
/// - 画面ごとに `const EdgeInsets.all(13)` のような一点物を書かない。
///
/// 値そのものはアプリの意匠に合わせて変えてよい。
/// 大事なのは「マジックナンバーを画面に散らさない」という運用。
abstract final class AppMetrics {
  // ── 余白（padding / gap） ──────────────────
  static const double s2 = 2;
  static const double s4 = 4;
  static const double s6 = 6;
  static const double s8 = 8;
  static const double s12 = 12;
  static const double s16 = 16;
  static const double s20 = 20;
  static const double s24 = 24;
  static const double s32 = 32;

  // ── 角丸（AppTheme と共有） ────────────────
  static const double rSm = 12; // 小さな要素（チップ・テキストボタン）
  static const double rField = 14; // 入力欄・ピル型ボタン
  static const double rMd = 16; // リスト行・小カード
  static const double rLg = 20; // カード・FAB
  static const double rXl = 24; // ダイアログ・ボトムシート
  static const double rPill = 999; // 完全なピル

  // よく使う BorderRadius（生成済み）
  static const BorderRadius brSm = BorderRadius.all(Radius.circular(rSm));
  static const BorderRadius brField = BorderRadius.all(Radius.circular(rField));
  static const BorderRadius brMd = BorderRadius.all(Radius.circular(rMd));
  static const BorderRadius brLg = BorderRadius.all(Radius.circular(rLg));
  static const BorderRadius brXl = BorderRadius.all(Radius.circular(rXl));
  static const BorderRadius brPill = BorderRadius.all(Radius.circular(rPill));

  // ── 所要時間 ──────────────────────────────
  /// 状態の切り替え（チェック・色）。
  static const Duration dFast = Duration(milliseconds: 180);

  /// 既定のトランジション（展開・フェード）。
  static const Duration dBase = Duration(milliseconds: 280);

  /// 大きな面の移動（シート・画面内の展開）。
  static const Duration dSlow = Duration(milliseconds: 460);
}
