#!/usr/bin/env python3
"""
sindhiai-zayn v1.1.0:
Consolidated single-entry-point, zero-binary, 100% offline 2x DPI (1728x2304)
Sindhi typography & poster engine.

Key guarantees:
  - Mandatory SHA-256 verification of all 5 original SIL/Google Sindhi fonts
    with early-exit discovery (zero unnecessary Drive/network calls).
  - Fail-closed gate (exit code 2) — never silently substitutes Noto or system fonts.
  - Strict locked-copy preservation (`normalize_copy: false` by default).
  - Full element coverage: glass_pill, ribbon, divider, scrim, hero_3d_stack,
    hero_3d_texture, text, multiline, curved_text, perspective_text, badge,
    hollow_text, neon_text, bilingual_pair, plus modes: poster, 52_patti, repair, sticker.
  - Stage-by-stage timing telemetry (never equates Python time with user wait time).

Usage:
    python3 -B scripts/compose_poster.py spec.json [--font-dir DIR] [--dry-run]
"""
import json
import os
import sys
import time

sys.dont_write_bytecode = True
from PIL import Image

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)
import glyph_material_renderer as g
from validate_sindhi_chart import audit_text_glyphs

ENGINE_ID = "sindhiai-zayn/1.1.0"

RECOVERY_OPTIONS = [
    "Stage 1 (Local Cache): Place the 5 verified original .ttf files in ~/.local/share/fonts/ or /tmp/sindhizai_fonts/ (or pass --font-dir).",
    "Stage 2 (Authorized Google Drive): Retrieve the 5 original .ttf files from your authorized 'sindhizai-fonts' Drive folder into /tmp/sindhizai_fonts/.",
    "Stage 3 (Permitted Official GitHub): Fetch the 5 original OFL .ttf files from https://raw.githubusercontent.com/google/fonts/main/ofl/... via curl -sS -L into /tmp/sindhizai_fonts/.",
    "Stage 4 (User Archive): Extract sindhizai-original-fonts.zip into /tmp/sindhizai_fonts/ and pass --font-dir /tmp/sindhizai_fonts.",
]


import font_gate as gate
import tempfile
from pathlib import Path

def compose(spec,font_dirs=None,dry_run=False):
    start=time.perf_counter()
    info=gate.check(font_dirs)
    if info["status"]!="ok": return info,2
    if dry_run: return info,0
    try:
        with tempfile.TemporaryDirectory() as d:
            for n,b in gate.DATA.items(): (Path(d)/n).write_bytes(b)
            aliases={k:str(Path(d)/v) for k,v in gate.ALIASES.items()}
            info["resolved"]=aliases
            g._FONT_CACHE.clear()
            g._MEASURE_CACHE.clear()
            g._CMAP_CACHE.clear()
            r,k=_render(spec,[d],info,start)
            r["fonts_used"]={n:gate.PATHS[n] for n in r.get("fonts_used",{})}
            r["sha256"]=info["sha256"]
            return r,k
    except (ValueError,KeyError,IndexError,TypeError,OSError,ImportError) as err:
        return dict(status="blocked",error=str(err),fallback_used=False),2

def check_text(text,font):
    gate.coverage(Path(font).name,text)
    return audit_text_glyphs(text,font)

def _prep_text(text: str, spec_normalize: bool, el: dict) -> str:
    """Strict locked-copy default: never normalize unless explicitly opted in."""
    do_norm = bool(el.get("normalize_copy", spec_normalize))
    do_iso = bool(el.get("isolate_digits", False))
    if do_norm:
        return g.normalize_sindhi_text(text, isolate_digits=do_iso)
    if do_iso:
        return g.isolate_ltr_tokens(text)
    return text


def _render(spec,font_dirs,info,t_total):
    font_timings={"font_setup_s":time.perf_counter()-t_total}
    mode = spec.get("mode", "poster")
    if mode not in ("poster","52_patti","repair","sticker"): raise ValueError("Unsupported mode")
    if mode=="repair":
        if not spec.get("repair_boxes") or not spec.get("original"): raise ValueError("Supply original and repair boxes")
        spec=dict(spec,skip_upscale=True)
        with Image.open(spec["original"]) as a, Image.open(spec["plate"]) as b:
            if a.size!=b.size or a.mode!="RGB": raise ValueError("Use matching native size and RGB original")
    if mode == "52_patti":
        for k in ("title","subtitle"):
            if k in spec:
                for n in ("Mirza-Bold.ttf","ScheherazadeNew-Bold.ttf"): gate.coverage(n,spec[k])
        import render_52_patti as rp
        t_r = time.perf_counter()
        out_path = rp.render_52_patti(
            spec["plate"], spec["out"],
            title_text=spec.get("title", "سنڌي الف بي پٽي"),
            sub_text=spec.get("subtitle", "52 اکر — تصويرن ۽ لفظن سان"),
            font_dirs=font_dirs,
        )
        return {
            "engine_id": ENGINE_ID,
            "mode": "52_patti",
            "status": info["status"],
            "out": out_path,
            "font_tier": info["tier"],
            "verified_original_count": info["verified_original_count"],
            "fallback_used": info["fallback_used"],
            "fallback_disclosed": info["fallback_disclosed"],
            "stage_timings": {
                **font_timings,
                "layout_and_render_s": round(time.perf_counter() - t_r, 4),
                "total_python_s": round(time.perf_counter() - t_total, 4),
            },
        }, 0

    font_map = info["resolved"]
    def resolve_font(name: str) -> str:
        key = name.lower()
        return font_map[key]

    # Load plate (upscale 2x unless skip_upscale=True or already target size)
    t_plate = time.perf_counter()
    if spec.get("skip_upscale", False):
        plate = Image.open(spec["plate"]).convert("RGB")
    elif mode == "sticker" and not spec.get("plate"):
        sw, sh = spec.get("canvas_size", [1024, 1024])
        plate = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    else:
        plate = g.upscale_plate_2x(spec["plate"])
    W, H = plate.size
    canvas = plate.convert("RGBA") if mode == "sticker" else plate.convert("RGBA")

    # Optional repair base preservation mask
    if mode == "repair" and spec.get("original") and spec.get("repair_boxes"):
        orig_img = Image.open(spec["original"]).convert("RGB")
        if orig_img.size != (W, H):
            orig_img = orig_img.resize((W, H), Image.Resampling.LANCZOS)
        boxes = [tuple(b) for b in spec["repair_boxes"]]
        canvas = g.composite_masked_background(orig_img, plate.convert("RGB"), boxes, feather_radius=int(spec.get("feather_radius", 3)))

    plate_s = time.perf_counter() - t_plate

    t_render = time.perf_counter()
    spec_norm = bool(spec.get("normalize_copy", False))
    if "scrim" in spec:
        sc = spec["scrim"]
        canvas = g.apply_smooth_scrim(
            canvas, sc["start_y"], sc["end_y"],
            color=tuple(sc.get("color", [9, 13, 22])),
            max_alpha=int(sc.get("max_alpha", 225)),
        )

    used_fonts: dict[str, str] = {}
    boost_log: list[dict] = []
    glyph_audits: list[dict] = []

    for el in spec.get("elements", []):
        kind = el["type"]
        if kind == "glass_pill":
            canvas = g.draw_glass_pill(
                canvas, tuple(el["box"]),
                fill_rgba=tuple(el.get("fill", [12, 18, 30, 175])),
                border_rgba=tuple(el.get("border", [232, 194, 102, 220])),
                border_w=int(el.get("border_w", 3)),
                radius=int(el.get("radius", 38)),
                blur_bg=int(el.get("blur", 12)),
                glow_rgba=tuple(el["glow"]) if el.get("glow") else None,
            )
        elif kind == "ribbon":
            canvas = g.draw_chamfer_ribbon(
                canvas, tuple(el["box"]),
                fill_rgba=tuple(el.get("fill", [22, 18, 14, 215])),
                border_rgba=tuple(el.get("border", [236, 194, 96, 240])),
                border_w=int(el.get("border_w", 4)),
                notch=int(el.get("notch", 44)),
            )
        elif kind == "divider":
            canvas = g.draw_gradient_divider(
                canvas, int(el["y"]), int(el.get("width", 880)),
                tuple(el.get("left", [176, 134, 52])),
                tuple(el.get("mid", [252, 222, 136])),
                tuple(el["right"]) if el.get("right") else None,
                thickness=int(el.get("thickness", 3)),
                alpha=int(el.get("alpha", 230)),
                diamond=bool(el.get("diamond", False)),
            )
        elif kind == "hero_3d_stack":
            font = resolve_font(el.get("font", "mirza"))
            used_fonts[os.path.basename(font)] = font
            lines = [_prep_text(ln, spec_norm, el) for ln in el["lines"]]
            max_w = int(el.get("max_w", int(W * 0.88)))
            max_h = int(el.get("max_h", 250))
            cap = int(el.get("cap", 210))
            sz = min(g.fit_text_to_box(ln, font, max_w, max_h, fill_width_ratio=0.90, fill_height_ratio=0.84, max_size=cap) for ln in lines)
            if len(lines)!=len(el["ys"]): raise ValueError("One y position per headline required")
            for ln, yc in zip(lines, el["ys"]):
                glyph_audits.append({"text": ln, **check_text(ln, font)})
                off = g.measure_ink_center_offset(ln, font, sz, bold_boost_px=0.0)
                xc = int(el.get("x", W // 2))
                canvas = g.composite_studio_3d_metallic_word(
                    canvas, ln, font, sz, (xc, int(yc) + off),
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
            used_fonts[os.path.basename(font)] = font
            txt = _prep_text(el["text"], spec_norm, el)
            glyph_audits.append({"text": txt, **check_text(txt, font)})
            req_bb = float(el["bold_boost"]) if "bold_boost" in el else None
            bb = g.adaptive_bold_boost(txt, font, info["tier"], req_bb)
            boost_log.append({"font": os.path.basename(font), "bold_boost_px": bb})
            max_w = int(el.get("max_w", int(W * 0.90)))
            max_h = int(el.get("max_h", 110))
            cap = int(el.get("cap", 72))
            sa = int(el.get("shadow_alpha", 155))
            fill = tuple(el.get("fill", [255, 253, 248, 255]))
            sz = g.fit_text_to_box(txt, font, max_w, max_h, fill_width_ratio=0.92, fill_height_ratio=0.84, max_size=cap)
            off = g.measure_ink_center_offset(txt, font, sz, bold_boost_px=bb)
            xc = int(el.get("x", W // 2))
            anchor = el.get("anchor", "mm")
            canvas = g.draw_bold_standout_text(canvas, (xc, int(el["y"]) + off), txt, font, sz, fill=fill, bold_boost_px=bb, shadow_alpha=sa, anchor=anchor)
        elif kind == "multiline":
            font = resolve_font(el.get("font", "scheh"))
            used_fonts[os.path.basename(font)] = font
            txt = _prep_text(el["text"], spec_norm, el)
            glyph_audits.append({"text": txt, **check_text(txt, font)})
            preset = el.get("material", "antique_gold_foil")
            sz = int(el.get("size", 52))
            xc = int(el.get("x", W // 2))
            yc = int(el["y"])
            max_w = int(el.get("max_w", int(W * 0.86)))
            mat = g.build_material_preset(preset, (W, H), (max(0, xc - max_w // 2), max(0, yc - sz * 3), min(W, xc + max_w // 2), min(H, yc + sz * 3)))
            layer = g.render_multiline_block(
                (W, H), txt, font, sz, (xc, yc), max_w, mat,
                line_spacing=float(el.get("line_spacing", 1.48)),
                align=el.get("align", "center"),
                bevel_radius=float(el.get("bevel", 2.0)),
                specular_strength=float(el.get("specular", 0.25)),
                shadow_alpha=int(el.get("shadow_alpha", 95)),
            )
            canvas = Image.alpha_composite(canvas, layer)
        elif kind == "curved_text":
            font = resolve_font(el.get("font", "mirza"))
            used_fonts[os.path.basename(font)] = font
            txt = _prep_text(el["text"], spec_norm, el)
            glyph_audits.append({"text": txt, **check_text(txt, font)})
            mat = g.build_material_preset(el.get("material", "antique_gold_foil"), (W, H), (0, 0, W, H))
            layer = g.render_curved_text_layer(
                (W, H), txt, font, int(el.get("size", 76)),
                tuple(el["center"]), float(el["radius"]), mat,
                arch_direction=el.get("direction", "up"),
                word_gap_px=int(el.get("word_gap", 16)),
                outline_width=float(el.get("outline_width", 1.5)),
                outline_color=tuple(el.get("outline_color", [24, 16, 10])),
                shadow_alpha=int(el.get("shadow_alpha", 95)),
            )
            canvas = Image.alpha_composite(canvas, layer)
        elif kind == "perspective_text":
            font = resolve_font(el.get("font", "mirza"))
            used_fonts[os.path.basename(font)] = font
            txt = _prep_text(el["text"], spec_norm, el)
            glyph_audits.append({"text": txt, **check_text(txt, font)})
            mat = g.build_material_preset(el.get("material", "antique_gold_foil"), (W, H), (0, 0, W, H))
            layer = g.render_perspective_text_layer(
                (W, H), txt, font, int(el.get("size", 96)),
                [tuple(p) for p in el["quad"]], mat,
                bevel_radius=float(el.get("bevel", 4.0)),
                specular_strength=float(el.get("specular", 0.55)),
                extrude_depth=int(el.get("extrude_depth", 3)),
                outline_width=float(el.get("outline_width", 1.5)),
                shadow_alpha=int(el.get("shadow_alpha", 110)),
            )
            canvas = Image.alpha_composite(canvas, layer)
        elif kind == "badge":
            font = resolve_font(el.get("font", "scheh"))
            used_fonts[os.path.basename(font)] = font
            txt = _prep_text(el["text"], spec_norm, el)
            glyph_audits.append({"text": txt, **check_text(txt, font)})
            layer = g.render_badge_text_layer(
                (W, H), txt, font, int(el.get("size", 40)),
                (int(el.get("x", W // 2)), int(el["y"])),
                bg_color=tuple(el.get("bg", [20, 40, 74, 235])),
                border_color=tuple(el.get("border", [232, 194, 102, 255])),
                border_width=int(el.get("border_w", 3)),
                text_color=tuple(el.get("color", [255, 255, 255])),
                pad_x=int(el.get("pad_x", 32)),
                pad_y=int(el.get("pad_y", 16)),
                radius=int(el.get("radius", 24)),
            )
            canvas = Image.alpha_composite(canvas, layer)
        elif kind in ("hollow_text", "neon_text"):
            font = resolve_font(el.get("font", "mirza"))
            used_fonts[os.path.basename(font)] = font
            txt = _prep_text(el["text"], spec_norm, el)
            glyph_audits.append({"text": txt, **check_text(txt, font)})
            is_hollow = (kind == "hollow_text")
            preset = el.get("material", "neon_cyan" if not is_hollow else "metallic_silver")
            mat = g.build_material_preset(preset, (W, H), (0, 0, W, H))
            layer = g.render_v05_native_style_layer(
                (W, H),
                [(int(el.get("x", W // 2)), int(el["y"]), txt, font, int(el.get("size", 110)), "mm")],
                mat,
                hollow=is_hollow,
                hollow_fill=tuple(el.get("hollow_fill", [255, 255, 255])),
                outline_width=float(el.get("outline_width", 3.2 if is_hollow else 1.0)),
                outline_color=tuple(el.get("outline_color", [18, 22, 32])),
                glow_radius=float(el.get("glow_radius", 0.0 if is_hollow else 14.0)),
                glow_color=tuple(el.get("glow_color", [70, 235, 255])),
                glow_alpha=int(el.get("glow_alpha", 0 if is_hollow else 190)),
                shadow_alpha=int(el.get("shadow_alpha", 0 if is_hollow else 100)),
            )
            canvas = Image.alpha_composite(canvas, layer)
        elif kind == "bilingual_pair":
            sd_font = resolve_font(el.get("font_sd", "mirza"))
            used_fonts[os.path.basename(sd_font)] = sd_font
            sd_txt = _prep_text(el["text_sd"], spec_norm, el)
            en_txt = el["text_en"]
            glyph_audits.append({"text": sd_txt, **check_text(sd_txt, sd_font)})
            yc = int(el["y"])
            xc = int(el.get("x", W // 2))
            sd_sz = g.fit_text_to_box(sd_txt, sd_font, int(el.get("max_w", int(W * 0.88))), int(el.get("max_h_sd", 100)), max_size=int(el.get("cap_sd", 82)))
            en_font = resolve_font(el.get("font_en","scheh"))
            gate.coverage(Path(en_font).name,en_txt)
            used_fonts[Path(en_font).name]=en_font
            en_sz = int(el.get("size_en", max(24, int(sd_sz * 0.56))))
            gap = int(el.get("gap", int((sd_sz + en_sz) * 0.56) + 12))
            canvas = g.draw_bold_standout_text(canvas, (xc, yc - gap // 2), sd_txt, sd_font, sd_sz, fill=tuple(el.get("fill_sd", [255, 252, 244, 255])), bold_boost_px=0.0, shadow_alpha=120, anchor="mm")
            from PIL import ImageDraw
            dr = ImageDraw.Draw(canvas)
            ef = g._load_font(en_font, en_sz)
            dr.text((xc, yc + gap // 2), en_txt, font=ef, fill=tuple(el.get("fill_en", [228, 198, 128, 255])), anchor="mm")

        else: raise ValueError("Unknown element "+str(kind))
    if mode == "sticker":
        canvas = g.add_die_cut_sticker_contour(
            canvas,
            contour_px=int(spec.get("contour_px", 14)),
            contour_color=tuple(spec.get("contour_color", [252, 252, 250])),
            contact_shadow_alpha=int(spec.get("contact_shadow_alpha", 45)),
        )

    render_s = time.perf_counter() - t_render

    if mode=="repair":
        from PIL import ImageChops
        diff=ImageChops.difference(canvas.convert("RGB"),orig_img)
        for x,y,u,v in boxes:
            if not (0<=x<u<=W and 0<=y<v<=H): raise ValueError("Invalid repair bounds")
            diff.paste((0,0,0),(x,y,u,v))
        if diff.getbbox(): raise ValueError("Repair changed pixels outside approved regions")
    t_export = time.perf_counter()
    out_path = spec["out"]
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    if mode == "sticker":
        canvas.save(out_path, "PNG", compress_level=1)
    else:
        g.save_fast_png(canvas.convert("RGB"), out_path, compress_level=1)
    export_s = time.perf_counter() - t_export

    audit_ok = all(a["ok"] for a in glyph_audits) if glyph_audits else True
    return {
        "engine_id": ENGINE_ID,
        "mode": mode,
        "status": info["status"],
        "out": out_path,
        "size": [W, H],
        "normalize_copy_default": spec_norm,
        "font_tier": info["tier"],
        "verified_original_count": info["verified_original_count"],
        "missing_original": info["missing_original"],
        "rejected_original": info["rejected_original"],
        "fonts_used": used_fonts,
        "bold_boost_log": boost_log,
        "glyph_audit_ok": audit_ok,
        "glyph_audit_warnings": [a for a in glyph_audits if not a["ok"]],
        "fallback_used": info["fallback_used"],
        "fallback_disclosed": info["fallback_disclosed"],
        "disclosure": info["disclosure"],
        "stage_timings": {
            **font_timings,
            "plate_load_upscale_s": round(plate_s, 4),
            "layout_and_render_s": round(render_s, 4),
            "export_s": round(export_s, 4),
            "total_python_s": round(time.perf_counter() - t_total, 4),
            "end_to_end_user_wait": "unmeasured (Python subprocess only)",
        },
        "elapsed_s": round(time.perf_counter() - t_total, 3),
    }, 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 -B compose_poster.py <spec.json> [--font-dir DIR] [--dry-run]", file=sys.stderr)
        sys.exit(1)
    args = sys.argv[2:]

    dry = "--dry-run" in args
    fdirs = []
    for i, a in enumerate(args):
        if a == "--font-dir" and i + 1 < len(args):
            fdirs.append(args[i + 1])
    with open(sys.argv[1], "r", encoding="utf-8") as f:
        result, code = compose(json.load(f), font_dirs=fdirs or None, dry_run=dry)
    print(json.dumps(result, ensure_ascii=False))
    sys.exit(code)
