# Sindhi Typography & Unicode Knowledge Base

## 1. Canonical 52-Unit Sindhi Alphabet (11 + 13 + 11 + 8 + 9)
- Row 1 (11): `ا ب ٻ ڀ ت ٿ ٽ ٺ ث پ ج`
- Row 2 (13): `ڄ جھ ڃ چ ڇ ح خ د ڌ ڏ ڊ ڍ ذ`
- Row 3 (11): `ر ڙ ز س ش ص ض ط ظ ع غ`
- Row 4 (8): `ف ڦ ق ڪ ک گ ڳ گھ`
- Row 5 (9): `ڱ ل م ن ڻ و ھ ء ي`
- Note: `جھ` (`U+062C+06BE`) and `گھ` (`U+06AF+06BE`) are multi-code-point aspirated teaching units. Never transcribe them as `جهه` or `گهه`.
- Sindhi-only sign code points: `۽` (`U+06FD`, "and") and `۾` (`U+06FE`, "in").

## 2. Sindhi-Specific Typographic Requirements (SIL & Unicode)
1. **Lam-Alef (`لا`):** Sindhi requires a Sindhi-style `lam-alef` ligature (supported natively in SIL `Lateef`). `Noto Naskh Arabic v2.004` renders standard Arabic diagonal `لا`.
2. **Meem (`م`):** Traditional Sindhi `meem` uses a short tail (unlike Arabic's long descender).
3. **Heh (`U+0647` vs `U+06BE` vs `U+06C1`):**
   - `U+06BE` (`ھ`): Knotted two-eyed heh; used in aspirated digraphs (`جھ`, `گھ`) and in Sindhi Language Authority alphabet charts (`www.sindhila.org`).
   - `U+0647` (`ه`): Standard in ordinary Sindhi words (`سونهن`, `هنڌ`, `اوهان`). SIL `Lateef` maps `U+0647` under `SND` to the knotted Sindhi heh; `Noto Naskh Arabic` renders isolated `U+0647` as an open loop `ه`. Never globally replace `U+0647` with `U+06BE` in ordinary words.
   - `U+06C1` (`ہ`): Urdu Heh Goal; do not substitute for Sindhi `ه`/`ھ`.
4. **Shadda + Kasra & Diacritic Offset:** In Sindhi, `kasra` (`ِ`) with `shadda` (`ّ`) must remain **below the base letter** (not ligated up under the `shadda`), and diacritics on isolate/final forms are left-offset to the nukat.
5. **Punctuation:** Downward Sindhi comma `⹁` (`U+2E41`) and semicolon `⁏` (`U+204F`) vs. standard Arabic `،` (`U+060C`) and `؛` (`U+061B`). Preserve user-provided punctuation verbatim.
6. **Numerals:** Sindhi uses distinct forms for `۶` (`U+06F6`) and `۷` (`U+06F7`).

## 3. Font Audit Matrix (Verified on Host vs. External SIL/MB)
| Font | Version / Source | `arab` `LangSys` | Authentic Sindhi Status |
| :--- | :--- | :--- | :--- |
| **Noto Naskh Arabic** (Regular/Bold) | v2.004 (installed) | `['FAR ', 'KSH ', 'SND ', 'URD ']` | Best installed fallback; exact 52-unit dot coverage, but lacks Sindhi short `meem`, Sindhi `lam-alef`, knotted isolated `U+0647`, and keeps `kasra` under `shadda`. |
| **Noto Sans Arabic** (Regular/Bold) | v2.005 (installed) | `['URD ']` | Lacks `SND` OpenType tag; modern sans aesthetic. |
| **Noto Kufi Arabic** (Regular/Bold) | v2.102 (installed) | `['URD ']` | Lacks `SND` OpenType tag; geometric kufi aesthetic. |
| **SIL Lateef** | v4.400 (OFL, external) | `SND` | Gold standard for Sindhi: Sindhi `lam-alef`, short `meem`, knotted `U+0647`, `shadda+kasra` below base, left-offset diacritics. |
| **SIL Scheherazade New** | v4.500 (OFL, external) | `SND` | Full extended Arabic Naskh coverage with `SND` OpenType features. |
| **SIL Harmattan / MB Latifi / MB Bhitai Sattar** | OFL / Freeware (external) | `SND` / Arabic | Additional authentic Sindhi/South Asian Naskh & display options. |

## 4. Common AI Raster Generation Errors
- Substituting Urdu/Arabic lookalikes: `ب` for `ٻ`, `ج` for `ڃ`, `ق` for `ڦ`, `گ` for `ڳ`, `ت` for `ٺ`, `د` for `ڌ`, `ک` for `ڪ`.
- Adding unrequested tashkeel/diacritics or dropping combining marks (`ُ`, `ِ`, `َ`, `ءَ`).
- Rendering `—` (`U+2014`) in Arabic-only fonts as missing-glyph boxes (`▯`).


## v1.0 Font-to-Genre Pairing Matrix (All 52 Sindhi Letters Verified)

| Design Genre | Recommended Font (`select_font_for_style`) | Best Use Cases |
| --- | --- | --- |
| Wedding / Heritage / Calligraphic | `wedding` / `heritage` (`Lateef` Regular, Bold, ExtraBold) | Invitations, cultural posters, poetic titles, heritage monuments |
| Traditional / Charts / Dense Text | `traditional` / `chart` (`Scheherazade New` Regular, Bold) | 52-letter *pati* charts, educational infographics, formal prose |
| Expressive Display / Retro 3D | `display` / `retro_3d` (`Mirza` Regular, Bold) | Vintage/retro 3D posters, cinema banners, literary covers |
| Modern Clean Naskh / Editorial | `modern_naskh` / `editorial` (`Harmattan` Regular–Bold) | Event details, editorial layouts, clean contemporary cards |
| Geometric Kufi / Tech / Modern Ads | `geometric_kufi` / `modern_ad` (`Noto Kufi Arabic VF` 100–900) | Tech posters, neon signage, bold commercial headlines |
| Sans UI / Condensed / Infographics | `sans_ui` (`Noto Sans Arabic VF` 100–900, width 62–100) | Data cards, UI callouts, compact badges, modern timelines |

## Common Nano Banana Sindhi Failure Patterns (Triage Checklist)

When auditing native Nano Banana output, inspect every word specifically for these high-frequency substitutions:
- `ڀ` (`U+0680`) rendered as `پ` (`U+067E`) or `ي` (missing 4 dots).
- `ڊ` (`U+068A`), `ڌ` (`U+068C`), `ڏ` (`U+068F`), `ڍ` (`U+068D`) collapsed into plain `د` (`U+062F`) or `ذ`.
- `ڳ` (`U+06B3`) or `ڱ` (`U+06B1`) collapsed into `گ` (`U+06AF`) with smudged/missing dots.
- `ڻ` (`U+06BB`) collapsed into `ن` (`U+0646`) or `ٹ`.
- `ڙ` (`U+0699`) collapsed into `ر` (`U+0631`) or `ڑ`.
- `ڪ` (`U+06AA`) replaced with Persian/Urdu `ک` (`U+06A9`) or `ك`.
- `ڄ` (`U+0684`) / `ڃ` (`U+0683`) collapsed into `ج` (`U+062C`).
- Unrequested Arabic *tashkeel* (especially spurious `ُ` / `ِ` / `َ` added by the model on plain Sindhi words).
- Default numeral check: ensure dates, times, years, and counts use Western/English digits (`0`–`9`) unless Eastern numerals were explicitly supplied.
