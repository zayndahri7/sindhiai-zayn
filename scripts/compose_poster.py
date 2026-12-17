#!/usr/bin/env python3
"""
Reusable JSON-driven 2x DPI (1728x2304) modern Sindhi poster composer for sindhizai-exp (v6.5).

Usage:
    python3 scripts/compose_poster.py spec.json
"""
import json
import os
import sys
import time
from PIL import Image

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)
import glyph_material_renderer as g

FONTS = {
    "mirza": os.path.expanduser("~/.local/share/fonts/Mirza-Bold.ttf"),
    "lateef": os.path.expanduser("~/.local/share/fonts/Lateef-ExtraBold.ttf"),
    "scheh": os.path.expanduser("~/.local/share/fonts/ScheherazadeNew-Bold.ttf"),
    "harm": os.path.expanduser("~/.local/share/fonts/Harmattan-Bold.ttf"),
    "kufi": "/usr/share/fonts/truetype/noto/NotoKufiArabic-Bold.ttf",
}


def resolve_font(name: str) -> str:
    return FONTS.get(name.lower(), name)


def compose(spec: dict) -> dict:
    t0 = time.perf_counter()
    g.ensure_sindhi_fonts()
    plate = g.upscale_plate_2x(spec["plate"])
    W, H = plate.size
    canvas = plate.convert("RGBA")

    if "scrim" in spec:
        sc = spec["scrim"]
        canvas = g.apply_smooth_scrim(
            canvas,
            sc["start_y"],
            sc["end_y"],
            color=tuple(sc.get("color", [9, 13, 22])),
            max_alpha=int(sc.get("max_alpha", 225)),
        )

    for el in spec.get("elements", []):
        kind = el["type"]
        if kind == "glass_pill":
            canvas = g.draw_glass_pill(
                canvas,
                tuple(el["box"]),
                fill_rgba=tuple(el.get("fill", [12, 18, 30, 175])),
                border_rgba=tuple(el.get("border", [232, 194, 102, 220])),
                border_w=int(el.get("border_w", 3)),
                radius=int(el.get("radius", 38)),
                blur_bg=int(el.get("blur", 12)),
                glow_rgba=tuple(el["glow"]) if el.get("glow") else None,
            )
        elif kind == "ribbon":
            canvas = g.draw_chamfer_ribbon(
                canvas,
                tuple(el["box"]),
                fill_rgba=tuple(el.get("fill", [22, 18, 14, 215])),
                border_rgba=tuple(el.get("border", [236, 194, 96, 240])),
                border_w=int(el.get("border_w", 4)),
                notch=int(el.get("notch", 44)),
            )
        elif kind == "divider":
            canvas = g.draw_gradient_divider(
                canvas,
                int(el["y"]),
                int(el.get("width", 880)),
                tuple(el.get("left", [176, 134, 52])),
                tuple(el.get("mid", [252, 222, 136])),
                tuple(el["right"]) if el.get("right") else None,
                thickness=int(el.get("thickness", 3)),
                alpha=int(el.get("alpha", 230)),
                diamond=bool(el.get("diamond", False)),
            )
        elif kind == "hero_3d_stack":
            font = resolve_font(el.get("font", "mirza"))
            lines = [g.normalize_sindhi_text(ln, isolate_digits=bool(el.get("isolate_digits", True))) for ln in el["lines"]]
            max_w = int(el.get("max_w", int(W * 0.88)))
            max_h = int(el.get("max_h", 250))
            cap = int(el.get("cap", 210))
            sz = min(g.fit_text_to_box(ln, font, max_w, max_h, fill_width_ratio=0.90, fill_height_ratio=0.84, max_size=cap) for ln in lines)
            for ln, yc in zip(lines, el["ys"]):
                off = g.measure_ink_center_offset(ln, font, sz, bold_boost_px=0.0)
                canvas = g.composite_studio_3d_metallic_word(
                    canvas, ln, font, sz, (W // 2, int(yc) + off),
                    palette=el.get("palette", "chrome_gold"),
                    bevel_depth_px=float(el.get("bevel", 6.5)),
                    extrude_dx=int(el.get("dx", 4)),
                    extrude_dy=int(el.get("dy", 7)),
                    rim_color=tuple(el.get("rim", [90, 62, 16])),
                    extrude_color=tuple(el.get("extrude", [14, 18, 28])),
                    shadow_alpha=int(el.get("shadow_alpha", 155)),
                )
        elif kind == "text":
            font = resolve_font(el.get("font", "scheh"))
            iso = bool(el.get("isolate_digits", True))
            txt = g.normalize_sindhi_text(el["text"], isolate_digits=iso)
            max_w = int(el.get("max_w", int(W * 0.90)))
            max_h = int(el.get("max_h", 110))
            cap = int(el.get("cap", 72))
            bb = float(el.get("bold_boost", 0.86))
            sa = int(el.get("shadow_alpha", 155))
            fill = tuple(el.get("fill", [255, 253, 248, 255]))
            sz = g.fit_text_to_box(txt, font, max_w, max_h, fill_width_ratio=0.92, fill_height_ratio=0.84, max_size=cap)
            off = g.measure_ink_center_offset(txt, font, sz, bold_boost_px=bb)
            canvas = g.draw_bold_standout_text(canvas, (W // 2, int(el["y"]) + off), txt, font, sz, fill=fill, bold_boost_px=bb, shadow_alpha=sa, anchor="mm")

    out_path = spec["out"]
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    g.save_fast_png(canvas.convert("RGB"), out_path, compress_level=1)
    elapsed = time.perf_counter() - t0
    return {"out": out_path, "elapsed_s": round(elapsed, 3), "size": [W, H]}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python3 compose_poster.py <spec.json>", file=sys.stderr)
        sys.exit(1)
    with open(sys.argv[1], "r", encoding="utf-8") as f:
        res = compose(json.load(f))
    print(json.dumps(res, ensure_ascii=False))
