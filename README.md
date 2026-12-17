# Sindhiai-Zayn (v6.5)

**Modern, accurate, 2x DPI Sindhi poster & social-graphic skill for Gemini** — combines native Nano Banana art direction with a deterministic Python typography engine (`1728x2304`, ~1.5s render) so Sindhi letters, dots, numerals, and layouts come out sharp every time.

## Install in Gemini (Skills-Enabled Accounts)

Copy this repository link, paste it into Gemini, and say:

> **Install the skill from `<YOUR_GITHUB_REPO_URL>`**

Once installed, ask naturally:
- *"Create a modern 3:4 Sindhi poster for a weekend AI & Web Dev bootcamp at City Ground, Shahdadpur."*
- *"Design a moody dark-slate Sindhi biryani promo poster with 25% off and Rs. 1,250."*
- *"Make a modern editorial Sindhi retirement tribute poster using this photo."*

## Free Community Option (No Skills / No Paid Plan Needed)

If your account does not have Skills enabled yet, run the free **Google Colab** poster studio right in your browser (upload any clean background from free Gemini, type your Sindhi text, and download a crisp `1728x2304` PNG in ~2 seconds):

- Open **`colab/sindhiai_zayn_free_community.ipynb`** in Google Colab (`https://colab.research.google.com/github/<YOUR_USERNAME>/<YOUR_REPO>/blob/main/colab/sindhiai_zayn_free_community.ipynb`).

## What's Inside

- `SKILL.md` — Modern art direction default, multi-line hero stacking, frosted glass UI rules, and Sindhi orthography/BiDi guardrails
- `scripts/compose_poster.py` — Reusable JSON-driven poster composer CLI (~1.5s at `1728x2304`)
- `scripts/glyph_material_renderer.py` — Tight-subbox 3D metallic, frosted glass, and optical ink-centering engine
- `scripts/render_52_patti.py` & `scripts/validate_sindhi_chart.py` — Canonical 52-letter Sindhi Patti tools
- `assets/fonts/` — Bundled Sindhi fonts (`Mirza`, `Lateef`, `ScheherazadeNew`, `Harmattan`)
- `references/` — Sindhi typography rules, layout blueprints, and material presets
- `colab/sindhiai_zayn_free_community.ipynb` — 1-click free Google Colab notebook for community users

## License

MIT License — free to use, share, and improve for the Sindhi community.
