#!/usr/bin/env python3
"""Build the full repertoire & variant-group catalog JSON for moji-repertoire.pdf.

Uses BunsenMincho-VF.otc's actual cmap (Format 12 + Format 14) as the single source
of truth for glyph reachability so rendered glyphs and IDs always match with zero
.notdef entries (including the 122 JIS X 0213:2004 default-glyph overrides such as
MJ029194 円鯖 / MJ029195 月鯖).

NOTE: Reads CC BY-SA 2.1 JP datasets (mji.00602.xlsx, MJIH00201.csv, MJSU.1.2.0.json,
and MJ substitute map). Keep generated JSON/PDF strictly isolated in the companion
volume (dist/moji-repertoire.pdf) and never commit generated artifacts or raw data.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Set, Tuple

from fontTools.ttLib import TTCollection

DEFAULT_FONT = Path("/Users/masanork/Library/Fonts/BunsenMincho-VF.otc")
DEFAULT_MJ_SOURCES = Path("/Users/masanork/Downloads/BunsenMincho-v0.24.0/MJ/sources.tsv")
DEFAULT_MJ_IVS = Path("/Users/masanork/Downloads/BunsenMincho-v0.24.0/MJ/Moji_Joho.tsv")
DEFAULT_GJ_SOURCES = Path("/Users/masanork/Downloads/BunsenMincho-v0.24.0/GJ/sources.tsv")
DEFAULT_MJI_XLSX = Path("/Users/masanork/repo/gjs/data/sources/MJ/mji.00602.xlsx")
DEFAULT_MJIH_CSV = Path("/Users/masanork/repo/gjs/data/sources/MJIH00201.csv")
DEFAULT_MJSU_JSON = Path("/Users/masanork/repo/gjs/data/sources/mojikiban/MJSU.1.2.0.json")
DEFAULT_FALLBACK_CSV = Path("/Users/masanork/repo/tayori/vendor/soroe/vendor/jisx0213_fallback.csv")
DEFAULT_CLUSTERS_CSV = Path("/Users/masanork/repo/gjs/data/output/clusters_direct.csv")
DEFAULT_UNICODE_DATA = Path("/Users/masanork/repo/gjs/data/sources/unicode/UnicodeData.txt")
DEFAULT_OVERRIDES = Path("/Users/masanork/repo/moji/data/jisx0213-default-overrides.json")

RE_MJ_ID = re.compile(r"^mj(\d{6})$", re.IGNORECASE)
RE_U_PLUS = re.compile(r"U\+([0-9A-Fa-f]{4,6})")
RE_X0213 = re.compile(r"^([12])-(\d{1,2})-(\d{1,2})$")

# Placeholders representing "no JIS X 0213 shrinkage target" in MJSU / substitute maps.
PLACEHOLDER_CPS: Set[int] = {0xFF3F, 0x3013, 0xFFFD}


def is_compat_cp(cp: int) -> bool:
    return (0xF900 <= cp <= 0xFAFF) or (0x2F800 <= cp <= 0x2FA1F)


def is_pua_cp(cp: int) -> bool:
    return (
        (0xE000 <= cp <= 0xF8FF)
        or (0xF0000 <= cp <= 0xFFFFD)
        or (0x100000 <= cp <= 0x10FFFD)
    )


def fmt_cp(cp: int) -> str:
    return f"U+{cp:04X}"


def fmt_seq(base: int, vs: Optional[int]) -> str:
    if vs is None:
        return fmt_cp(base)
    return f"U+{base:04X} {vs:04X}"


def parse_u_codes(text: str) -> List[int]:
    return [int(m.group(1), 16) for m in RE_U_PLUS.finditer(text or "")]


def parse_x0213_tier(cell: str) -> Tuple[int, str]:
    """Return (sort_tier, short_badge).

    Tiers:
      0 = J1 (1-16-01 .. 1-47-51)
      1 = J2 (1-48-01 .. 1-84-06)
      2 = J3 (other plane 1 kanji, rows 14-15, 47, 84-94)
      3 = J4 (plane 2)
      4 = 非漢 (plane 1 rows 1-13)
      5 = その他 UCS
    """
    m = RE_X0213.match((cell or "").strip())
    if not m:
        return (5, "")
    plane, ku, ten = int(m.group(1)), int(m.group(2)), int(m.group(3))
    if plane == 2:
        return (3, "J4")
    if 1 <= ku <= 13:
        return (4, "非漢")
    if (16 <= ku <= 46) or (ku == 47 and ten <= 51):
        return (0, "J1")
    if (48 <= ku <= 83) or (ku == 84 and ten <= 6):
        return (1, "J2")
    return (2, "J3")


TIER_LABELS = {
    0: "JIS第1水準代表",
    1: "JIS第2水準代表",
    2: "JIS第3水準代表",
    3: "JIS第4水準代表",
    4: "非漢字・仮名代表",
    5: "その他UCS代表",
}

TIER_HEAD_LABELS = {
    0: "J1",
    1: "J2",
    2: "J3",
    3: "J4",
    4: "非漢字",
    5: "JIS外",
}


def load_cmap_maps(font_path: Path) -> Tuple[
    Dict[int, int],
    Dict[Tuple[int, int], int],
    Dict[int, int],
    Dict[int, List[int]],
    Dict[int, List[Tuple[int, int]]],
]:
    """Extract real cmap mappings from BunsenMincho-VF.otc."""
    tc = TTCollection(str(font_path))
    mj_font = tc.fonts[0]
    gj_font = tc.fonts[1]

    mj_gn_to_gid = mj_font.getReverseGlyphMap()
    mj_best = mj_font.getBestCmap()
    mj_c12: Dict[int, int] = {}
    gid_to_c12: Dict[int, List[int]] = defaultdict(list)
    for cp, gname in mj_best.items():
        gid = mj_gn_to_gid.get(gname, 0)
        if gid:
            mj_c12[cp] = gid
            gid_to_c12[gid].append(cp)
    for cps in gid_to_c12.values():
        cps.sort()

    mj_f14: Dict[Tuple[int, int], int] = {}
    gid_to_f14: Dict[int, List[Tuple[int, int]]] = defaultdict(list)
    for tbl in mj_font["cmap"].tables:
        if tbl.format == 14:
            for vs, entries in tbl.uvsDict.items():
                for base, gname in entries:
                    if gname is None:
                        gid = mj_c12.get(base, 0)
                    else:
                        gid = mj_gn_to_gid.get(gname, 0)
                    if gid:
                        mj_f14[(base, vs)] = gid
                        gid_to_f14[gid].append((base, vs))
    for seqs in gid_to_f14.values():
        seqs.sort()

    gj_gn_to_gid = gj_font.getReverseGlyphMap()
    gj_best = gj_font.getBestCmap()
    gj_c12: Dict[int, int] = {}
    for cp, gname in gj_best.items():
        gid = gj_gn_to_gid.get(gname, 0)
        if gid:
            gj_c12[cp] = gid

    return mj_c12, mj_f14, gj_c12, gid_to_c12, gid_to_f14


def load_mji_xlsx(path: Path) -> Dict[str, dict]:
    """Load mji.00602.xlsx using namespace-agnostic XML parsing (Strict/Transitional safe)."""
    data: Dict[str, dict] = {}
    with zipfile.ZipFile(path) as z:
        ss: List[str] = []
        with z.open("xl/sharedStrings.xml") as sf:
            for _, elem in ET.iterparse(sf, events=("end",)):
                if elem.tag.endswith("}si") or elem.tag == "si":
                    ss.append(
                        "".join(
                            t.text or ""
                            for t in elem.iter()
                            if t.tag.endswith("}t") or t.tag == "t"
                        )
                    )
                    elem.clear()

        col_to_name = {
            "C": "mj",
            "D": "ucs_corr",
            "E": "ucs_impl",
            "F": "ivs",
            "G": "svs",
            "L": "policy",
            "M": "compat",
            "N": "x0213",
            "P": "x0213_sub",
            "AC": "reading",
        }
        with z.open("xl/worksheets/sheet1.xml") as wf:
            row_idx = 0
            for _, elem in ET.iterparse(wf, events=("end",)):
                if not (elem.tag.endswith("}row") or elem.tag == "row"):
                    continue
                row_idx += 1
                if row_idx == 1:
                    elem.clear()
                    continue
                rec: Dict[str, str] = {}
                for c in elem:
                    if not (c.tag.endswith("}c") or c.tag == "c"):
                        continue
                    ref = c.attrib.get("r", "")
                    col = "".join(ch for ch in ref if ch.isalpha())
                    key = col_to_name.get(col)
                    if not key:
                        continue
                    t = c.attrib.get("t", "")
                    v = next(
                        (ch for ch in c if ch.tag.endswith("}v") or ch.tag == "v"),
                        None,
                    )
                    if v is not None and v.text:
                        val = ss[int(v.text)] if t == "s" else v.text
                    else:
                        is_el = next(
                            (ch for ch in c if ch.tag.endswith("}is") or ch.tag == "is"),
                            None,
                        )
                        val = (
                            "".join(
                                tn.text or ""
                                for tn in is_el.iter()
                                if tn.tag.endswith("}t") or tn.tag == "t"
                            )
                            if is_el is not None
                            else ""
                        )
                    if val:
                        rec[key] = val.strip()
                mj = rec.get("mj", "").upper()
                if mj:
                    data[mj] = rec
                elem.clear()
    return data


def load_mjih_csv(path: Path) -> Dict[str, Tuple[str, str]]:
    """Map MJ090xxx -> (reading, parent_kanji)."""
    out: Dict[str, Tuple[str, str]] = {}
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            mj = (row.get("MJ文字図形名") or "").strip().upper()
            if not mj:
                continue
            reading = (row.get("音価１") or row.get("音価1") or "").strip()
            parent = (row.get("字母") or "").strip()
            if reading or parent:
                out[mj] = (reading, parent)
    return out


def load_mjsu_json(path: Path) -> Dict[str, Tuple[int, str]]:
    """Map MJxxxxxx -> (target_ucs_cp, target_x0213_cell)."""
    obj = json.loads(path.read_text(encoding="utf-8"))
    out: Dict[str, Tuple[int, str]] = {}
    for row in obj.get("content", []):
        mj = (row.get("MJ文字図形名") or "").strip().upper()
        dest = row.get("変換先") or {}
        ucs_str = (dest.get("UCS") or "").strip()
        x0213 = (dest.get("JIS X 0213") or "").strip()
        cps = parse_u_codes(ucs_str)
        if mj and len(cps) == 1 and cps[0] not in PLACEHOLDER_CPS:
            out[mj] = (cps[0], x0213)
    return out


def load_fallback_csv(
    path: Path,
) -> Tuple[
    Dict[int, Tuple[int, int]],
    Dict[Tuple[int, int], Tuple[int, int]],
    Dict[int, Tuple[int, int]],
]:
    """Read official 1.0 JIS X 0213 substitute map indexed by UCS/PUP code point.

    Returns (sub_mj_single, sub_mj_ivs, sub_gj_cp) where each value is (dst_cp, kubun).
    kubun 1 = 異体字変換 (variant), kubun 2 = 非異体字変換 (approximate fallback).
    """
    sub_mj_single: Dict[int, Tuple[int, int]] = {}
    sub_mj_ivs: Dict[Tuple[int, int], Tuple[int, int]] = {}
    sub_gj_cp: Dict[int, Tuple[int, int]] = {}
    with path.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            kind = (row.get("kind") or "").strip()
            src_s = (row.get("source") or "").strip()
            dst_s = (row.get("target") or "").strip()
            kubun_s = (row.get("kubun") or "").strip()
            if kubun_s not in ("1", "2"):
                continue
            kubun = int(kubun_s)
            dst_cps = parse_u_codes(dst_s)
            if len(dst_cps) != 1 or dst_cps[0] in PLACEHOLDER_CPS:
                continue
            dst_cp = dst_cps[0]
            src_cps = parse_u_codes(src_s)
            if kind == "single" and len(src_cps) == 1:
                src_cp = src_cps[0]
                if 0x100000 <= src_cp <= 0x10FFFD:
                    sub_gj_cp[src_cp] = (dst_cp, kubun)
                else:
                    sub_mj_single[src_cp] = (dst_cp, kubun)
            elif kind == "sequence" and len(src_cps) == 2:
                sub_mj_ivs[(src_cps[0], src_cps[1])] = (dst_cp, kubun)
    return sub_mj_single, sub_mj_ivs, sub_gj_cp


def load_compat_decomp(path: Path) -> Dict[int, int]:
    """Load canonical decompositions of CJK Compatibility Ideographs from UnicodeData.txt."""
    out: Dict[int, int] = {}
    with path.open(encoding="utf-8") as f:
        for line in f:
            parts = line.split(";")
            if len(parts) < 6:
                continue
            cp = int(parts[0], 16)
            if not is_compat_cp(cp):
                continue
            decomp = parts[5].strip()
            if decomp and not decomp.startswith("<"):
                toks = decomp.split()
                if len(toks) == 1:
                    out[cp] = int(toks[0], 16)
    return out


def load_clusters_direct(
    path: Path,
    mj_c12: Dict[int, int],
    gid_to_mj: Dict[int, str],
) -> Dict[int, int]:
    """Load GJS direct variant clusters restricted to real MJ glyphs in BunsenMincho.

    Returns member_cp -> representative_cp (only when both exist in mj_c12 & gid_to_mj).
    """
    out: Dict[int, int] = {}
    with path.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            m_raw = (row.get("member_codepoint") or "").strip()
            r_raw = (row.get("representative_codepoint") or "").strip()
            if not m_raw or not r_raw:
                continue
            m_cp = int(m_raw, 16)
            r_cp = int(r_raw, 16)
            if m_cp == r_cp:
                continue
            m_gid = mj_c12.get(m_cp, 0)
            r_gid = mj_c12.get(r_cp, 0)
            if m_gid and r_gid and m_gid in gid_to_mj and r_gid in gid_to_mj:
                out[m_cp] = r_cp
    return out


def load_overrides(path: Path) -> Tuple[Set[str], Set[str], Set[Tuple[int, int]]]:
    """Return (jis04_default_mj_ids, jp90_mj_ids, jp90_ivs_seqs)."""
    obj = json.loads(path.read_text(encoding="utf-8"))
    jis04_ids: Set[str] = set()
    jp90_ids: Set[str] = set()
    jp90_ivs: Set[Tuple[int, int]] = set()
    for row in obj.get("default_overrides", []):
        to_name = (row.get("to_post_name") or "").strip().upper()
        from_name = (row.get("from_post_name") or "").strip().upper()
        if to_name:
            jis04_ids.add(to_name)
        if from_name:
            jp90_ids.add(from_name)
        cps = parse_u_codes(row.get("from_ivs") or "")
        if len(cps) == 2:
            jp90_ivs.add((cps[0], cps[1]))
    for row in obj.get("jp90_substitutions", []):
        # In jp90_substitutions, `from_*` is the JIS2004 default and `to_*` is the JIS90 substitute.
        to_name = (row.get("to_post_name") or "").strip().upper()
        if to_name:
            jp90_ids.add(to_name)
        cps = parse_u_codes(row.get("to_ivs") or "")
        if len(cps) == 2:
            jp90_ivs.add((cps[0], cps[1]))
    return jis04_ids, jp90_ids, jp90_ivs


def choose_mj_sequence(
    gid: int,
    src_seqs: List[str],
    mj_ivs_seq: Optional[Tuple[int, int]],
    mj_c12: Dict[int, int],
    mj_f14: Dict[Tuple[int, int], int],
    gid_to_c12: Dict[int, List[int]],
    gid_to_f14: Dict[int, List[Tuple[int, int]]],
) -> Optional[Tuple[int, Optional[int]]]:
    """Pick the best cmap-verified (base_cp, vs_cp_or_None) that renders exact `gid`."""
    # 1. Explicit single UCS from MJ/sources.tsv that matches exact gid.
    for tok in src_seqs:
        cps = parse_u_codes(tok)
        if len(cps) == 1 and mj_c12.get(cps[0]) == gid:
            return (cps[0], None)

    # 2. Any non-PUA, non-compat single UCS in cmap12 pointing to exact gid
    #    (catches the 122 JIS2004 default-glyph overrides such as MJ029194 -> U+9BD6!).
    c12_candidates = gid_to_c12.get(gid, [])
    non_pua_non_compat = [cp for cp in c12_candidates if not is_pua_cp(cp) and not is_compat_cp(cp)]
    if non_pua_non_compat:
        return (non_pua_non_compat[0], None)

    # 3. Any compat single UCS in cmap12 pointing to exact gid.
    compat_cands = [cp for cp in c12_candidates if is_compat_cp(cp)]
    if compat_cands:
        return (compat_cands[0], None)

    # 4. Registered Moji_Joho IVS for this MJ ID verified against Format 14.
    if mj_ivs_seq is not None and mj_f14.get(mj_ivs_seq) == gid:
        return mj_ivs_seq

    # 5. Any IVS/SVS in MJ/sources.tsv verified against Format 14.
    for tok in src_seqs:
        cps = parse_u_codes(tok)
        if len(cps) == 2 and mj_f14.get((cps[0], cps[1])) == gid:
            return (cps[0], cps[1])

    # 6. Any Format 14 sequence in the font pointing to exact gid (prefer E0100..E01EF).
    f14_cands = gid_to_f14.get(gid, [])
    if f14_cands:
        ivs_first = [p for p in f14_cands if 0xE0100 <= p[1] <= 0xE01EF]
        return ivs_first[0] if ivs_first else f14_cands[0]

    # 7. Last resort: any PUA single UCS pointing to exact gid.
    if c12_candidates:
        return (c12_candidates[0], None)

    return None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--font", type=Path, default=DEFAULT_FONT)
    parser.add_argument("--mj-sources", type=Path, default=DEFAULT_MJ_SOURCES)
    parser.add_argument("--mj-ivs", type=Path, default=DEFAULT_MJ_IVS)
    parser.add_argument("--gj-sources", type=Path, default=DEFAULT_GJ_SOURCES)
    parser.add_argument("--mji-xlsx", type=Path, default=DEFAULT_MJI_XLSX)
    parser.add_argument("--mjih-csv", type=Path, default=DEFAULT_MJIH_CSV)
    parser.add_argument("--mjsu-json", type=Path, default=DEFAULT_MJSU_JSON)
    parser.add_argument("--fallback-csv", type=Path, default=DEFAULT_FALLBACK_CSV)
    parser.add_argument("--clusters-csv", type=Path, default=DEFAULT_CLUSTERS_CSV)
    parser.add_argument("--unicode-data", type=Path, default=DEFAULT_UNICODE_DATA)
    parser.add_argument("--overrides", type=Path, default=DEFAULT_OVERRIDES)
    parser.add_argument("-o", "--out", type=Path, required=True)
    args = parser.parse_args()

    print("Loading font cmaps...", file=sys.stderr)
    mj_c12, mj_f14, gj_c12, gid_to_c12, gid_to_f14 = load_cmap_maps(args.font)
    print(f"  MJ cmap12={len(mj_c12)}, MJ fmt14={len(mj_f14)}, GJ cmap12={len(gj_c12)}", file=sys.stderr)

    print("Loading MJ/GJ metadata...", file=sys.stderr)
    mji_meta = load_mji_xlsx(args.mji_xlsx)
    mjih_map = load_mjih_csv(args.mjih_csv)
    mjsu_map = load_mjsu_json(args.mjsu_json)
    sub_mj_single, sub_mj_ivs, sub_gj_cp = load_fallback_csv(args.fallback_csv)
    compat_decomp = load_compat_decomp(args.unicode_data)
    jis04_ids, jp90_ids, jp90_ivs = load_overrides(args.overrides)
    print(
        f"  mji={len(mji_meta)}, mjih={len(mjih_map)}, mjsu={len(mjsu_map)}, "
        f"fallback_mj=({len(sub_mj_single)}+{len(sub_mj_ivs)}), fallback_gj={len(sub_gj_cp)}, "
        f"compat={len(compat_decomp)}, jis04_overrides={len(jis04_ids)}",
        file=sys.stderr,
    )

    # Read MJ/Moji_Joho.tsv: map MJ ID -> (base, vs) and base -> [(vs, mj_id, gid)]
    mj_to_ivs: Dict[str, Tuple[int, int]] = {}
    base_to_ivs_list: Dict[int, List[Tuple[int, str, int]]] = defaultdict(list)
    with args.mj_ivs.open(encoding="utf-8") as f:
        next(f, None)
        for raw in f:
            parts = raw.rstrip("\r\n").split("\t")
            if len(parts) < 3:
                continue
            seq_s, mj_id, gid_s = parts[0].strip(), parts[1].strip().upper(), parts[2].strip()
            cps = parse_u_codes(seq_s)
            if len(cps) == 2 and gid_s.isdigit():
                base, vs = cps[0], cps[1]
                gid = int(gid_s)
                if mj_f14.get((base, vs)) == gid:
                    mj_to_ivs[mj_id] = (base, vs)
                    base_to_ivs_list[base].append((vs, mj_id, gid))
    for lst in base_to_ivs_list.values():
        lst.sort()

    # Map canonical JIS X 0213 base_cp -> (tier, short_badge, x0213_cell)
    # Exclude subsumption category != 0 (e.g. X0213包摂区分=2 reference rows like U+384C).
    cp_jis_info: Dict[int, Tuple[int, str, str]] = {}
    for mj_id, rec in mji_meta.items():
        x = rec.get("x0213", "")
        if not x:
            continue
        sub = rec.get("x0213_sub", "").strip()
        if sub not in ("", "0"):
            continue
        tier, badge = parse_x0213_tier(x)
        if tier >= 5:
            continue
        for field in ("ucs_impl", "ucs_corr"):
            cps = parse_u_codes(rec.get(field, ""))
            if len(cps) == 1:
                cp = cps[0]
                if cp not in cp_jis_info or tier < cp_jis_info[cp][0]:
                    cp_jis_info[cp] = (tier, badge, x)

    # Read MJ/sources.tsv: exact ^mj\d{6}$ entries
    mj_rows: List[Tuple[int, str, int, List[str]]] = []
    gid_to_mj: Dict[int, str] = {}
    with args.mj_sources.open(encoding="utf-8") as f:
        next(f, None)
        for raw in f:
            parts = raw.rstrip("\r\n").split("\t")
            if len(parts) < 2:
                continue
            gid_s, name = parts[0].strip(), parts[1].strip()
            m = RE_MJ_ID.match(name)
            if not m or not gid_s.isdigit():
                continue
            num = int(m.group(1))
            gid = int(gid_s)
            mj_id = f"MJ{num:06d}"
            seqs = [s.strip() for s in (parts[2].split("|") if len(parts) > 2 else []) if s.strip()]
            mj_rows.append((num, mj_id, gid, seqs))
            if gid not in gid_to_mj:
                gid_to_mj[gid] = mj_id
    mj_rows.sort(key=lambda r: r[0])

    # Resolve best cmap-verified sequence for every MJ entry
    mj_resolved: Dict[str, Tuple[int, Optional[int], int]] = {}  # mj_id -> (base, vs, gid)
    skipped_mj: List[Tuple[str, int]] = []
    for _, mj_id, gid, seqs in mj_rows:
        chosen = choose_mj_sequence(
            gid, seqs, mj_to_ivs.get(mj_id), mj_c12, mj_f14, gid_to_c12, gid_to_f14
        )
        if chosen is None:
            skipped_mj.append((mj_id, gid))
            continue
        mj_resolved[mj_id] = (chosen[0], chosen[1], gid)

    # Build direct base_cp -> representative cp mapping (compat + MJSU + substitute_mj kubun=1)
    # Only map when source is NOT itself a JIS X 0213 character (unless it's a compat ideograph).
    cluster_map = load_clusters_direct(args.clusters_csv, mj_c12, gid_to_mj)
    print(f"  clusters_direct (MJ-verified): {len(cluster_map)} edges", file=sys.stderr)

    shrink_target: Dict[int, int] = {}
    for src_cp, dst_cp in compat_decomp.items():
        if src_cp != dst_cp:
            shrink_target[src_cp] = dst_cp
    for mj_id, (dst_cp, _dst_x) in mjsu_map.items():
        res = mj_resolved.get(mj_id)
        if not res:
            continue
        base_cp, vs, _gid = res
        if vs is None and base_cp != dst_cp and base_cp not in shrink_target:
            if cp_jis_info.get(base_cp, (5, "", ""))[0] >= 4 or is_compat_cp(base_cp):
                shrink_target[base_cp] = dst_cp
    for src_cp, (dst_cp, kubun) in sub_mj_single.items():
        if kubun != 1:
            continue
        if src_cp != dst_cp and src_cp not in shrink_target:
            if cp_jis_info.get(src_cp, (5, "", ""))[0] >= 4 or is_compat_cp(src_cp):
                shrink_target[src_cp] = dst_cp

    def resolve_rep(cp: int) -> int:
        # Follow at most 2 hops for official JIS X 0213 shrinkage target (compat -> unified -> JIS).
        cur = cp
        for _ in range(2):
            nxt = shrink_target.get(cur)
            if nxt is None or nxt == cur:
                break
            if nxt not in mj_c12 and nxt not in cp_jis_info:
                break
            cur = nxt
        return cur

    def cluster_rep(cp: int) -> int:
        # Merge JIS X 0213 representatives via GJS direct variant clusters (辺/邊/邉, 斎/齋/齊/斉, etc.).
        cur = resolve_rep(cp)
        seen: Set[int] = {cur}
        for _ in range(2):
            nxt = cluster_map.get(cur)
            if nxt is None or nxt in seen:
                break
            seen.add(nxt)
            cur = nxt
        return cur

    # Read GJ/sources.tsv
    gj_entries_raw: List[Tuple[int, str, int]] = []
    with args.gj_sources.open(encoding="utf-8") as f:
        next(f, None)
        for raw in f:
            parts = raw.rstrip("\r\n").split("\t")
            if len(parts) < 5:
                continue
            seq_s = parts[2].strip()
            gj_id = parts[4].strip().upper()
            if not gj_id.startswith("GJ") or not gj_id[2:].isdigit():
                continue
            cps = parse_u_codes(seq_s)
            if len(cps) != 1:
                continue
            cp = cps[0]
            if gj_c12.get(cp, 0) == 0:
                continue
            gj_entries_raw.append((int(gj_id[2:]), gj_id, cp))
    gj_entries_raw.sort(key=lambda x: x[0])

    # Build Part II Variant & Shrinkage Groups merged under cluster_rep
    group_other_bases: Dict[int, Set[int]] = defaultdict(set)
    group_gj: Dict[int, List[Tuple[str, int, int]]] = defaultdict(list)
    active_reps: Set[int] = set()

    # (a) Every base with >= 2 Moji_Joho IVS forms a group (or merges into its cluster representative).
    for base_cp, ivs_list in base_to_ivs_list.items():
        rep = cluster_rep(base_cp)
        if rep != base_cp:
            group_other_bases[rep].add(base_cp)
            active_reps.add(rep)
        elif len(ivs_list) >= 2:
            active_reps.add(rep)

    # (b) Every shrunk/compat single base joins its cluster representative.
    for src_cp in list(shrink_target.keys()):
        if src_cp not in mj_c12:
            continue
        rep = cluster_rep(src_cp)
        if rep != src_cp:
            group_other_bases[rep].add(src_cp)
            active_reps.add(rep)

    # (b2) Every direct-cluster member joins its representative (髙→高, 﨑→崎, 邊/邉→辺, 齊/齋/斉→斎, etc.).
    for m_cp, r_cp in cluster_map.items():
        rep = cluster_rep(r_cp)
        if m_cp != rep:
            group_other_bases[rep].add(m_cp)
            active_reps.add(rep)

    # (c) MJSU / official fallback kubun=1 entries whose resolved (base, vs) points to a different representative.
    for mj_id, (base_cp, vs, _gid) in mj_resolved.items():
        dst_cp: Optional[int] = None
        if mj_id in mjsu_map:
            dst_cp = mjsu_map[mj_id][0]
        elif vs is not None and (base_cp, vs) in sub_mj_ivs and sub_mj_ivs[(base_cp, vs)][1] == 1:
            dst_cp = sub_mj_ivs[(base_cp, vs)][0]
        if dst_cp is None:
            continue
        rep = cluster_rep(dst_cp)
        if base_cp != rep:
            group_other_bases[rep].add(base_cp)
            active_reps.add(rep)

    # (d) Every GJ kubun=1 (variant) character matched by PUP code point joins its cluster target group.
    for _, gj_id, gj_cp in gj_entries_raw:
        sub = sub_gj_cp.get(gj_cp)
        if not sub or sub[1] != 1:
            continue
        rep = cluster_rep(sub[0])
        if rep in mj_c12:
            group_gj[rep].append((gj_id, gj_cp, sub[1]))
            active_reps.add(rep)

    # Materialize Part II groups, then sort by (-member_count, jis_tier, rep_cp)
    def make_member(
        mid: str,
        glyph: str,
        cp_label: str,
        tag: str,
        tone: str,
    ) -> dict:
        return {"id": mid, "glyph": glyph, "codepoint": cp_label, "tag": tag, "tone": tone}

    group_keys_in_part2: Set[str] = set()
    variant_groups_meta: List[Tuple[Tuple[int, int, int], dict]] = []

    for rep_cp in active_reps:
        if rep_cp not in mj_c12 and rep_cp not in base_to_ivs_list:
            continue
        members: List[dict] = []
        seen_keys: Set[Tuple[str, str]] = set()
        counts = {"ivs": 0, "variant": 0, "shrink": 0, "compat": 0, "gj": 0}

        def add_member(mid: str, glyph: str, cp_label: str, tag: str, tone: str, kind: Optional[str]) -> None:
            k = (mid, glyph)
            if k in seen_keys:
                return
            seen_keys.add(k)
            members.append(make_member(mid, glyph, cp_label, tag, tone))
            if kind:
                counts[kind] += 1

        # 1. Representative base glyph (JIS2004 / BunsenMincho default)
        rep_gid = mj_c12.get(rep_cp, 0)
        if rep_gid:
            rep_mj = gid_to_mj.get(rep_gid, "")
            rep_tag = "JIS04" if rep_mj in jis04_ids else "既定"
            add_member(rep_mj, chr(rep_cp), fmt_cp(rep_cp), rep_tag, "default", None)

        # 2. All Moji_Joho IVS directly on representative base
        for vs, ivs_mj, ivs_gid in base_to_ivs_list.get(rep_cp, []):
            if mj_f14.get((rep_cp, vs)) != ivs_gid:
                continue
            if ivs_gid == rep_gid:
                tag = "既定IVS"
            elif (rep_cp, vs) in jp90_ivs or ivs_mj in jp90_ids:
                tag = "JIS90"
            else:
                tag = "IVS"
            add_member(ivs_mj, chr(rep_cp) + chr(vs), fmt_seq(rep_cp, vs), tag, "ivs", "ivs")

        # 3. Separate unified/variant/compat ideographs (+ their Moji_Joho IVS)
        for other_cp in sorted(group_other_bases.get(rep_cp, set())):
            other_gid = mj_c12.get(other_cp, 0)
            if other_gid:
                other_mj = gid_to_mj.get(other_gid, "")
                if is_compat_cp(other_cp):
                    add_member(other_mj, chr(other_cp), fmt_cp(other_cp), "互換", "compat", "compat")
                elif cp_jis_info.get(other_cp, (5, "", ""))[0] <= 3:
                    add_member(other_mj, chr(other_cp), fmt_cp(other_cp), "異体", "default", "variant")
                else:
                    add_member(other_mj, chr(other_cp), fmt_cp(other_cp), "縮退", "default", "shrink")
            for vs, ivs_mj, ivs_gid in base_to_ivs_list.get(other_cp, []):
                if mj_f14.get((other_cp, vs)) != ivs_gid:
                    continue
                tag = "JIS90" if ((other_cp, vs) in jp90_ivs or ivs_mj in jp90_ids) else "IVS"
                add_member(ivs_mj, chr(other_cp) + chr(vs), fmt_seq(other_cp, vs), tag, "ivs", "ivs")

        # 4. GJ kubun=1 variant characters shrinking to this representative
        for gj_id, gj_cp, _cat in sorted(group_gj.get(rep_cp, []), key=lambda x: x[0]):
            add_member(gj_id, chr(gj_cp), fmt_cp(gj_cp), "GJ異体", "gj", "gj")

        if len(members) < 2:
            continue

        tier, _tier_badge, _ = cp_jis_info.get(rep_cp, (5, "", ""))
        head_cp_str = fmt_cp(rep_cp)
        group_keys_in_part2.add(head_cp_str)

        note_parts = []
        if counts["ivs"]:
            note_parts.append(f"IVS {counts['ivs']}")
        if counts["variant"]:
            note_parts.append(f"異体 {counts['variant']}")
        if counts["shrink"]:
            note_parts.append(f"縮退 {counts['shrink']}")
        if counts["compat"]:
            note_parts.append(f"互換 {counts['compat']}")
        if counts["gj"]:
            note_parts.append(f"GJ {counts['gj']}")

        head_glyph = chr(rep_cp) if rep_gid else members[0]["glyph"]
        grp = {
            "head_glyph": head_glyph,
            "head_codepoint": head_cp_str,
            "head_label": TIER_HEAD_LABELS.get(tier, "JIS外"),
            "note": "・".join(note_parts),
            "members": members,
        }
        variant_groups_meta.append(((-len(members), tier, rep_cp), grp))

    variant_groups_meta.sort(key=lambda pair: pair[0])
    variant_groups: List[dict] = []
    seen_size_bands: Set[str] = set()
    for _, grp in variant_groups_meta:
        n = len(grp["members"])
        if n >= 20:
            band = "20字以上"
        elif n >= 10:
            band = "10〜19字"
        elif n >= 6:
            band = "6〜9字"
        elif n >= 4:
            band = "4〜5字（2段組）"
        else:
            band = "2〜3字（3段組）"
        if band not in seen_size_bands:
            seen_size_bands.add(band)
            grp["outline_marker"] = band
        variant_groups.append(grp)

    # Build Part I (1): MJ ordered by MJ figure ID
    mj_milestones = {
        1: "MJ000001〜",
        10000: "MJ010000〜",
        20000: "MJ020000〜",
        30000: "MJ030000〜",
        40000: "MJ040000〜",
        50000: "MJ050000〜",
        60000: "MJ060000〜",
        90001: "MJ090001〜（変体仮名）",
    }
    emitted_mj_milestones: Set[int] = set()
    mj_entries: List[dict] = []

    for num, mj_id, _gid, _seqs in mj_rows:
        res = mj_resolved.get(mj_id)
        if not res:
            continue
        base_cp, vs, gid = res
        rec = mji_meta.get(mj_id, {})
        glyph = chr(base_cp) if vs is None else chr(base_cp) + chr(vs)
        cp_label = fmt_seq(base_cp, vs)

        # Tone
        if mj_id in mjih_map:
            tone = "default"
        elif vs is not None:
            tone = "ivs"
        elif is_compat_cp(base_cp):
            tone = "compat"
        else:
            tone = "default"

        # Badge
        if mj_id in mjih_map:
            badge = "変体"
        elif is_compat_cp(base_cp):
            badge = "互換"
        else:
            x0213 = rec.get("x0213", "")
            tier, jbadge = parse_x0213_tier(x0213)
            policy = rec.get("policy", "")
            pol_short = "常" if "常用" in policy else ("人" if "人名" in policy else "")
            if jbadge and tier <= 3:
                badge = f"{jbadge}{pol_short}"
            elif jbadge:
                badge = jbadge
            elif vs is not None:
                badge = "IVS"
            else:
                badge = "JIS外"

        # Sub-line (official JIS X 0213 target) and Part II group link (merged cluster rep)
        sub_line = ""
        group_key: Optional[str] = None
        rep_cp = cluster_rep(base_cp)
        rep_key = fmt_cp(rep_cp)

        if mj_id in mjih_map:
            reading, parent = mjih_map[mj_id]
            sub_line = f"{reading}（{parent}）" if parent else reading
        elif mj_id in jis04_ids:
            sub_line = "JIS04既定"
            if rep_key in group_keys_in_part2:
                group_key = rep_key
        elif mj_id in jp90_ids or (vs is not None and (base_cp, vs) in jp90_ivs):
            sub_line = "JIS90"
            if rep_key in group_keys_in_part2:
                group_key = rep_key
        else:
            dst_cp: Optional[int] = None
            approx_cp: Optional[int] = None
            if mj_id in mjsu_map:
                dst_cp = mjsu_map[mj_id][0]
            elif vs is None and base_cp in shrink_target:
                dst_cp = shrink_target[base_cp]
            elif vs is not None and (base_cp, vs) in sub_mj_ivs:
                cand, kubun = sub_mj_ivs[(base_cp, vs)]
                if kubun == 1:
                    dst_cp = cand
                else:
                    approx_cp = cand
            elif vs is None and base_cp in sub_mj_single and sub_mj_single[base_cp][1] == 2:
                approx_cp = sub_mj_single[base_cp][0]

            if dst_cp is not None:
                dst_jis = resolve_rep(dst_cp)
                dst_key = fmt_cp(cluster_rep(dst_cp))
                if dst_jis != base_cp and dst_jis in mj_c12:
                    sub_line = f"→ {chr(dst_jis)}"
                    if dst_key in group_keys_in_part2:
                        group_key = dst_key
                elif vs is not None and dst_key in group_keys_in_part2:
                    sub_line = f"→ {chr(base_cp)} IVS"
                    group_key = dst_key
            elif approx_cp is not None:
                if approx_cp in mj_c12:
                    sub_line = f"≈ {chr(approx_cp)} (近似)"
                else:
                    sub_line = f"≈ {fmt_cp(approx_cp)} (近似)"
            elif vs is not None and rep_key in group_keys_in_part2:
                sub_line = f"→ {chr(base_cp)} IVS"
                group_key = rep_key
            elif rep_key in group_keys_in_part2:
                sub_line = "異体字あり"
                group_key = rep_key

        entry = {
            "id": mj_id,
            "glyph": glyph,
            "codepoint": cp_label,
            "badge": badge,
            "sub_line": sub_line,
            "tone": tone,
        }
        if group_key:
            entry["group_key"] = group_key
        for ms in sorted(mj_milestones):
            if ms not in emitted_mj_milestones and num >= ms:
                emitted_mj_milestones.add(ms)
                entry["outline_marker"] = mj_milestones[ms]
                break
        mj_entries.append(entry)

    # Build Part I (2): GJ ordered by GJ figure ID
    gj_milestones = {
        1: "GJ000001〜",
        2000: "GJ002000〜",
        4000: "GJ004000〜",
        6000: "GJ006000〜",
        8000: "GJ008000〜",
        9176: "GJ009176〜（GJ 2.0追加）",
    }
    emitted_gj_milestones: Set[int] = set()
    gj_entries: List[dict] = []

    for num, gj_id, gj_cp in gj_entries_raw:
        badge = "GJ2" if num >= 9176 else "GJ"
        sub = sub_gj_cp.get(gj_cp)
        group_key = None
        if sub is not None:
            dst_cp, kubun = sub
            if kubun == 1:
                dst_jis = resolve_rep(dst_cp)
                dst_key = fmt_cp(cluster_rep(dst_cp))
                if dst_jis in mj_c12:
                    sub_line = f"→ {chr(dst_jis)} (異体)"
                    if dst_key in group_keys_in_part2:
                        group_key = dst_key
                else:
                    sub_line = f"→ {fmt_cp(dst_cp)} (異体)"
            else:
                if dst_cp in mj_c12:
                    sub_line = f"≈ {chr(dst_cp)} (近似)"
                else:
                    sub_line = f"≈ {fmt_cp(dst_cp)} (近似)"
        elif num >= 9176:
            sub_line = "GJ 2.0追加"
        else:
            sub_line = "代替なし (区分3)"

        entry = {
            "id": gj_id,
            "glyph": chr(gj_cp),
            "codepoint": fmt_cp(gj_cp),
            "badge": badge,
            "sub_line": sub_line,
            "tone": "gj",
        }
        if group_key:
            entry["group_key"] = group_key
        for ms in sorted(gj_milestones):
            if ms not in emitted_gj_milestones and num >= ms:
                emitted_gj_milestones.add(ms)
                entry["outline_marker"] = gj_milestones[ms]
                break
        gj_entries.append(entry)

    total_variant_members = sum(len(g["members"]) for g in variant_groups)
    license_note = (
        f"本別冊は MJ文字情報一覧表 Ver.006.02（収録 {len(mj_entries):,} 字・未符号化スキップ {len(skipped_mj)} 字）、"
        "MJ文字情報一覧表 変体仮名編 Ver.002.01、および MJ縮退マップ MJSU 1.2.0"
        "（いずれも IPA / 文字情報技術促進協議会、CC BY-SA 2.1 JP）を利用しており、本別冊全体も CC BY-SA 2.1 JP で配布します"
        "（本編『日本語文字コード入門』とはライセンス境界を分離しています）。\n"
        f"追加文字 GJ 2.0（収録 {len(gj_entries):,} 字）および JIS X 0213 への代替マップ 1.0版（PUP符号位置照合・第2部は区分1：異体字変換のみ収録、"
        "区分2：非異体字近似代替は第1部カードに ≈ 参考表示）はデジタル庁公開資料に基づきます。\n"
        "第2部の異体字クラスタ統合（辺/邊/邉・斎/齋/齊/斉・高/髙・崎/﨑 等）には GJS 異体字クラスタ direct 版"
        "（Mozc BSD-3-Clause / OpenCC Apache-2.0 / 国書DB MIT / Unihan 等）を利用しています。"
        "標本グリフには 文選明朝（BunsenMincho-VF v0.24.0 / IPA Font License v1.0・SIL OFL 1.1）を使用し、"
        "UnicodeData.txt / IVD 2026-08-03（Unicode-3.0）と照合して JIS X 0213:2004 既定字形で組版しています。"
    )

    doc = {
        "title": "行政事務標準文字\n総覧・異体字グループ標本帳",
        "subtitle": "『日本語文字コード入門』別冊付録 — 文選明朝（JIS X 0213:2004既定字形）による全字形カタログ",
        "edition": f"2026年12月版 / BunsenMincho-VF v0.24.0 / MJ 006.02 + GJ 2.0（{len(gj_entries):,}字）",
        "license_note": license_note,
        "page": {
            "size": "A4",
            "margin_mm": [15.0, 15.0, 14.0, 12.0],
            "columns": 9,
            "rows": 10,
        },
        "typography": {
            "glyph_family": "文選明朝",
            "ui_family": "UI Sans",
            "mono_family": "Mono",
            "glyph_size_pt": 22.0,
            "glyph_weight": 450.0,
        },
        "sections": [
            {
                "kind": "grid",
                "title": "第1部（1）MJ文字図形 総覧（MJ000001〜MJ090299）",
                "subtitle": "文字図形番号順・9×10縦型スタンプカード（90字/頁）。JIS水準・常用/人名用区分・JIS04/90・縮退先を表示。",
                "thumb_label": "MJ",
                "entries": mj_entries,
            },
            {
                "kind": "grid",
                "title": "第1部（2）GJ文字図形 総覧（GJ000001〜GJ009420）",
                "subtitle": "追加文字（暫定私用面 U+100000〜U+10FFFD）を文字図形番号順に収録。GJ 2.0 追加分および代替区分を表示。",
                "thumb_label": "GJ",
                "entries": gj_entries,
            },
            {
                "kind": "variant-groups",
                "title": "第2部 異体字・縮退グループ総覧（異体字数順・クラスタ統合）",
                "subtitle": "GJS直接クラスタ・IVS・MJSU・代替マップ1.0区分1・互換漢字を統合。異体字数降順（4〜5字:2段組／2〜3字:3段組）。",
                "thumb_label": "異体",
                "chips_per_row": 8,
                "compact_columns": True,
                "groups": variant_groups,
            },
        ],
    }

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")

    # Print summary & sanity checks
    print("=== Summary ===", file=sys.stderr)
    print(f"MJ entries: {len(mj_entries)} (skipped unencoded: {len(skipped_mj)})", file=sys.stderr)
    if skipped_mj:
        print(f"  skipped sample: {skipped_mj[:10]}", file=sys.stderr)
    print(f"GJ entries: {len(gj_entries)}", file=sys.stderr)
    print(f"Variant groups: {len(variant_groups)} (total member chips: {total_variant_members})", file=sys.stderr)
    print(f"Output JSON: {args.out} ({args.out.stat().st_size / 1024 / 1024:.2f} MiB)", file=sys.stderr)

    # Sanity checks including 光 (U+5149), 雲 (U+96F2), 齊 (U+9F4A), 鯖 (U+9BD6), 辺 (U+8FBA)
    mj_by_id = {e["id"]: e for e in mj_entries}
    for check_id in ("MJ029194", "MJ029195", "MJ090001"):
        print(f"  Part I {check_id}: {mj_by_id.get(check_id)}", file=sys.stderr)
    print("Top 10 Part II groups:", file=sys.stderr)
    for i, g in enumerate(variant_groups[:10], 1):
        print(f"  {i:2d}. {g['head_glyph']} {g['head_codepoint']} ({g['head_label']}) {len(g['members'])}字 | {g['note']}", file=sys.stderr)

    vg_by_cp = {g["head_codepoint"]: g for g in variant_groups}
    for check_cp in ("U+8FBA", "U+658E", "U+9AD8", "U+5D0E", "U+5149", "U+96F2", "U+9BD6", "U+845B", "U+585A", "U+795E"):
        g = vg_by_cp.get(check_cp)
        if g:
            print(
                f"  Part II {check_cp} ({g['head_glyph']}): {g['head_label']} | {g['note']} | "
                f"members={len(g['members'])} first3={[(m['id'], m['codepoint'], m['tag']) for m in g['members'][:3]]}",
                file=sys.stderr,
            )
        else:
            print(f"  Part II {check_cp}: MISSING!", file=sys.stderr)

    # Hard regression assertions: descending sort, cluster merges, official v1.0 PUP alignment, kubun=1 purity.
    sizes = [len(g["members"]) for g in variant_groups]
    assert sizes == sorted(sizes, reverse=True), "Part II groups must be sorted in non-increasing member count"
    top2 = {variant_groups[0]["head_codepoint"], variant_groups[1]["head_codepoint"]}
    assert top2 == {"U+8FBA", "U+658E"}, f"expected top 2 to be U+8FBA & U+658E, got {top2}"
    nabe_cps = {m["codepoint"] for m in vg_by_cp["U+8FBA"]["members"]}
    assert {"U+908A", "U+9089"}.issubset(nabe_cps) and len(vg_by_cp["U+8FBA"]["members"]) > 60
    saito_cps = {m["codepoint"] for m in vg_by_cp["U+658E"]["members"]}
    assert {"U+6589", "U+9F4A", "U+9F4B"}.issubset(saito_cps) and len(vg_by_cp["U+658E"]["members"]) > 60
    assert any(m["codepoint"] == "U+9AD9" for m in vg_by_cp["U+9AD8"]["members"]), "髙 must be inside 高"
    assert any(m["codepoint"] == "U+FA11" for m in vg_by_cp["U+5D0E"]["members"]), "﨑 must be inside 崎"
    hikari = vg_by_cp["U+5149"]
    hikari_ids = {m["id"] for m in hikari["members"]}
    hikari_cps = {m["codepoint"] for m in hikari["members"]}
    assert "GJ008772" not in hikari_ids, "GJ008772 must not be in U+5149"
    assert "U+59EF" not in hikari_cps, "U+59EF (姯, kubun=2) must not be in U+5149"
    kumo = vg_by_cp["U+96F2"]
    assert any(m["id"] == "GJ008772" and m["codepoint"] == "U+10EE99" for m in kumo["members"]), "GJ008772 (U+10EE99) must be in U+96F2 (雲)"
    assert any(m["id"] == "GJ009137" and m["codepoint"] == "U+10FB9C" for m in vg_by_cp["U+658E"]["members"]), "GJ009137 (U+10FB9C) must be inside 斎 (via 齊)"
    print("All regression assertions PASSED.", file=sys.stderr)


if __name__ == "__main__":
    main()
