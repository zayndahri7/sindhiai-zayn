"""Regression validator for the canonical 52-unit Sindhi alphabet chart and font shaping."""
import sys
from fontTools.ttLib import TTFont
from PIL import features

CANONICAL_52_PATI = [
    ["ا", "ب", "ٻ", "ڀ", "ت", "ٿ", "ٽ", "ٺ", "ث", "پ", "ج"],
    ["ڄ", "جھ", "ڃ", "چ", "ڇ", "ح", "خ", "د", "ڌ", "ڏ", "ڊ", "ڍ", "ذ"],
    ["ر", "ڙ", "ز", "س", "ش", "ص", "ض", "ط", "ظ", "ع", "غ"],
    ["ف", "ڦ", "ق", "ڪ", "ک", "گ", "ڳ", "گھ"],
    ["ڱ", "ل", "م", "ن", "ڻ", "و", "ھ", "ء", "ي"],
]


def validate_pati(rows: list[list[str]]) -> None:
    flat = [u for r in rows for u in r]
    assert len(flat) == 52, f"Expected 52 teaching units, got {len(flat)}"
    assert len(set(flat)) == 52, "Duplicate teaching unit detected in pati"
    assert "ٽ" in rows[0], "Missing U+067D (ٽ) in Row 1"
    assert "جھ" in rows[1] and "جهه" not in flat, "Aspirated digraph must be جھ (U+062C+06BE)"
    assert "گھ" in rows[3] and "گهه" not in flat, "Aspirated digraph must be گھ (U+06AF+06BE)"
    assert "ھ" in rows[4], "Alphabet chart row 5 must include knotted Sindhi Heh (U+06BE)"


def validate_font(font_path: str) -> None:
    assert features.check("raqm"), "RAQM shaping is required for sd/rtl rendering"
    tt = TTFont(font_path)
    cmap = tt.getBestCmap()
    for row in CANONICAL_52_PATI:
        for unit in row:
            for ch in unit:
                assert ord(ch) in cmap, f"Missing glyph for {ch} (U+{ord(ch):04X}) in {font_path}"
    langs = set()
    if "GSUB" in tt:
        for sr in tt["GSUB"].table.ScriptList.ScriptRecord:
            if sr.ScriptTag == "arab":
                for lsr in sr.Script.LangSysRecord:
                    langs.add(lsr.LangSysTag)
    assert "SND " in langs, f"Font {font_path} lacks OpenType 'SND ' LangSys (found {sorted(langs)})"


if __name__ == "__main__":
    validate_pati(CANONICAL_52_PATI)
    font = sys.argv[1] if len(sys.argv) > 1 else "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf"
    validate_font(font)
    print(f"PASS: 52 teaching units and OpenType SND/RAQM validated for {font}")
