# Artistic Intelligence & All-Niche Editorial Poster Blueprints

## Signature Editorial Poster Architecture (Zero-Text Art Plate + Deterministic Sindhi Layer)
When designing any high-impact poster, generate a **completely text-free** art plate that builds visual luxury through four layered architectural zones:
1. **Perimeter Framing Border:** Full-bleed ornamental or geometric border tailored to the niche (e.g., crimson-and-indigo Ajrak tilework for heritage, double-hairline gold filigree for weddings/tributes, brushed-alloy geometric frame for tech/corporate, hand-inked botanical/arch border for food/hospitality).
2. **Upper Title Field (Clean Contrast Zone):** Smooth patterned/textured upper backdrop (occupying roughly the top 30–38%) fading seamlessly into the main scene so the 3D hero headline and subtitle sit with unmistakable clarity and high contrast.
3. **Hero Centerpiece & Depth Scene:** One unmistakable focal object/subject in the mid-canvas (e.g., mirrorwork Sindhi Topi over the Indus sunset, steaming biryani copper handi, architectural school courtyard, glowing geometric emblem, wedding lantern arch) with atmospheric lighting, rim glow, and natural depth.
4. **Lower Accent Zone (Ribbon or Glass Anchor):** Dedicated clean space at the bottom (roughly the bottom 12–18%) prepared for either a curved/swallowtail patterned ribbon banner, chamfered heritage plaque, or frosted glass pill holding the banner/tagline/date line — always rendered with our SHA-256-verified Sindhi fonts.

*Critical Rule:* The image-generation prompt must always forbid all text, letters, calligraphy, watermarks, or gibberish script inside the art plate, leaving crisp breathing room in the upper title field and lower accent zone for Python compositing.

## All-Niche Visual Art-Direction Matrix
| Niche | Border & Header Motif | Hero Centerpiece & Scene | Lower Banner / Pill Style | Primary 3D Material & Font Pairing |
| :--- | :--- | :--- | :--- | :--- |
| **Heritage & Culture** | Full-bleed crimson/indigo/ivory Ajrak geometric border + patterned top band | Sindhi Topi (mirrorwork), Ajrak drape, Indus River golden-hour sunset, wooden boats, Bhit Shah / Makli domes | Curved/swallowtail Ajrak-red ribbon with gold trim & ivory-gold text | `chrome_gold` / Luminous Heritage Gold (`Mirza-Bold` + `Harmattan-Bold` + `ScheherazadeNew-Bold`) |
| **Education & School Tributes** | Deep navy/slate architectural border with subtle gold corner flourishes | Sunlit school courtyard, books, laurels, graduation cap, dignified campus perspective | Frosted navy glass pill with crisp gold border | Luminous Heritage Gold (`Mirza-Bold` + `ScheherazadeNew-Bold`) |
| **Food, Restaurant & Biryani Promos** | Warm burgundy/saffron filigree or brass corner frame | Overhead/3/4 hero dish with steam wisps, saffron, cardamom, copper handi, dramatic rim lighting | Dark obsidian/burgundy chamfered ribbon or frosted pill with gold/amber trim | Warm Brass/Gold 3D (`Mirza-Bold` + `Harmattan-Bold`) |
| **Tech, AI & Startups** | Precision cyan/graphite geometric hairline frame + subtle grid fade | Futuristic glowing glass prism, circuit motifs, sleek dark obsidian/indigo studio lighting | Dark translucent frosted glass pill with luminous cyan/gold rim | Studio `chrome_silver` or `chrome_gold` (`Mirza-Bold` + `Harmattan-Bold`) |
| **Weddings & Formal Invitations** | Ornate Mughal/Sindhi floral arch border, soft emerald/ivory/burgundy velvet fade | Hanging brass lanterns, jasmine/rose petals, delicate candlelit courtyard bokeh | Swallowtail silk ivory/crimson ribbon with thin gold hairline | Luminous Heritage Gold or Silk Ivory-Gold (`Lateef-ExtraBold` / `Mirza-Bold` + `Lateef-Bold`) |
| **Religious, Eid & Mawlid** | Deep emerald/midnight-blue geometric star-lattice border | Crescent moon, ornate masjid arches, warm golden lanterns, peaceful twilight sky | Deep emerald/midnight chamfered plaque with gold diamond dividers | Luminous Heritage Gold (`Mirza-Bold` + `ScheherazadeNew-Bold`) |
| **Sports, Youth & Community Events** | Dynamic angled carbon/gold border with subtle energy streaks | Stadium floodlights, trophy silhouette, dramatic motion dust/sparks in dusk sky | High-contrast chamfered dark ribbon with bold metallic trim | Studio `chrome_gold` / `chrome_silver` (`Mirza-Bold` + `Harmattan-Bold`) |
| **Health, Medical & Awareness** | Clean teal/navy rounded geometric frame with soft clinical light gradient | Minimalist botanical leaf, clean stethoscope/care motif, calm airy daylight backdrop | Crisp frosted white-blue or deep teal glass pill | Clean `chrome_silver` / Crisp Navy-Teal (`Harmattan-Bold` + `ScheherazadeNew-Bold`) |

## Optical Balance & Hierarchy (Preserved Baseline)
1. **Optical Ink Centering (`measure_ink_center_offset`):** Tall Sindhi ascenders (`ل`, `ڪ`, `ڳ`, `ت`) pull visual weight upward — always apply `dy = measure_ink_center_offset(text, font, size)` inside ribbons, pills, and plaques so every line sits optically dead-center on the first pass.
2. **3-Tier Scale Contrast (at 2x `1728×2304`):**
   - **Hero:** `Mirza-Bold.ttf` or `Lateef-ExtraBold.ttf` (`145–270px` depending on word count), 3D luminous gold or studio chrome.
   - **Subtitle / Secondary:** `40–48%` of Hero height (`Harmattan-Bold.ttf` or `ScheherazadeNew-Bold.ttf`).
   - **Details / Banner / Ribbon / Footer:** `ScheherazadeNew-Bold.ttf` or `Lateef-Bold.ttf` (`46–82px`), `fill_width_ratio <= 0.90` for clean border and corner-flourish clearance.
3. **Adaptive Dot Protection:** Always keep `bold_boost_px = 0.0` on multi-dot/harakat Sindhi lines (`پ`, `ڦ`, `ٽ`, `ٺ`, `ڳ`, `ڄ`, `ڃ` + `ًٌٍَُِّْ`) so dots never thicken or merge.
4. **Scene-Matched Material Palettes:**
   - **Luminous Heritage Gold (No Dark Banding):** `RGB (245..255, 206..238, 84..128)` with warm ivory inner stroke `(255, 252, 232)`, deep navy extrusion `(12, 20, 54)`, and subtle gold rim `(172, 120, 22)`.
   - **Studio Chrome Gold / Silver:** `palette="chrome_gold"` or `"chrome_silver"` for commercial, sports, tech, and award posters.
   - **Silk Ribbon Ivory-Gold:** `RGB (255, 234..250, 180..224)` with deep burgundy extrusion `(64, 8, 14)` on crimson/indigo heritage ribbons.
   - **Coloring Book Hollow:** `hollow=True, hollow_fill=(255, 255, 255), outline_width=3.2`.
