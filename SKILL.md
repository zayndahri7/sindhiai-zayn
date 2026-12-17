---
name: sindhiai-zayn
description: Experimental offline Sindhi poster, invitation, ad, infographic, repair, and 52-letter chart engine (v1.1.0). Combines native image art direction with a single fast SHA-256-verified 2x DPI renderer, mandatory 5 original SIL/Google Sindhi fonts, strict verbatim copy preservation, adaptive dot protection, and cached shaping. Use whenever generating, editing, or repairing Sindhi-script graphics.
---

# sindhiai-zayn (v1.1.0)

Combine native Gemini image art direction with the single consolidated offline renderer `scripts/compose_poster.py` (`python3 -B`) for studio-grade **2x DPI (`1728×2304`)** Sindhi graphics across every niche. All Python scripts are **100% offline, pure text, zero-binary, and read-only mount safe**.

## 1. Mandatory 5 Original Sindhi Fonts (Fail-Closed, No Silent Substitution)

| Font File | Expected SHA-256 | Official Google Fonts Raw URL |
| :--- | :--- | :--- |
| `Lateef-Bold.ttf` | `eee405eeb4e81491b0b659fb40dc016765292022d74406c616f72501e160afe2` | `https://raw.githubusercontent.com/google/fonts/main/ofl/lateef/Lateef-Bold.ttf` |
| `Lateef-ExtraBold.ttf` | `ee6406b63af32993054b1f7e2d6ff0fd7c91c409b0d4818bb1d686f709f0cdff` | `https://raw.githubusercontent.com/google/fonts/main/ofl/lateef/Lateef-ExtraBold.ttf` |
| `ScheherazadeNew-Bold.ttf` | `91363517a63dbc7448b5814226d33d845b26b32a461cd159ea0b3f23c7effd2d` | `https://raw.githubusercontent.com/google/fonts/main/ofl/scheherazadenew/ScheherazadeNew-Bold.ttf` |
| `Harmattan-Bold.ttf` | `eb9de49ecb72d34e14c768bea6f9a7831f6bd2c15b062fcc2bb17b0ac967bc67` | `https://raw.githubusercontent.com/google/fonts/main/ofl/harmattan/Harmattan-Bold.ttf` |
| `Mirza-Bold.ttf` | `306b412a39d9f93ca840c13ca62300eb5c7712e2afa94bd7ef2272b51131be6d` | `https://raw.githubusercontent.com/google/fonts/main/ofl/mirza/Mirza-Bold.ttf` |

### Offline startup
Use only the five original bundled font resources. Materialize all skill resources intact in their original relative directories. If the host truncates large inline previews use its supported file retrieval for each resource individually. No network, Drive or cache required for typography. Run python3 -B scripts/font_gate.py before generating artwork. Stop on failure and report the missing or rejected resource. Restore the complete package if needed. Respect platform restrictions.
Use aliases mirza, lateef (ExtraBold), lateef_bold, scheh, harm. For repair use RGB original and matching clean plate with native pixel coordinates. Keep shadows within repair_boxes. Supply one ys per hero line. Scrim is a top-level field. Check exit status and inspect actual result before delivery.

## 2. Fast 6-Step Execution Workflow (Zero Ad-Hoc Scripts)

1. **Lock copy verbatim:** Preserve exact user Unicode, names, poetry, dates, numerals, punctuation, and diacritics (`normalize_copy: false` is the default). Never add unrequested slogans, headings, addresses, or promotional copy.
2. Plan typography using measured boxes.
3. **Generate one text-free 3:4 art plate** (`image_gen:generate_image`) tailored to the user's creative brief with clean title/detail negative space. Never force one template, border, or metallic style on every request.
4. **Run one consolidated render:** Write a compact JSON spec and execute:
   ```bash
   python3 -B scripts/compose_poster.py spec.json
   ```
   Supported `mode` values: `poster` (default), `52_patti`, `repair`, `sticker`.
   Supported `elements`: `glass_pill`, `ribbon`, `divider`, `hero_3d_stack`, `text`, `multiline`, `curved_text`, `perspective_text`, `badge`, `hollow_text`, `neon_text`, `bilingual_pair`.
5. **Inspect once** via `view_file` (verify dots, ligatures, margins, contrast, zero clipping).
6. Return final poster and disclose limitations. Keep diagnostics on request.

## 3. Strict Sindhi Language & Dot Protection Rules

- Always shape with `direction="rtl", language="sd"` and HarfBuzz/RAQM.
- Maintain all **52 canonical Sindhi teaching units** (`11+13+11+8+9`) and authentic `جھ`, `گھ`, `ھ` (`U+06BE`), `ڪ` (`U+06AA`), `ڏ`, `ڌ`, `ڊ`, `ڍ`, `ڀ`, `ڳ`, `ڱ`, `ڻ`, `ڙ`, `ٽ`, `ٺ`, `ڦ`, `ڄ`, `ڃ`.
- `adaptive_bold_boost()` strictly enforces **`bold_boost_px = 0.0`** on multi-dot letters and harakat to prevent dot merging.
- Use `validate_sindhi_chart.py` to audit `cmap`, `SND ` OpenType tag, and Urdu confusable traps (`ٹ`, `ڈ`, `ڑ`, `ہ`, `ك`, `ے`, `ؤ`).

## 4. Progressive Disclosure References (Load Only When Needed)

- `references/sindhi-typography-knowledge.md` — 52-letter inventory, OpenType audit matrix, Unicode distinctions.
- `references/layout-design-patterns.md` — 10 cross-script layout blueprints & proportional hierarchy.
- `references/artistic-presets.md` — 8-niche editorial art-direction matrix & material recipes.
