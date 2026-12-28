#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT_PDF="${1:-$ROOT_DIR/moji.pdf}"

SORANE_TYPESET="${SORANE_TYPESET:-/home/antigravity/sorane-dev/typeset/target/release/sorane-typeset}"
BUNSEN_MINCHO="${BUNSEN_MINCHO:-/home/antigravity/fonts/bunsen-mincho/BunsenMincho-v0.24.0/BunsenMincho-VF.otc}"
BUNSEN_GOTHIC="${BUNSEN_GOTHIC:-/home/antigravity/fonts/bunsen-gothic/BunsenGothic-v0.24.0/BunsenGothic-VF.otc}"

if [[ ! -x "$SORANE_TYPESET" ]]; then
  echo "error: sorane-typeset binary not found or not executable at $SORANE_TYPESET" >&2
  exit 1
fi
for f in "$BUNSEN_MINCHO" "$BUNSEN_GOTHIC"; do
  if [[ ! -f "$f" ]]; then
    echo "error: required Bunsen font not found at $f" >&2
    exit 1
  fi
done

FONT_ARGS=(
  # Primary book typography: 文選明朝 / 文選ゴシック (load ALL OTC faces: MJ face + GJ face)
  --font-family "文選明朝=${BUNSEN_MINCHO}:*"
  --font-family "文選ゴシック=${BUNSEN_GOTHIC}:*"
  --font-collection "cjk:${BUNSEN_MINCHO}"
  --font-collection "regular:${BUNSEN_MINCHO}"
  --font-collection "bold:${BUNSEN_GOTHIC}"
)

# Regional CJK faces (for explicit JP/SC/TC/KR glyph comparison and CJK fallback)
if [[ -f /usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc ]]; then
  FONT_ARGS+=(
    --font-family "Noto Serif CJK JP=/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc:0"
    --font-family "Noto Serif CJK KR=/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc:1"
    --font-family "Noto Serif CJK SC=/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc:2"
    --font-family "Noto Serif CJK TC=/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc:3"
  )
fi
if [[ -f /usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc ]]; then
  FONT_ARGS+=(
    --font-family "Noto Serif CJK JP:bold=/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc:0"
    --font-family "Noto Serif CJK KR:bold=/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc:1"
    --font-family "Noto Serif CJK SC:bold=/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc:2"
    --font-family "Noto Serif CJK TC:bold=/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc:3"
  )
fi
if [[ -f /usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc ]]; then
  FONT_ARGS+=(--font-family "Noto Sans CJK JP=/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc:0")
fi
if [[ -f /usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc ]]; then
  FONT_ARGS+=(--font-family "Noto Sans CJK JP:bold=/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc:0")
fi

# Monospace & Latin serif/symbol fallbacks
if [[ -f /usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf ]]; then
  FONT_ARGS+=(
    --font-mono /usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf
    --font-family "DejaVu Sans Mono=/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
  )
fi
if [[ -f /usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf ]]; then
  FONT_ARGS+=(--font-family "DejaVu Sans Mono:bold=/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf")
fi
if [[ -f /usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf ]]; then
  FONT_ARGS+=(--font-family "DejaVu Serif=/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf")
fi
if [[ -f /usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf ]]; then
  FONT_ARGS+=(--font-family "DejaVu Serif:bold=/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf")
fi
if [[ -f /usr/share/fonts/truetype/freefont/FreeSerif.ttf ]]; then
  FONT_ARGS+=(--font-family "FreeSerif=/usr/share/fonts/truetype/freefont/FreeSerif.ttf")
fi
if [[ -f /usr/share/fonts/opentype/unifont/unifont.otf ]]; then
  FONT_ARGS+=(
    --font-family "Unifont=/usr/share/fonts/opentype/unifont/unifont.otf"
    --font-cjk /usr/share/fonts/opentype/unifont/unifont.otf
  )
fi
if [[ -f /usr/share/fonts/opentype/unifont/unifont_upper.otf ]]; then
  FONT_ARGS+=(
    --font-family "Unifont Upper=/usr/share/fonts/opentype/unifont/unifont_upper.otf"
    --font-cjk /usr/share/fonts/opentype/unifont/unifont_upper.otf
  )
fi

AUDIT_FLAGS=(--audit-glyphs)
if [[ "${FAIL_ON_MISSING_GLYPHS:-0}" == "1" ]]; then
  AUDIT_FLAGS=(--fail-on-missing-glyphs)
fi

exec "$SORANE_TYPESET" \
  "${FONT_ARGS[@]}" \
  --highlight \
  "${AUDIT_FLAGS[@]}" \
  --title "日本語文字コード入門 —— 公共情報システム開発のための歴史・仕様・Unicode実装" \
  --lang ja \
  -o "$OUT_PDF" \
  "$ROOT_DIR/sorane-mark.toml"
