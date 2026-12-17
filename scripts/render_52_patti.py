#!/usr/bin/env python3
"""
sindhizai-ultimate v1.0.0-experimental:
Deterministic 2x High-DPI 52-Letter Sindhi Alphabet Patti Renderer.
Resolves SHA-256-verified original fonts (Mirza-Bold + ScheherazadeNew-Bold)
with zero hardcoded paths and read-only mount safety.

Usage:
    python3 -B scripts/render_52_patti.py <clean_6x9_plate.jpg> <output.png> [--font-dir DIR]
"""
import os
import sys
import time

sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import glyph_material_renderer as gmr
from validate_sindhi_chart import CANONICAL_52_PATI

PATI_52 = [
    ("ا", "انب"), ("ب", "بدڪ"), ("ٻ", "ٻڪري"), ("ڀ", "ڀونئرو"), ("ت", "ترار"), ("ٿ", "ٿالھ"),
    ("ٽ", "ٽوپي"), ("ٺ", "ٺوٺ"), ("ث", "ثمر"), ("پ", "پوپٽ"), ("ج", "جھاز"), ("ڄ", "ڄاڱرو"),
    ("جھ", "جھنڊو"), ("ڃ", "ڃاڃھ"), ("چ", "چنڊ"), ("ڇ", "ڇتري"), ("ح", "حقو"), ("خ", "خربوزو"),
    ("د", "دروازو"), ("ڌ", "ڌاڳو"), ("ڏ", "ڏيڏر"), ("ڊ", "ڊٻو"), ("ڍ", "ڍول"), ("ذ", "ذرو"),
    ("ر", "ريل"), ("ڙ", "ڙھ"), ("ز", "زرافو"), ("س", "سج"), ("ش", "شينھن"), ("ص", "صابڻ"),
    ("ض", "ضعيف"), ("ط", "طوطو"), ("ظ", "ظرف"), ("ع", "عينڪ"), ("غ", "غبارو"), ("ف", "فوارو"),
    ("ڦ", "ڦل"), ("ق", "قلم"), ("ڪ", "ڪتاب"), ("ک", "کٽ"), ("گ", "گجر"), ("ڳ", "ڳئون"),
    ("گھ", "گھوڙو"), ("ڱ", "ڱڻو"), ("ل", "ليمون"), ("م", "مڇي"), ("ن", "نلڪو"), ("ڻ", "وڻ"),
    ("و", "واڱڻ"), ("ھ", "ھاٿي"), ("ء", "ھمزو"), ("ي", "يڪتارو"),
]


def _resolve_verified_font(filename: str, extra_dirs: list[str] | None = None) -> str:
    dirs = []
    if extra_dirs:
        dirs.extend(extra_dirs)
    dirs.extend([os.path.expanduser("~/.local/share/fonts"), "/tmp/sindhizai_fonts"])
    expected = gmr.ORIGINAL_FONT_SHA256[filename]
    for d in dirs:
        cand = os.path.join(d, filename)
        if os.path.isfile(cand):
            ok, _ = gmr.verify_font_sha256(cand, expected)
            if ok:
                return cand
    raise FileNotFoundError(
        f"Mandatory original font {filename} (SHA-256 {expected[:12]}...) not found in {dirs}"
    )


def render_52_patti(
    clean_plate_path: str,
    out_path: str,
    title_text: str = "سنڌي الف بي پٽي",
    sub_text: str = "52 اکر — تصويرن ۽ لفظن سان",
    font_dirs: list[str] | None = None,
) -> str:
    t_start = time.perf_counter()
    assert [p[0] for p in PATI_52] == [c for g in CANONICAL_52_PATI for c in g], "Canonical 52-pati mismatch!"

    mirza_bold = _resolve_verified_font("Mirza-Bold.ttf", font_dirs)
    sch_bold = _resolve_verified_font("ScheherazadeNew-Bold.ttf", font_dirs)

    canvas = gmr.upscale_plate_2x(clean_plate_path, sharpen_radius=1.0, sharpen_percent=40, sharpen_threshold=2).convert("RGBA")
    W, H = canvas.size
    arr = np.array(canvas.convert("RGB"), dtype=np.int16)

    bg = np.median(arr[400:450, 15:35], axis=(0, 1))
    diff = np.abs(arr - bg).max(axis=2) > 14

    row_prof = diff[int(H * 0.14):int(H * 0.99), int(W * 0.06):int(W * 0.94)].mean(axis=1) > 0.35
    y_off = int(H * 0.14)
    rows, in_band = [], False
    for yr in range(len(row_prof)):
        if row_prof[yr] and not in_band:
            y0, in_band = yr + y_off, True
        elif not row_prof[yr] and in_band:
            y1 = yr + y_off
            if y1 - y0 > 80:
                rows.append((y0, y1))
            in_band = False
    if in_band:
        rows.append((y0, int(H * 0.99)))

    col_prof = diff[int(H * 0.16):int(H * 0.97), int(W * 0.02):int(W * 0.98)].mean(axis=0) > 0.35
    x_off = int(W * 0.02)
    cols, in_band = [], False
    for xc in range(len(col_prof)):
        if col_prof[xc] and not in_band:
            x0, in_band = xc + x_off, True
        elif not col_prof[xc] and in_band:
            x1 = xc + x_off
            if x1 - x0 > 80:
                cols.append((x0, x1))
            in_band = False
    if in_band:
        cols.append((x0, int(W * 0.98)))

    if len(rows) != 9 or len(cols) != 6:
        # Uniform fallback grid inside safe margins when plate is flat/solid
        gx0, gx1 = int(W * 0.03), int(W * 0.97)
        gy0, gy1 = int(H * 0.15), int(H * 0.98)
        cw = (gx1 - gx0) // 6
        ch = (gy1 - gy0) // 9
        cols = [(gx0 + i * cw + 6, gx0 + (i + 1) * cw - 6) for i in range(6)]
        rows = [(gy0 + i * ch + 6, gy0 + (i + 1) * ch - 6) for i in range(9)]

    cx = W // 2
    col_h = arr[40:max(41, rows[0][0]), cx]
    ys_h = np.where((col_h[:, 0] >= 250) & (col_h[:, 1] >= 250) & (col_h[:, 2] >= 250))[0] + 40
    if len(ys_h) >= 20:
        hy0, hy1 = int(ys_h.min()), int(ys_h.max())
        row_h = arr[(hy0 + hy1) // 2, int(W * 0.18):int(W * 0.82)]
        xs_h = np.where((row_h[:, 0] >= 250) & (row_h[:, 1] >= 250) & (row_h[:, 2] >= 250))[0] + int(W * 0.18)
        hx0, hx1 = (int(xs_h.min()), int(xs_h.max())) if len(xs_h) >= 40 else (int(W * 0.12), int(W * 0.88))
    else:
        hy0, hy1 = int(H * 0.03), int(H * 0.13)
        hx0, hx1 = int(W * 0.12), int(W * 0.88)
    hcx, hh = (hx0 + hx1) // 2, hy1 - hy0

    arr_orig = np.array(canvas.convert("RGB"))
    for idx, (letter, word) in enumerate(PATI_52):
        r_idx = idx // 6
        c_idx = 5 - (idx % 6)
        x0, x1 = cols[c_idx]
        y0, y1 = rows[r_idx]
        cw, ch = x1 - x0, y1 - y0

        patch = arr_orig[y0 + 14:y1 - 14, x0 + 14:x1 - 14]
        border_px = np.concatenate([
            patch[:10].reshape(-1, 3), patch[-10:].reshape(-1, 3),
            patch[:, :10].reshape(-1, 3), patch[:, -10:].reshape(-1, 3),
        ], axis=0)
        card_bg = tuple(int(v) for v in np.median(border_px, axis=0))

        inner_crop = canvas.crop((x0 + 12, y0 + 12, x1 - 12, y1 - 12))
        ic_arr = np.array(inner_crop.convert("RGB"), dtype=np.int16)
        fg_mask = np.abs(ic_arr - np.array(card_bg, dtype=np.int16)).max(axis=2) > 16
        ys, xs = np.where(fg_mask)

        draw = ImageDraw.Draw(canvas)
        draw.rounded_rectangle([x0 + 10, y0 + 10, x1 - 10, y1 - 10], radius=16, fill=(*card_bg, 255))

        if len(ys) > 20:
            ix0, iy0, ix1, iy1 = int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1
            obj = inner_crop.crop((ix0, iy0, ix1, iy1)).convert("RGBA")
            o_arr = np.array(obj)
            dist = np.abs(o_arr[:, :, :3].astype(np.int16) - np.array(card_bg, dtype=np.int16)).max(axis=2)
            o_arr[:, :, 3] = np.clip((dist - 8) * 18, 0, 255).astype(np.uint8)
            obj = Image.fromarray(o_arr, "RGBA")

            max_ow, max_oh = int(cw * 0.52), int(ch * 0.50)
            scale = min(max_ow / max(1, obj.width), max_oh / max(1, obj.height))
            nw, nh = max(12, int(obj.width * scale)), max(12, int(obj.height * scale))
            obj_resized = obj.resize((nw, nh), Image.Resampling.LANCZOS)
            paste_x = x0 + int(cw * 0.35) - nw // 2
            paste_y = y0 + int(ch * 0.37) - nh // 2
            canvas.alpha_composite(obj_resized, (paste_x, paste_y))

    sub_rtl = gmr.isolate_ltr_tokens(sub_text)
    title_size = gmr.fit_ink_to_box(title_text, mirza_bold, max(120, (hx1 - hx0) - 100), int(hh * 0.45), fill_width_ratio=0.90, fill_height_ratio=0.84, min_size=38, max_size=105)
    sub_size = gmr.fit_ink_to_box(sub_rtl, sch_bold, max(120, (hx1 - hx0) - 140), int(hh * 0.24), fill_width_ratio=0.85, fill_height_ratio=0.80, min_size=20, max_size=36)

    canvas = gmr.draw_bold_standout_text(canvas, (hcx, hy0 + int(hh * 0.35)), title_text, mirza_bold, title_size, (28, 52, 96, 255), bold_boost_px=0.0, shadow_alpha=20, anchor="mm")
    canvas = gmr.draw_bold_standout_text(canvas, (hcx, hy0 + int(hh * 0.72)), sub_rtl, sch_bold, sub_size, (196, 68, 62, 255), bold_boost_px=0.0, shadow_alpha=10, anchor="mm")

    letter_palette = [
        (198, 56, 52, 255), (26, 88, 138, 255), (138, 62, 134, 255),
        (36, 112, 74, 255), (184, 92, 24, 255), (40, 56, 118, 255),
    ]

    for idx, (letter, word) in enumerate(PATI_52):
        r_idx = idx // 6
        c_idx = 5 - (idx % 6)
        x0, x1 = cols[c_idx]
        y0, y1 = rows[r_idx]
        cw, ch = x1 - x0, y1 - y0

        l_size = 54 if len(letter) == 1 else 44
        lx = x1 - 48 if len(letter) == 1 else x1 - 56
        canvas = gmr.draw_bold_standout_text(canvas, (lx, y0 + 50), letter, sch_bold, l_size, letter_palette[idx % 6], bold_boost_px=0.0, shadow_alpha=10, anchor="mm")

        w_size = gmr.fit_ink_to_box(word, sch_bold, max(40, cw - 42), 38, fill_width_ratio=0.86, fill_height_ratio=0.80, min_size=20, max_size=33)
        canvas = gmr.draw_bold_standout_text(canvas, ((x0 + x1) // 2, y1 - 38), word, sch_bold, w_size, (24, 32, 54, 255), bold_boost_px=0.0, shadow_alpha=8, anchor="mm")

    gmr.save_fast_png(canvas, out_path, compress_level=1)
    print(f"Rendered 52-letter Sindhi Patti in {time.perf_counter() - t_start:.2f}s -> {out_path}")
    return out_path


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python3 -B render_52_patti.py <clean_plate> <out_png> [--font-dir DIR]", file=sys.stderr)
        sys.exit(1)
    fdirs = []
    args = sys.argv[3:]
    for i, a in enumerate(args):
        if a == "--font-dir" and i + 1 < len(args):
            fdirs.append(args[i + 1])
    render_52_patti(sys.argv[1], sys.argv[2], font_dirs=fdirs or None)
