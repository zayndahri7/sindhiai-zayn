---
name: sindhiai-zayn
description: Create stunning modern Sindhi posters, flyers, tributes, invitations, ads, and social graphics with accurate 2x DPI Sindhi Unicode typography, stacked multi-line heroes, frosted glass UI accents, and fast zero-loss compositing. Use whenever generating, editing, or repairing Sindhi-script graphics.
---
# Sindhiai-Zayn (v6.5 - Modern Native Art Direction + Typography-First Layout + Zero-Loss Fast Sindhi Engine)

Use the host's native image model as **art director** and `scripts/glyph_material_renderer.py` as the **deterministic 2x high-DPI Sindhi engine**.

## 0. Modern Native Art Direction Default (`v6.3+` - Never Force Outdated Templates)

- **Default to Contemporary Global Design:** Do **NOT** force traditional Ajrak borders, oval/circular portrait frames, Mughal arches, flat crimson strips, or boxed cream cards unless the user explicitly asks for a heritage, cultural, or traditional Sindhi aesthetic.
- **Let Nano Banana Direct Modern Visuals:** For general posters, tributes, business ads, events, and photo-composites, design full-bleed modern editorial compositions matching top English/global social media graphics: edge-framed ambient visuals, volumetric rim lighting, translucent frosted glass panels, subtle oversized background numerals/watermarks (e.g. `30`), crisp divider hairlines, and generous negative space.
- **Cultural/Traditional Only on Request:** Activate Ajrak borders, arches, rilli, lanterns, and ornate parchment plaques only when the prompt specifically requests traditional Sindhi heritage styling.

## 1. Unified Execution Policy (Pick One Fast Path)

1. **Path A - 52-Letter Sindhi Patti / Dense Educational Grid (`1 image_gen` + `1 bash`):**
   - Generate a **100% text-free 6x9 illustration plate** with a blank white header pill.
   - Run `python3 scripts/render_52_patti.py <clean_plate.jpg> <output.png>` (canonical title: `سنڌي الف بي پٽي`), inspect once via `view_file`, and deliver via `google:show_file`.
2. **Path B - New Posters, Flyers, Ads, Invitations & Cards (`1 image_gen` + `1 bash`):**
   - Generate **1 single scale-locked text-free art plate** (`aspect_ratio='3:4'`). For text-heavy posters (bootcamps, flyers, announcements), request **edge-framed / corner-accented visuals leaving 60-75% open center space** so typography is the hero.
   - Run **1 consolidated Python script** using `ensure_sindhi_fonts()`, `upscale_plate_2x()`, `normalize_sindhi_text()`, `measure_ink_center_offset()`, `compute_paired_line_half_gap()`, `render_studio_3d_metallic_word` / `render_v05_native_style_layer`, and `save_fast_png(..., compress_level=1)`.
   - Inspect once via `view_file` and deliver via `google:show_file`.
3. **Path C - Existing Image Repair, Localization, or Photo-Composite:**
   - **Photo-composite:** Pass `image_references=[user_photo]` with an identity-lock prompt (`1 image_gen` clean negative-space scene) -> 1 Python pass.
   - **Existing image repair / localization:** Zero `image_gen` calls when local OpenCV/Telea cleanup suffices, keeping all accurate native **PASS** regions pixel-identical.
4. **Path D - Native-First Complex Scene Typography:**
   - Generate natively only when full 3D scene-integrated lettering is required; scan once, preserve every **PASS** block pixel-identical, and repair only defective blocks.

## 2. Typography-First Standout Layout Intelligence (`v6.4`)

- **Auto-Stack Long Heroes (Never Shrink to One Wide Line):**
  - If a headline exceeds **14-16 characters** or **3+ words**, split it semantically across **2-3 bold centered lines** so every hero word stays massive (`170-225px` at `1728x2304`) instead of shrinking below `110px`.
  - Keep tight vertical stack rhythm (`hero_line_step ≈ font_size * 1.05..1.12`) so stacked lines read as one unified monument.
- **Auto-Wrap Long Subtitles & Tribute Lines:**
  - Never squeeze `> 30 chars` of supporting copy into a tiny `46-54px` single line. Wrap into **2 balanced centered lines** at **`64-82px`** so WhatsApp/phone users read everything effortlessly without zooming.
- **Typography-First Vertical Rhythm:**
  - Give text **50-65%** of the vertical canvas whenever copy has 4+ blocks. Prefer edge-accented plates or cleanly zoned top/bottom layouts over giant central obstacles that crush all text into the bottom 30%.
- **Modern Frosted Glass Pills & Accent Ribbons (Zero-Clip Safe Margin):**
  - Frame eyebrows, promo offers, date/venue pairs, and contact lines inside sleek semi-transparent rounded pills (`rgba` dark fill + thin `2-3px` luminous cyan/gold hairline stroke, `radius=24..40px`) when separation adds punch.
  - Enforce a hard **`>= 5%` left/right safe margin** (`max_w <= int(W * 0.90)`) inside the canvas and `>= 48px` inner pill padding so **zero glyphs or edges ever clip**.

## 3. Locked Mobile-First Sizing, Spacing & Orthography (`v6.2-v6.4`)

- **Auto-size baselines (`1728x2304` 2x DPI):** `top_bar` cap `114px`, `hero` cap `232px` (stacked 2-3 lines when long), `hero_sub` cap `142px`, `subtitle` cap `82px`, `strip` cap `114px`, `detail` cap `68px`, `detail_2` cap `90px`.
- **Locked Paired-Line Spacing:** Always use `half_gap = compute_paired_line_half_gap(p1_sz, p2_sz)` (`int((p1_sz + p2_sz) * 0.42) + 8`) for 2-line paired blocks so lines stay cohesive and overlap-free.
- **Orthography Guardrail (`normalize_sindhi_text`):** Single Sindhi `ھ` (`U+06BE`) in `شاھ` and digraphs, plain `د` in `دوھيڙا`, Western digits (`0-9`), wrap comma-formatted numbers/currencies/percents (`\u2066Rs. 1,250\u2069`, `\u206625%\u2069`, `\u20661.5\u2069`) as explicit LTR runs with `isolate_digits=False` on that line, use `ئ`+`و` (`گرائونڊ`, `آئوٽ`) instead of Urdu `ؤ` (`U+0624`), and reject Urdu *toye* hats (`ٹ`, `ڈ`, `ڑ`).

## 4. Locked Font Stack

- **Headlines / 3D Display:** `Mirza-Bold.ttf` (default) or `Lateef-ExtraBold.ttf` (calligraphic heritage/wedding).
- **Subtitles / Details / Charts:** `ScheherazadeNew-Bold.ttf` (primary) and `Harmattan-Bold.ttf` (clean secondary/details).
- **Modern Geometric:** `NotoKufiArabic-Bold.ttf` (only when the line has NO `ڌ` `U+068C`).

## 5. Progressive Disclosure References (Load Only When Needed)

- `references/sindhi-typography-knowledge.md` - 52-letter canonical *pati*, Unicode rules, and digraph tables.
- `references/layout-design-patterns.md` - Niche layout blueprints (wedding, sports, education, ads, stickers).
- `references/artistic-presets.md` - Optical ink centering, 3-tier sizing ratios, and luminous gold/chrome/silk material recipes.
