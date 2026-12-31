# 日本語文字コード入門（moji）

公共情報システム開発のための日本語文字コード入門 —— 歴史・仕様・Unicode実装。

## ダウンロード（PDF / EPUB）

最新版の組版済み PDF（A5・Tagged PDF）および EPUB 3.3（リフロー型）は [GitHub Releases](https://github.com/masanork/moji/releases) からダウンロードできます。

- 最新版 PDF 直接リンク: <https://github.com/masanork/moji/releases/latest/download/moji.pdf>
- 最新版 EPUB 3.3 直接リンク: <https://github.com/masanork/moji/releases/latest/download/moji.epub>
- 別冊『行政事務標準文字 総覧・異体字グループ標本帳』（A4・全1,349頁・MJ/GJ 全件＋異体字数降順クラスタ統合グループ［4〜5字:2段組／2〜3字:3段組］・PDF 内部リンク付き）: <https://github.com/masanork/moji/releases/latest/download/moji-repertoire.pdf>
  - ※別冊は `mji.00602` / `MJIH00201` / `MJSU 1.2.0`（IPA / 文字情報技術促進協議会）および GJS 異体字クラスタ（`clusters_direct.csv`）を利用しているため、本編とは分離し **CC BY-SA 2.1 JP** で配布しています。
- チェックサム: <https://github.com/masanork/moji/releases/latest/download/SHA256SUMS.txt>

## 組版環境

本書は **sorane-typeset**（`sorane-dev/typeset`）を用い、明朝に **文選明朝**（`sorane-dev/moji`）、ゴシックに **Noto Sans CJK JP** を組み合わせて A5 版 PDF および EPUB 3.3 を生成しています。

- PDF 用マニフェスト / スタイルシート: `sorane-mark.toml`, `theme/print.css`
- EPUB 用マニフェスト / スタイルシート: `epub-manifest.json`, `theme/epub.css`
- ビルドスクリプト: `scripts/build-pdf.sh`, `scripts/build-epub.sh`
- 別冊（行政事務標準文字 総覧・異体字グループ標本帳）カタログ生成スクリプト: `scripts/build-repertoire-catalog.py`（`sorane-typeset --from catalog` 入力 JSON を生成）
- 自動ビルド・検証・リリース CI: `.github/workflows/build-pdf.yml`

### ローカルでの PDF / EPUB ビルド手順

1. `sorane-dev/typeset`（`cli` feature 有効）をビルドする。
2. 文選明朝（`BunsenMincho-VF.otc`）を配置し、システムに `fonts-noto-cjk`（Noto Sans/Serif CJK）や `poppler-utils`（`pdftoppm`）を導入する。
3. 以下のコマンドで PDF 組版・グリフ監査（`.notdef` チェック）および EPUB 3.3 ビルドを実行する。

```bash
SORANE_TYPESET=/path/to/sorane-typeset \
BUNSEN_MINCHO=/path/to/BunsenMincho-VF.otc \
./scripts/build-pdf.sh moji.pdf

SORANE_TYPESET=/path/to/sorane-typeset \
./scripts/build-epub.sh moji.epub moji.pdf
```

EPUB 3.3 ビルドでは、`moji.pdf` の表紙（1ページ目）をラスタライズして書籍カバー画像として埋め込みます（第2引数に任意の画像ファイルを指定することも可能です）。

### 新しいリリースの発行

GitHub Releases で新しいリリースを作成（`v*` タグ）するか、Actions の **Build Book PDF** ワークフローを `release_tag` 付きで手動実行すると、`moji.pdf`、`moji.epub`、`SHA256SUMS.txt` が自動でビルド・検証（W3C EPUBCheck 含む）・添付されます。

## 原稿構成

全4部・16章＋付録（実務検証テストベクタ・主要規格リファレンス）（`manuscripts/` 配下）。目次は `manuscripts/toc.md` を参照。

## 関連プロジェクト

- sorane-typeset: <https://github.com/sorane-dev/typeset>
- 文選明朝（sorane-dev/moji）: <https://github.com/sorane-dev/moji>
