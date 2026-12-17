# Cross-Script Layout & Typography Design Patterns (Sindhi, Urdu, Arabic, English)

This reference distills proven layout, placement, font-pairing, and visual-hierarchy rules from top-performing Sindhi, Urdu, Arabic, and English posters, invitations, social media graphics, and editorial covers.

## 1. Universal 3-Tier Visual Hierarchy (Canvas Height Ratios)

For any poster of height `H` and width `W`:
- **Outer Safe Margin:** `5%–7%` of `W` and `H` (or inside decorative border/arch inner bounds).
- **Inner Container Padding (Pills, Cards, Ribbons, Banners):** `8%–12%` horizontal padding, `10%–15%` vertical padding so glyphs and dots (`ڀ`, `ڄ`, `ڌ`, `ڏ`, `ي`) never touch borders.
- **Tier 1 — Primary Display (Hero Title):** `11%–18%` of `H` (for 1–3 word hero titles) or `7%–10%` of `H` (for 4–6 word headlines). Should span `65%–88%` of the safe content width.
- **Tier 2 — Secondary Typography (Subtitle, Ribbon, Section Header):** `4.2%–6.2%` of `H`. Should span `55%–82%` of its container width.
- **Tier 3 — Tertiary Details (Body, Date/Time, Venue, Pills, CTA Footer):** `2.2%–3.4%` of `H`. Minimum readable floor on `1080px+` posters: `22px` for body, `24px` for card/CTA text.

## 2. Sindhi & Arabic-Script Specific Rules (Never Copy English Spacing!)

1. **Line Height (Crucial):** Sindhi has tall ascenders (`ا`, `ل`, `ڪ`) and stacked dots above/below (`ڀ`, `ٽ`, `ڏ`, `ڌ`, `ي`).
   - Display headings: `1.22–1.35x` line height (vs English `1.10x`).
   - Body paragraphs & multi-line cards: `1.45–1.70x` line height (vs English `1.35x`).
2. **Zero Positive Tracking:** Never add `letter-spacing > 0` on cursive Sindhi words; it breaks ligatures.
3. **Digit Harmony:** Always use **Western digits (`0–9`)** in Sindhi dates, times, and prices unless Eastern digits are explicitly requested, matched cleanly via `DejaVuSans-Bold` fallback.
4. **Font Pairing Matrix (1 Display + 1 Body/Detail Family):**
   - **Cultural / Heritage / Festival:** `NotoSansArabic-VF#900` or `Lateef-ExtraBold` (Display) + `Harmattan-Bold` (Body/Cards/Ribbons). *Never use `NotoKufiArabic-VF` on words with `ڌ` (`U+068C`).*
   - **Wedding / Calligraphic / Poetry:** `Lateef-ExtraBold` or `Mirza-Bold` (Display) + `Harmattan-Regular/Bold` (Details).
   - **News / Social Media / Community Event:** `NotoSansArabic-VF#800–900` (Headline) + `Harmattan-Bold` (Body/Venue).
   - **Educational / Infographic / Chart:** `ScheherazadeNew-Bold` (Titles & 52-letter *pati*) + `Harmattan-SemiBold` (Labels).
   - **Sports / Commercial Ad / Sale:** `NotoSansArabic-VF#900` (3D/Outlined Impact) + `Harmattan-Bold` (Dates/Prices).

## 3. Ten Proven Layout Blueprints

1. **Cultural / Heritage Festival (3:4 or 4:5):**
   - Decorative arch/Ajrak border (`6%` frame) -> Top curved welcome arch -> Central architectural/cultural backdrop -> Massive 3D Hero Title (`y=34%–52%`) -> Wavy Silk Ribbon Subtitle (`y=56%–63%`) -> 3 Equal Pill Badges (`y=68%–73%`) -> Parchment/Card Schedule (`y=77%–87%`) -> Full-Width CTA Footer Banner (`y=91%–96%`).
2. **Formal Invitation / Wedding Card (3:4 or 5:7):**
   - Top ornamental crest -> Curved intro line -> Hero Couple/Event Title -> Floral divider -> Symmetrical Date/Time/Venue cards -> Host/Organizer footer.
3. **Photo-Composite Social Post / News Tribute (4:5 or 1:1):**
   - Top org/brand pill -> Subject portrait occupying upper/center `55%–65%` with face 100% unobstructed -> Lower-third dark gradient scrim (`28%–35%` height) with gold accent rule -> Crisp 2-line Sindhi headline + date/location strip.
4. **Educational / 52-Letter Chart & Infographic (3:4 or 2:3):**
   - High-contrast Header Banner -> Evenly spaced grid cards/rows (`11+13+11+8+9` for *pati*) -> Numbered circular badges -> Clean source/legend footer.
5. **Sports / Tournament Flyer (4:5 or 3:4):**
   - Dynamic diagonal/split arena background -> Massive angled/3D outlined Title -> Team/Matchup badges -> Date/Time/Ground strip -> Sponsor logos footer.
6. **Commercial / Retail Promo Ad (1:1 or 4:5):**
   - Clean studio product hero -> High-contrast Discount/Price Starburst badge -> Bold 2–4 word offer headline -> Store address/phone CTA bar.
7. **Book / Literary Cover (2:3):**
   - Author name top (`y=8%`) -> Dominant calligraphic/display title (`y=20%–40%`) -> Symbolic illustration middle/lower -> Publisher mark bottom (`y=92%`).
8. **Poetry / Shayari / Quote Card (1:1 or 4:5):**
   - Moody/atmospheric backdrop with `>= 35%` quiet negative space -> Centered 2–4 line couplet at `1.65x` line height -> Subtle gold divider -> Poet name below.
9. **Children's Storybook / Coloring Page (4:5 or 1:1):**
   - Friendly large `Mirza-Bold` or hollow black-outlined letters -> Clear character illustration -> Wide `10%` margins.
10. **Die-Cut Sticker / Brand Badge (1:1):**
    - Centered wordmark/emblem -> Smooth vinyl white die-cut contour -> Subtle drop shadow.
