#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT_EPUB="${1:-$ROOT_DIR/moji.epub}"
COVER_SOURCE="${2:-$ROOT_DIR/moji.pdf}"

SORANE_TYPESET="${SORANE_TYPESET:-/home/antigravity/sorane-dev/typeset/target/release/sorane-typeset}"
MANIFEST="$ROOT_DIR/epub-manifest.json"
EPUB_MODIFIED="${EPUB_MODIFIED:-2026-12-29T00:00:00Z}"

if [[ ! -x "$SORANE_TYPESET" ]]; then
  echo "error: sorane-typeset binary not found or not executable at $SORANE_TYPESET" >&2
  exit 1
fi
if [[ ! -f "$MANIFEST" ]]; then
  echo "error: epub-manifest.json not found at $MANIFEST" >&2
  exit 1
fi

TMP_DIR=""
cleanup() {
  if [[ -n "$TMP_DIR" && -d "$TMP_DIR" ]]; then
    rm -rf "$TMP_DIR"
  fi
}
trap cleanup EXIT

COVER_IMG=""
case "${COVER_SOURCE,,}" in
  *.pdf)
    if [[ -f "$COVER_SOURCE" ]] && command -v pdftoppm >/dev/null 2>&1; then
      TMP_DIR="$(mktemp -d "${TMPDIR:-/tmp}/moji-epub-cover.XXXXXX")"
      pdftoppm -jpeg -jpegopt quality=90 -r 240 -f 1 -l 1 "$COVER_SOURCE" "$TMP_DIR/cover"
      for candidate in "$TMP_DIR"/cover*.jpg; do
        if [[ -f "$candidate" ]]; then
          COVER_IMG="$candidate"
          break
        fi
      done
    fi
    ;;
  *.jpg|*.jpeg|*.png|*.webp|*.svg)
    if [[ -f "$COVER_SOURCE" ]]; then
      COVER_IMG="$COVER_SOURCE"
    fi
    ;;
esac

if [[ -z "$COVER_IMG" ]]; then
  COVER_IMG="$ROOT_DIR/theme/cover-bunsen-type.jpg"
fi
if [[ ! -f "$COVER_IMG" ]]; then
  echo "error: cover image not found at $COVER_IMG" >&2
  exit 1
fi

"$SORANE_TYPESET" \
  --from webpub \
  --format epub \
  --sectionize \
  --highlight \
  --allow-safe-html \
  --title "日本語文字コード入門 —— 公共情報システム開発のための歴史・仕様・Unicode実装" \
  --author "楠 正憲" \
  --lang ja \
  --publisher "楠 正憲" \
  --rights "© 楠 正憲, 2025–2026" \
  --document-id "urn:sorane:masanork:moji:2026.12" \
  --epub-modified "$EPUB_MODIFIED" \
  --cover "$COVER_IMG" \
  -o "$OUT_EPUB" \
  "$MANIFEST"
