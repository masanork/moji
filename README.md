# 日本語文字コード入門（moji）

公共情報システム開発のための日本語文字コード入門 —— 歴史・仕様・Unicode実装。

## 組版環境

本書は **sorane-typeset**（`sorane-dev/typeset`）を用い、明朝に **文選明朝**（`sorane-dev/moji`）、ゴシックに **Noto Sans CJK JP** を組み合わせて JIS-B5 版 PDF を組版する構成へ移行している。

- 書籍マニフェスト: `sorane-mark.toml`
- 印刷用スタイルシート: `theme/print.css`
- ビルドスクリプト: `scripts/build-pdf.sh`
- 自動ビルド CI: `.github/workflows/build-pdf.yml`

### PDF ビルド手順

1. `sorane-dev/typeset`（`cli` feature 有効）をビルドする。
2. 文選明朝（`BunsenMincho-VF.otc`）を配置し、システムに `fonts-noto-cjk`（Noto Sans/Serif CJK）等を導入する。
3. 以下のコマンドで組版とグリフ監査（`.notdef` チェック）を実行する。

```bash
SORANE_TYPESET=/path/to/sorane-typeset \
BUNSEN_MINCHO=/path/to/BunsenMincho-VF.otc \
./scripts/build-pdf.sh moji.pdf
```

## 原稿構成

全4部・14章構成（`manuscripts/` 配下）。目次は `manuscripts/toc.md` を参照。

## 関連プロジェクト

- sorane-typeset: <https://github.com/sorane-dev/typeset>
- 文選明朝（sorane-dev/moji）: <https://github.com/sorane-dev/moji>
