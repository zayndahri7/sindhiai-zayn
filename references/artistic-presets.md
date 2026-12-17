# Artistic Intelligence & Arabic/Urdu/Sindhi Typography Presets

## Optical Balance & Hierarchy (Learned from Classical Arabic/Urdu Design)
1. **Optical Ink Centering (`measure_ink_center_offset`):** Never rely solely on font-metric `mm` inside banners, pills, or straight ribbons. Tall Sindhi ascenders (`ل`, `ڪ`, `ڳ`, `ت`) pull visual weight upward—apply `dy = measure_ink_center_offset(text, font, size)` so every banner sits optically dead-center on the first pass.
2. **3-Tier Scale Contrast:**
   - **Hero:** `Mirza-Bold.ttf` (`145–178px` at 2x `1728×2304`), 3D luminous gold or studio chrome.
   - **Subtitle / Secondary:** `40–48%` of Hero height (`ScheherazadeNew-Bold.ttf`, `bold_boost_px=0.65–0.75`).
   - **Details / Plaque / Footer:** `ScheherazadeNew-Bold.ttf` or `Harmattan-Bold.ttf` (`46–56px` at 2x), `fill_width_ratio <= 0.90` for clean corner-flourish clearance.
3. **Scene-Matched Material Palettes:**
   - **Luminous Heritage Gold (No Dark Banding):** `RGB (245..255, 206..238, 84..128)` with warm ivory inner stroke `(255, 252, 232)`, deep navy extrusion `(12, 20, 54)`, and subtle gold rim `(172, 120, 22)`.
   - **Studio Chrome Gold / Silver:** `render_studio_3d_metallic_word(..., palette="chrome_gold" | "chrome_silver")` for modern commercial, sports, and award posters.
   - **Silk Ribbon Ivory-Gold:** `RGB (255, 234..250, 180..224)` with deep burgundy extrusion `(64, 8, 14)` on crimson/indigo ribbons.
   - **Coloring Book Hollow:** `render_v05_native_style_layer(..., hollow=True, hollow_fill=(255, 255, 255), outline_width=3.2)`.
