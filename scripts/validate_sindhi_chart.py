#!/usr/bin/env python3
"""
sindhizai-ultimate v1.0.0-experimental:
Regression validator for the canonical 52-unit Sindhi alphabet chart,
OpenType SND/RAQM font shaping, and strict Sindhi Unicode orthography auditing.
"""
import json
import os
import sys

sys.dont_write_bytecode = True
from fontTools.ttLib import TTFont
from PIL import features

CANONICAL_52_PATI = [
    ["ا", "ب", "ٻ", "ڀ", "ت", "ٿ", "ٽ", "ٺ", "ث", "پ", "ج"],
    ["ڄ", "جھ", "ڃ", "چ", "ڇ", "ح", "خ", "د", "ڌ", "ڏ", "ڊ", "ڍ", "ذ"],
    ["ر", "ڙ", "ز", "س", "ش", "ص", "ض", "ط", "ظ", "ع", "غ"],
    ["ف", "ڦ", "ق", "ڪ", "ک", "گ", "ڳ", "گھ"],
    ["ڱ", "ل", "م", "ن", "ڻ", "و", "ھ", "ء", "ي"],
]

FORBIDDEN_URDU_CONFUSABLES = {
    "\u0679": "Urdu Tteh (ٹ) — use Sindhi ٽ (U+067D) with 4 dots",
    "\u0688": "Urdu Ddal (ڈ) — use Sindhi ڊ (U+068A) with 2 dots below",
    "\u0691": "Urdu Rreh (ڑ) — use Sindhi ڙ (U+0699) with 4 dots",
    "\u06C1": "Urdu Heh Goal (ہ) — use Sindhi ھ (U+06BE) or ه (U+0647)",
    "\u0643": "Arabic Kaf (ك) — use Sindhi ڪ (U+06AA) or ک (U+06A9)",
    "\u06D2": "Urdu Barree Yeh (ے)",
    "\u0624": "Waw with Hamza Above (ؤ) — use ئو in Sindhi loanwords",
}


def validate_pati(rows: list[list[str]]) -> None:
    flat = [u for r in rows for u in r]
    assert len(flat) == 52, f"Expected 52 teaching units, got {len(flat)}"
    assert len(set(flat)) == 52, "Duplicate teaching unit detected in pati"
    assert "ٽ" in rows[0], "Missing U+067D (ٽ) in Row 1"
    assert "جھ" in rows[1] and "جهه" not in flat, "Aspirated digraph must be جھ (U+062C+06BE)"
    assert "گھ" in rows[3] and "گهه" not in flat, "Aspirated digraph must be گھ (U+06AF+06BE)"
    assert "ھ" in rows[4], "Alphabet chart row 5 must include knotted Sindhi Heh (U+06BE)"


def validate_font(font_path: str, require_snd_tag: bool = True) -> dict:
    assert features.check("raqm"), "RAQM shaping is required for sd/rtl rendering"
    assert os.path.isfile(font_path), f"Font file not found: {font_path}"
    tt = TTFont(font_path)
    cmap = tt.getBestCmap()
    missing = []
    for row in CANONICAL_52_PATI:
        for unit in row:
            for ch in unit:
                if ord(ch) not in cmap:
                    missing.append(f"{ch} (U+{ord(ch):04X})")
    assert not missing, f"Missing glyphs in {font_path}: {missing}"
    # Check Sindhi-only signs
    signs_present = {ch: (ord(ch) in cmap) for ch in ("\u06FD", "\u06FE")}
    langs = set()
    if "GSUB" in tt:
        for sr in tt["GSUB"].table.ScriptList.ScriptRecord:
            if sr.ScriptTag == "arab":
                for lsr in sr.Script.LangSysRecord:
                    langs.add(lsr.LangSysTag)
    tt.close()
    has_snd = "SND " in langs
    if require_snd_tag:
        assert has_snd, f"Font {font_path} lacks OpenType 'SND ' LangSys (found {sorted(langs)})"
    return {
        "font": os.path.basename(font_path),
        "units_covered": 52,
        "signs_present": signs_present,
        "arab_langsys": sorted(langs),
        "has_snd_tag": has_snd,
        "raqm": True,
    }


def audit_text_glyphs(text: str, font_path: str) -> dict:
    """Audit an arbitrary Sindhi string against a font cmap and flag Urdu confusables."""
    tt = TTFont(font_path)
    cmap = tt.getBestCmap()
    tt.close()
    missing = []
    confusables = []
    for ch in text:
        if ch.isspace() or ch in ("\u2066", "\u2069", "\u200e", "\u200f"):
            continue
        if ch in FORBIDDEN_URDU_CONFUSABLES:
            confusables.append({"char": ch, "codepoint": f"U+{ord(ch):04X}", "warning": FORBIDDEN_URDU_CONFUSABLES[ch]})
        if ord(ch) not in cmap:
            missing.append({"char": ch, "codepoint": f"U+{ord(ch):04X}"})
    return {
        "ok": len(missing) == 0 and len(confusables) == 0,
        "missing_in_primary_cmap": missing,
        "urdu_confusables": confusables,
    }


if __name__ == "__main__":
    validate_pati(CANONICAL_52_PATI)
    font = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/.local/share/fonts/ScheherazadeNew-Bold.ttf")
    res = validate_font(font, require_snd_tag=False)
    print(json.dumps(res, ensure_ascii=False))
