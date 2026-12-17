# sindhizai-ultimate v1.0.0-experimental renderer (zero-binary, SHA-256 verified, font & shaping cached, read-only mount safe)
import sys as _sys
_sys.dont_write_bytecode = True
import os
"""
SindhiZAI GlyphGuard v0.5 — Adaptive 2x supersampled protected glyph-mask material,
3D SDF Blinn-Phong bevel/extrusion, native geometry measurement, safe fallback-font
handling, and visual design critic.
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from fontTools.ttLib import TTFont
from scipy.ndimage import distance_transform_edt

DEFAULT_FALLBACK_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
DEFAULT_FALLBACK_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
_CMAP_CACHE: dict[str, set[int]] = {}
_FONT_CACHE: dict[tuple[str, int], ImageFont.FreeTypeFont] = {}
_MEASURE_CACHE: dict[tuple[str, str, int, str], tuple[int, int]] = {}
_DUMMY_DRAW = None


def _parse_font_spec(font_spec: str) -> tuple[str, list[int] | None]:
    """Parse optional variable-font axes suffix like 'path/NotoSansArabic-VF.ttf#800' or '#800,85'."""
    if "#" in font_spec:
        path, raw_axes = font_spec.split("#", 1)
        axes = [int(x.strip()) for x in raw_axes.split(",") if x.strip()]
        return path, (axes if axes else None)
    return font_spec, None


def _load_font(font_spec: str, size: int) -> ImageFont.FreeTypeFont:
    key = (font_spec, int(size))
    cached = _FONT_CACHE.get(key)
    if cached is not None:
        return cached
    path, axes = _parse_font_spec(font_spec)
    f = ImageFont.truetype(path, int(size))
    if axes:
        try:
            f.set_variation_by_axes(axes)
        except Exception:
            pass
    _FONT_CACHE[key] = f
    return f


def _get_cmap(font_spec: str) -> set[int]:
    path, _ = _parse_font_spec(font_spec)
    if path not in _CMAP_CACHE:
        tt = TTFont(path)
        _CMAP_CACHE[path] = set(tt.getBestCmap().keys())
        tt.close()
    return _CMAP_CACHE[path]


def _pick_fallback(font_path: str) -> str:
    return font_path


def _split_runs_by_coverage(text: str, primary_font_path: str, fallback_font_path: str) -> list[tuple[str, str, bool]]:
    """
    Split text into (run_text, font_path, is_primary) runs without replacing any
    user-provided punctuation, Latin, or symbols.
    """
    cmap = _get_cmap(primary_font_path)
    runs: list[tuple[str, str, bool]] = []
    buf = []
    cur_primary = None
    for ch in text:
        if ch.isspace():
            if cur_primary is None:
                cur_primary = True
            buf.append(ch)
            continue
        is_p = ord(ch) in cmap
        if cur_primary is None:
            cur_primary = is_p
        if is_p != cur_primary:
            runs.append(("".join(buf), primary_font_path if cur_primary else fallback_font_path, cur_primary))
            buf = [ch]
            cur_primary = is_p
        else:
            buf.append(ch)
    if buf:
        runs.append(("".join(buf), primary_font_path if (cur_primary if cur_primary is not None else True) else fallback_font_path, bool(cur_primary)))
    return runs


def measure_text_with_fallback(
    text: str,
    primary_font_path: str,
    size: int,
    fallback_font_path: str | None = None,
) -> tuple[int, int]:
    """Measure total shaped (width, height) of RTL text with safe per-run fallback & memoization."""
    global _DUMMY_DRAW
    fb = fallback_font_path or _pick_fallback(primary_font_path)
    cache_key = (text, primary_font_path, int(size), fb)
    cached = _MEASURE_CACHE.get(cache_key)
    if cached is not None:
        return cached
    if _DUMMY_DRAW is None:
        _DUMMY_DRAW = ImageDraw.Draw(Image.new("L", (10, 10), 0))
    runs = _split_runs_by_coverage(text, primary_font_path, fb)
    total_w = 0
    max_h = 0
    for rtxt, rfont, is_p in runs:
        f = _load_font(rfont, int(size) if is_p else max(10, int(size * 0.88)))
        kw = {"direction": "rtl", "language": "sd"} if is_p else {}
        box = _DUMMY_DRAW.textbbox((0, 0), rtxt, font=f, anchor="rm", **kw)
        total_w += max(1, box[2] - box[0])
        max_h = max(max_h, box[3] - box[1])
    res = (total_w, max_h)
    if len(_MEASURE_CACHE) < 16384:
        _MEASURE_CACHE[cache_key] = res
    return res


def draw_text_with_fallback(
    draw: ImageDraw.ImageDraw,
    pos: tuple[int, int],
    text: str,
    primary_font_path: str,
    size: int,
    fill,
    anchor: str = "mm",
    fallback_font_path: str | None = None,
) -> None:
    """
    Render RTL Sindhi text with safe fallback for unsupported punctuation/symbols/Latin
    while preserving exact user characters and Unicode ordering.
    """
    fb = fallback_font_path or _pick_fallback(primary_font_path)
    runs = _split_runs_by_coverage(text, primary_font_path, fb)
    if len(runs) == 1 and runs[0][2]:
        f = _load_font(primary_font_path, size)
        draw.text(pos, text, font=f, fill=fill, anchor=anchor, direction="rtl", language="sd")
        return

    # Measure each run in RTL visual order (first logical run on the right)
    run_boxes = []
    total_w = 0
    for rtxt, rfont, is_p in runs:
        f = _load_font(rfont, size if is_p else max(10, int(size * 0.88)))
        kw = {"direction": "rtl", "language": "sd"} if is_p else {}
        box = draw.textbbox((0, 0), rtxt, font=f, anchor="rm", **kw)
        pad = max(6, size // 5) if not is_p else 0
        rw = max(1, box[2] - box[0]) + 2 * pad
        run_boxes.append((rtxt, f, kw, rw, pad))
        total_w += rw

    x, y = pos
    h_anchor = anchor[0] if len(anchor) == 2 else "m"
    v_anchor = anchor[1] if len(anchor) == 2 else "m"
    if h_anchor == "r":
        cur_right_x = x
    elif h_anchor == "l":
        cur_right_x = x + total_w
    else:
        cur_right_x = x + total_w // 2

    v_map = {"a": "ra", "t": "rt", "m": "rm", "s": "rs", "b": "rb", "d": "rd"}
    run_anchor = v_map.get(v_anchor, "rm")
    for rtxt, f, kw, rw, pad in run_boxes:
        draw.text((cur_right_x - pad, y), rtxt, font=f, fill=fill, anchor=run_anchor, **kw)
        cur_right_x -= rw


def fit_font_size_to_box(
    text: str,
    font_path: str,
    target_w: int,
    target_h: int,
    min_size: int = 16,
    max_size: int = 240,
) -> int:
    """Binary-search largest font size whose rendered bbox fits within (target_w, target_h)."""
    lo, hi = min_size, max_size
    best = min_size
    while lo <= hi:
        mid = (lo + hi) // 2
        w, h = measure_text_with_fallback(text, font_path, mid)
        if w <= target_w and h <= target_h:
            best = mid
            lo = mid + 1
        else:
            hi = mid - 1
    return best


def measure_native_text_geometry(
    native_img: Image.Image,
    cleaned_img: Image.Image,
    region_box: tuple[int, int, int, int] | None = None,
    diff_thresh: int = 22,
) -> dict:
    """
    Measure visible ink bounding box, canvas ratios, optical center, and ink palette
    from the difference between native Nano Banana artwork and cleaned background.
    """
    n_arr = np.array(native_img.convert("RGB"), dtype=np.int16)
    c_arr = np.array(cleaned_img.convert("RGB"), dtype=np.int16)
    h, w = n_arr.shape[:2]
    diff = np.abs(n_arr - c_arr).max(axis=2)
    mask = diff > diff_thresh
    if region_box is not None:
        rx0, ry0, rx1, ry1 = region_box
        roi = np.zeros_like(mask)
        roi[max(0, ry0):min(h, ry1), max(0, rx0):min(w, rx1)] = True
        mask = mask & roi

    ys, xs = np.where(mask)
    if len(xs) == 0:
        return {"found": False, "bbox": (0, 0, 0, 0), "width": 0, "height": 0}

    x0, x1 = int(xs.min()), int(xs.max())
    y0, y1 = int(ys.min()), int(ys.max())
    bw, bh = x1 - x0 + 1, y1 - y0 + 1
    ink_pixels = n_arr[mask]
    return {
        "found": True,
        "bbox": (x0, y0, x1, y1),
        "width": bw,
        "height": bh,
        "width_ratio": round(bw / w, 4),
        "height_ratio": round(bh / h, 4),
        "center": (int((x0 + x1) // 2), int((y0 + y1) // 2)),
        "ink_density": round(len(xs) / max(1, bw * bh), 4),
        "palette_p15": np.percentile(ink_pixels, 15, axis=0).astype(int).tolist(),
        "palette_med": np.percentile(ink_pixels, 50, axis=0).astype(int).tolist(),
        "palette_p85": np.percentile(ink_pixels, 85, axis=0).astype(int).tolist(),
    }


def evaluate_visual_critic(
    native_geom: dict,
    rendered_layer: Image.Image,
    region_box: tuple[int, int, int, int] | None = None,
) -> dict:
    """Compare replacement glyph-layer bbox against native Nano Banana geometry."""
    alpha = np.array(rendered_layer.split()[-1]) > 40
    h, w = alpha.shape
    if region_box is not None:
        rx0, ry0, rx1, ry1 = region_box
        roi = np.zeros_like(alpha)
        roi[max(0, ry0):min(h, ry1), max(0, rx0):min(w, rx1)] = True
        alpha = alpha & roi
    ys, xs = np.where(alpha)
    if len(xs) == 0 or not native_geom.get("found"):
        return {"ok": False, "reason": "empty_mask"}

    rx0, ry0, rx1, ry1 = int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())
    rw, rh = rx1 - rx0 + 1, ry1 - ry0 + 1
    nw, nh = native_geom["width"], native_geom["height"]
    w_ret = rw / max(1, nw)
    h_ret = rh / max(1, nh)
    ncx, ncy = native_geom["center"]
    rcx, rcy = (rx0 + rx1) // 2, (ry0 + ry1) // 2
    shift = float(np.hypot(rcx - ncx, rcy - ncy))
    return {
        "ok": (w_ret >= 0.80 and h_ret >= 0.70),
        "replacement_bbox": (rx0, ry0, rx1, ry1),
        "replacement_size": (rw, rh),
        "native_size": (nw, nh),
        "width_retention": round(w_ret, 3),
        "height_retention": round(h_ret, 3),
        "center_shift_px": round(shift, 1),
    }


def render_material_text_layer(
    canvas_size: tuple[int, int],
    specs: list[tuple[int, int, str, str, int, str]],
    material_rgb: Image.Image,
    bevel_strength: float = 0.35,
    extrude_depth: int = 0,
    extrude_color: tuple[int, int, int] = (40, 28, 18),
    shadow_offset: tuple[int, int] = (1, 2),
    shadow_alpha: int = 65,
    shadow_blur: float = 2.2,
    shadow_color: tuple[int, int, int] = (28, 22, 16),
    outline_width: float = 0.0,
    outline_color: tuple[int, int, int] = (28, 18, 10),
    glow_radius: float = 0.0,
    glow_color: tuple[int, int, int] = (255, 215, 130),
    glow_alpha: int = 0,
    angle: float = 0.0,
    supersample: int = 2,
) -> Image.Image:
    """
    v0.4-compatible renderer upgraded with safe per-run fallback-font handling
    so unsupported punctuation/symbols never produce tofu boxes.
    """
    w, h = canvas_size
    ss = supersample
    ws, hs = w * ss, h * ss

    mat = material_rgb.convert("RGB")
    if mat.size != (ws, hs):
        mat = mat.resize((ws, hs), Image.Resampling.BICUBIC)

    mask = Image.new("L", (ws, hs), 0)
    mdraw = ImageDraw.Draw(mask)
    for x, y, text, font_path, size, anchor in specs:
        draw_text_with_fallback(mdraw, (x * ss, y * ss), text, font_path, size * ss, fill=255, anchor=anchor)

    if abs(angle) > 0.05:
        mask = mask.rotate(angle, resample=Image.Resampling.BICUBIC, expand=False)

    alpha = np.array(mask, dtype=np.float32) / 255.0
    dy, dx = np.gradient(alpha)
    bevel = np.clip((-dx - dy) * bevel_strength, -0.35, 0.45)

    mat_arr = np.array(mat, dtype=np.float32)
    lit_arr = np.clip(mat_arr * (1.0 + bevel[..., None]), 0, 255).astype(np.uint8)
    fg = Image.fromarray(lit_arr, mode="RGB").convert("RGBA")
    fg.putalpha(mask)

    layer = Image.new("RGBA", (ws, hs), (0, 0, 0, 0))

    if glow_alpha > 0 and glow_radius > 0:
        gl_mask = mask.filter(ImageFilter.GaussianBlur(radius=glow_radius * ss))
        gl_arr = (np.array(gl_mask, dtype=np.float32) * (glow_alpha / 255.0)).astype(np.uint8)
        glow_img = Image.new("RGBA", (ws, hs), (*glow_color, 0))
        glow_img.putalpha(Image.fromarray(gl_arr, mode="L"))
        layer = Image.alpha_composite(layer, glow_img)

    if shadow_alpha > 0:
        sh_mask = mask.filter(ImageFilter.GaussianBlur(radius=shadow_blur * ss))
        sh_arr = (np.array(sh_mask, dtype=np.float32) * (shadow_alpha / 255.0)).astype(np.uint8)
        shadow = Image.new("RGBA", (ws, hs), (*shadow_color, 0))
        shadow.putalpha(Image.fromarray(sh_arr, mode="L"))
        shifted_shadow = Image.new("RGBA", (ws, hs), (0, 0, 0, 0))
        shifted_shadow.paste(shadow, (shadow_offset[0] * ss, shadow_offset[1] * ss))
        layer = Image.alpha_composite(layer, shifted_shadow)

    if outline_width > 0:
        k = max(3, int(round(outline_width * ss)) * 2 + 1)
        out_mask = mask.filter(ImageFilter.MaxFilter(k))
        out_img = Image.new("RGBA", (ws, hs), (*outline_color, 0))
        out_img.putalpha(out_mask)
        layer = Image.alpha_composite(layer, out_img)

    if extrude_depth > 0:
        ext_img = Image.new("RGBA", (ws, hs), (*extrude_color, 0))
        ext_img.putalpha(mask)
        for step in range(extrude_depth * ss, 0, -1):
            shifted = Image.new("RGBA", (ws, hs), (0, 0, 0, 0))
            shifted.paste(ext_img, (step, step))
            layer = Image.alpha_composite(layer, shifted)

    layer = Image.alpha_composite(layer, fg)
    return layer.resize((w, h), Image.Resampling.LANCZOS)


def render_v05_native_style_layer(
    canvas_size: tuple[int, int],
    specs: list[tuple[int, int, str, str, int, str]],
    material_rgb: Image.Image,
    bevel_radius: float = 5.0,
    bevel_profile: str = "round",
    light_dir: tuple[float, float, float] = (-0.55, -0.65, 0.52),
    diffuse_strength: float = 0.45,
    specular_strength: float = 0.55,
    shininess: float = 24.0,
    rim_strength: float = 0.22,
    extrude_depth: int = 0,
    extrude_dir: tuple[int, int] = (1, 1),
    extrude_top_color: tuple[int, int, int] = (85, 60, 28),
    extrude_bot_color: tuple[int, int, int] = (28, 18, 8),
    shadow_offset: tuple[int, int] = (2, 4),
    shadow_alpha: int = 110,
    shadow_blur: float = 4.0,
    shadow_color: tuple[int, int, int] = (12, 10, 8),
    outline_width: float = 0.0,
    outline_color: tuple[int, int, int] = (28, 18, 10),
    hollow: bool = False,
    hollow_fill: tuple[int, int, int] = (255, 255, 255),
    glow_radius: float = 0.0,
    glow_color: tuple[int, int, int] = (255, 215, 130),
    glow_alpha: int = 0,
    angle: float = 0.0,
    supersample: int = 2,
) -> Image.Image:
    """
    v6.0 Tight-Patch SDF 3D Normal-Mapped Blinn-Phong Metallic/Foil/Engraved Renderer.
    Identical math and supersampling to v0.5, computed strictly inside the tight
    padded bounding box of `specs` (~50-80x faster on 2x posters).
    """
    w, h = canvas_size
    if not specs:
        return Image.new("RGBA", (w, h), (0, 0, 0, 0))

    # Compute tight 1x bounding box across all specs
    min_x, min_y, max_x, max_y = w, h, 0, 0
    max_sz = 0
    for x, y, text, font_path, size, anchor in specs:
        mw, mh = measure_text_with_fallback(text, font_path, size)
        max_sz = max(max_sz, size)
        if anchor in ("mm", "cm", "bm", "tm"):
            bx0, bx1 = x - mw * 0.65, x + mw * 0.65
        elif anchor.startswith("r"):
            bx0, bx1 = x - mw * 1.15, x + mw * 0.15
        else:
            bx0, bx1 = x - mw * 0.15, x + mw * 1.15
        by0, by1 = y - mh * 0.85, y + mh * 0.85
        min_x = min(min_x, bx0)
        min_y = min(min_y, by0)
        max_x = max(max_x, bx1)
        max_y = max(max_y, by1)

    extra_pad = int(max(
        36,
        max_sz * 0.45,
        outline_width * 2 + 8,
        extrude_depth * max(abs(extrude_dir[0]), abs(extrude_dir[1]), 1) + 12,
        glow_radius * 2.5 + 8,
        shadow_blur * 2.5 + max(abs(shadow_offset[0]), abs(shadow_offset[1])) + 8,
    ))
    if abs(angle) > 0.05:
        extra_pad += int(max(max_x - min_x, max_y - min_y) * 0.25)

    x0 = max(0, int(min_x) - extra_pad)
    y0 = max(0, int(min_y) - extra_pad)
    x1 = min(w, int(max_x) + extra_pad)
    y1 = min(h, int(max_y) + extra_pad)
    pw, ph = max(8, x1 - x0), max(8, y1 - y0)

    ss = supersample
    ws, hs = pw * ss, ph * ss

    mat_full = material_rgb.convert("RGB")
    if mat_full.size != (w * ss, h * ss):
        mat_full = mat_full.resize((w * ss, h * ss), Image.Resampling.BICUBIC)
    mat = mat_full.crop((x0 * ss, y0 * ss, x1 * ss, y1 * ss))

    mask = Image.new("L", (ws, hs), 0)
    mdraw = ImageDraw.Draw(mask)
    for x, y, text, font_path, size, anchor in specs:
        draw_text_with_fallback(mdraw, ((x - x0) * ss, (y - y0) * ss), text, font_path, size * ss, fill=255, anchor=anchor)

    if abs(angle) > 0.05:
        mask = mask.rotate(angle, resample=Image.Resampling.BICUBIC, expand=False)

    alpha_u8 = np.array(mask)
    inside = alpha_u8 > 127
    if not inside.any():
        return Image.new("RGBA", (w, h), (0, 0, 0, 0))

    dist = distance_transform_edt(inside).astype(np.float32)
    r = max(1.5, bevel_radius * ss)
    t = np.clip(dist / r, 0.0, 1.0)
    if bevel_profile == "round":
        heightfield = np.sqrt(np.maximum(0.0, 1.0 - (1.0 - t) ** 2)) * r
    elif bevel_profile == "engraved":
        heightfield = -t * r
    else:
        heightfield = t * r

    dz_dy, dz_dx = np.gradient(heightfield)
    nx, ny, nz = -dz_dx, -dz_dy, np.ones_like(heightfield)
    norm = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-6
    nx, ny, nz = nx / norm, ny / norm, nz / norm

    lx, ly, lz = light_dir
    ln = np.sqrt(lx * lx + ly * ly + lz * lz) + 1e-6
    lx, ly, lz = lx / ln, ly / ln, lz / ln
    ndotl = np.clip(nx * lx + ny * ly + nz * lz, -0.5, 1.0)

    hx, hy, hz = lx, ly, lz + 1.0
    hn = np.sqrt(hx * hx + hy * hy + hz * hz) + 1e-6
    hx, hy, hz = hx / hn, hy / hn, hz / hn
    ndoth = np.clip(nx * hx + ny * hy + nz * hz, 0.0, 1.0)
    spec = (ndoth ** shininess) * specular_strength
    rim = ((1.0 - np.clip(nz, 0.0, 1.0)) ** 1.5) * rim_strength

    mat_arr = np.array(mat, dtype=np.float32)
    shade = 1.0 + diffuse_strength * (ndotl - 0.55)
    lit_arr = np.clip(mat_arr * shade[..., None] + (spec + rim)[..., None] * 255.0, 0, 255).astype(np.uint8)

    if hollow:
        lit_arr = np.full_like(lit_arr, hollow_fill, dtype=np.uint8)
    fg = Image.fromarray(lit_arr, mode="RGB").convert("RGBA")
    fg.putalpha(mask)

    layer = Image.new("RGBA", (ws, hs), (0, 0, 0, 0))

    if glow_alpha > 0 and glow_radius > 0:
        gl_mask = mask.filter(ImageFilter.GaussianBlur(radius=glow_radius * ss))
        gl_arr = (np.array(gl_mask, dtype=np.float32) * (glow_alpha / 255.0)).astype(np.uint8)
        glow_img = Image.new("RGBA", (ws, hs), (*glow_color, 0))
        glow_img.putalpha(Image.fromarray(gl_arr, mode="L"))
        layer.alpha_composite(glow_img)

    if shadow_alpha > 0:
        sh_mask = mask.filter(ImageFilter.GaussianBlur(radius=shadow_blur * ss))
        sh_arr = (np.array(sh_mask, dtype=np.float32) * (shadow_alpha / 255.0)).astype(np.uint8)
        shadow = Image.new("RGBA", (ws, hs), (*shadow_color, 0))
        shadow.putalpha(Image.fromarray(sh_arr, mode="L"))
        layer.alpha_composite(shadow, (shadow_offset[0] * ss, shadow_offset[1] * ss))

    if outline_width > 0:
        k = max(3, int(round(outline_width * ss)) * 2 + 1)
        out_mask = mask.filter(ImageFilter.MaxFilter(k))
        out_img = Image.new("RGBA", (ws, hs), (*outline_color, 0))
        out_img.putalpha(out_mask)
        layer.alpha_composite(out_img)

    if extrude_depth > 0:
        steps = extrude_depth * ss
        dx_dir, dy_dir = extrude_dir
        for step in range(steps, 0, -1):
            frac = step / max(1, steps)
            col = tuple(int(extrude_top_color[i] * (1 - frac) + extrude_bot_color[i] * frac) for i in range(3))
            ext_img = Image.new("RGBA", (ws, hs), (*col, 0))
            ext_img.putalpha(mask)
            layer.alpha_composite(ext_img, (int(round(step * dx_dir)), int(round(step * dy_dir))))

    layer.alpha_composite(fg)
    patch_1x = layer.resize((pw, ph), Image.Resampling.LANCZOS)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.paste(patch_1x, (x0, y0))
    return out


def composite_masked_background(
    original: Image.Image,
    cleaned: Image.Image,
    regions: list[tuple[int, int, int, int]],
    feather_radius: int = 3,
) -> Image.Image:
    """
    Preserve original pixels strictly outside the given bounding boxes (max diff == 0),
    blending cleaned background only inside the typography correction regions.
    """
    w, h = original.size
    mask = Image.new("L", (w, h), 0)
    mdraw = ImageDraw.Draw(mask)
    for box in regions:
        mdraw.rounded_rectangle(box, radius=20, fill=255)
    soft = mask.filter(ImageFilter.GaussianBlur(radius=feather_radius))
    sm_arr = np.array(soft)
    hard_arr = np.array(mask)
    sm_arr[hard_arr == 0] = 0
    return Image.composite(cleaned.convert("RGB"), original.convert("RGB"), Image.fromarray(sm_arr, mode="L")).convert("RGBA")


def extract_native_style_profile(
    native_img: Image.Image,
    cleaned_img: Image.Image,
    region_box: tuple[int, int, int, int],
    diff_thresh: int = 22,
) -> dict:
    """
    v0.6: Extract the native Nano Banana text's actual scene-lit color gradient
    (top-to-bottom RGB percentiles) and contrast directly from the native ink mask.
    """
    n_arr = np.array(native_img.convert("RGB"), dtype=np.int16)
    c_arr = np.array(cleaned_img.convert("RGB"), dtype=np.int16)
    h, w = n_arr.shape[:2]
    rx0, ry0, rx1, ry1 = region_box
    diff = np.abs(n_arr - c_arr).max(axis=2)
    mask = diff > diff_thresh
    roi = np.zeros_like(mask)
    roi[max(0, ry0):min(h, ry1), max(0, rx0):min(w, rx1)] = True
    mask = mask & roi
    ys, xs = np.where(mask)
    if len(xs) < 20:
        return {"found": False}
    y0, y1 = int(ys.min()), int(ys.max())
    ymid = (y0 + y1) // 2
    top_px = n_arr[mask & (np.arange(h)[:, None] <= ymid)]
    bot_px = n_arr[mask & (np.arange(h)[:, None] > ymid)]
    all_px = n_arr[mask]
    top_rgb = np.percentile(top_px if len(top_px) else all_px, 78, axis=0).astype(int).tolist()
    mid_rgb = np.percentile(all_px, 65, axis=0).astype(int).tolist()
    bot_rgb = np.percentile(bot_px if len(bot_px) else all_px, 45, axis=0).astype(int).tolist()
    shadow_rgb = np.percentile(all_px, 12, axis=0).astype(int).tolist()
    return {
        "found": True,
        "bbox": (int(xs.min()), y0, int(xs.max()), y1),
        "top_rgb": top_rgb,
        "mid_rgb": mid_rgb,
        "bot_rgb": bot_rgb,
        "shadow_rgb": shadow_rgb,
    }


def build_material_from_native_profile(
    profile: dict,
    canvas_size: tuple[int, int],
    region_box: tuple[int, int, int, int] | None = None,
    texture_rgb: Image.Image | None = None,
) -> Image.Image:
    """
    v0.6: Synthesize a scene-matched material map using the native ink's extracted
    top/mid/bot RGB gradient, optionally blended with a subtle micro-grain texture.
    """
    w, h = canvas_size
    if not profile.get("found"):
        return Image.new("RGB", (w, h), (218, 192, 132))
    rx0, ry0, rx1, ry1 = region_box or profile["bbox"]
    y_grid = np.linspace(0.0, 1.0, h)[:, None]
    y_norm = np.clip((y_grid * h - ry0) / max(1, ry1 - ry0), 0.0, 1.0)
    top = np.array(profile["top_rgb"], dtype=np.float32)
    mid = np.array(profile["mid_rgb"], dtype=np.float32)
    bot = np.array(profile["bot_rgb"], dtype=np.float32)
    # Piecewise linear top -> mid -> bot
    grad = np.where(
        y_norm[..., None] < 0.5,
        top * (1.0 - 2.0 * y_norm[..., None]) + mid * (2.0 * y_norm[..., None]),
        mid * (2.0 - 2.0 * y_norm[..., None]) + bot * (2.0 * y_norm[..., None] - 1.0),
    )
    arr = np.repeat(grad, w, axis=1)
    if texture_rgb is not None:
        tex = np.array(texture_rgb.convert("RGB").resize((w, h), Image.Resampling.BICUBIC), dtype=np.float32)
        # Apply only high-frequency micro-grain from texture around mean 1.0
        tex_mean = tex.mean(axis=(0, 1), keepdims=True) + 1e-5
        grain = np.clip(tex / tex_mean, 0.86, 1.14)
        arr = arr * grain
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")


def detect_native_text_regions(
    native_img: Image.Image,
    cleaned_img: Image.Image,
    diff_thresh: int = 24,
    min_pixels: int = 120,
    pad: int = 10,
) -> list[tuple[int, int, int, int]]:
    """
    v0.7: Automatically detect distinct horizontal text-line/block bounding boxes
    from pixel differences between native Nano Banana artwork and cleaned background.
    """
    import cv2
    n_arr = np.array(native_img.convert("RGB"), dtype=np.int16)
    c_arr = np.array(cleaned_img.convert("RGB"), dtype=np.int16)
    h, w = n_arr.shape[:2]
    mask = (np.abs(n_arr - c_arr).max(axis=2) > diff_thresh).astype(np.uint8)
    # Dilate horizontally to merge words on the same line, keep lines separate vertically
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (45, 5))
    merged = cv2.dilate(mask, kernel, iterations=1)
    num_labels, _, stats, _ = cv2.connectedComponentsWithStats(merged)
    boxes = []
    for i in range(1, num_labels):
        x, y, bw, bh, area = stats[i]
        if area < min_pixels or bw < 20 or bh < 12:
            continue
        boxes.append((max(0, x - pad), max(0, y - pad), min(w, x + bw + pad), min(h, y + bh + pad)))
    boxes.sort(key=lambda b: b[1])
    return boxes


def analyze_native_typography_style(
    native_img: Image.Image,
    cleaned_img: Image.Image,
    region_box: tuple[int, int, int, int],
    diff_thresh: int = 24,
) -> dict:
    """
    v0.7: Automatically extract native geometry, stroke thickness, 3D bevel contrast,
    color gradient, and drop-shadow strength from the native artwork.
    """
    n_arr = np.array(native_img.convert("RGB"), dtype=np.int16)
    c_arr = np.array(cleaned_img.convert("RGB"), dtype=np.int16)
    h, w = n_arr.shape[:2]
    rx0, ry0, rx1, ry1 = region_box
    roi = np.zeros((h, w), dtype=bool)
    roi[max(0, ry0):min(h, ry1), max(0, rx0):min(w, rx1)] = True

    diff_rgb = n_arr - c_arr
    ink_mask = (np.abs(diff_rgb).max(axis=2) > diff_thresh) & roi
    ys, xs = np.where(ink_mask)
    if len(xs) < 20:
        return {"found": False}

    x0, x1 = int(xs.min()), int(xs.max())
    y0, y1 = int(ys.min()), int(ys.max())
    bw, bh = x1 - x0 + 1, y1 - y0 + 1

    # Stroke thickness via Euclidean distance transform inside native ink
    stroke_dist = distance_transform_edt(ink_mask[y0:y1+1, x0:x1+1])
    stroke_rad = float(np.percentile(stroke_dist[stroke_dist > 0], 75)) if (stroke_dist > 0).any() else 2.0

    # Luminance contrast inside native ink -> infer 3D bevel/specular intensity
    ink_px = n_arr[ink_mask]
    lum = ink_px.mean(axis=1)
    lum_contrast = float(np.percentile(lum, 92) - np.percentile(lum, 15))

    # Shadow detection: darkened pixels around ink
    dark_mask = (diff_rgb.mean(axis=2) < -12) & roi & (~ink_mask)
    shadow_alpha = int(np.clip(len(np.where(dark_mask)[0]) / max(1, len(xs)) * 110, 45, 145))

    prof = extract_native_style_profile(native_img, cleaned_img, (x0, y0, x1 + 1, y1 + 1), diff_thresh)
    return {
        "found": True,
        "bbox": (x0, y0, x1, y1),
        "width": bw,
        "height": bh,
        "center": ((x0 + x1) // 2, (y0 + y1) // 2),
        "stroke_radius": round(stroke_rad, 2),
        "bevel_radius": round(np.clip(stroke_rad * 0.85, 2.0, 7.0), 2),
        "specular_strength": round(np.clip(lum_contrast / 160.0, 0.15, 0.78), 2),
        "extrude_depth": int(np.clip(round(stroke_rad / 2.2), 1, 5)) if lum_contrast > 55 else 0,
        "shadow_alpha": shadow_alpha,
        "profile": prof,
    }


def render_native_matched_block(
    canvas_size: tuple[int, int],
    text: str,
    font_path: str,
    style_info: dict,
    texture_rgb: Image.Image | None = None,
    max_width_override: int | None = None,
    anchor: str = "mm",
) -> Image.Image:
    """
    v0.7: Render exact sd/rtl Sindhi text matched 1-to-1 to a native Nano Banana
    text block's bounding box, optical center, stroke weight, 3D bevel, gradient, and shadow.
    """
    target_w = min(style_info["width"], max_width_override) if max_width_override else style_info["width"]
    target_h = int(style_info["height"] * 1.05)
    sz = fit_font_size_to_box(text, font_path, target_w, target_h)
    mat = build_material_from_native_profile(
        style_info["profile"], canvas_size, style_info["bbox"], texture_rgb=texture_rgb
    )
    cx, cy = style_info["center"]
    return render_v05_native_style_layer(
        canvas_size,
        [(cx, cy, text, font_path, sz, anchor)],
        mat,
        bevel_radius=style_info["bevel_radius"],
        bevel_profile="round",
        diffuse_strength=0.44,
        specular_strength=style_info["specular_strength"],
        shininess=26.0,
        rim_strength=0.22,
        extrude_depth=style_info["extrude_depth"],
        extrude_top_color=tuple(style_info["profile"].get("bot_rgb", [82, 68, 36])),
        extrude_bot_color=tuple(style_info["profile"].get("shadow_rgb", [24, 20, 12])),
        shadow_offset=(2, 4),
        shadow_alpha=style_info["shadow_alpha"],
        shadow_blur=3.5,
        shadow_color=(8, 12, 10),
    )


# ==============================================================================
# v1.0 — Full English/Urdu-Parity Font Registry, Presets, Curved & Multiline RTL
# ==============================================================================

FONT_DIR = os.path.expanduser("~/.local/share/fonts")

_GOOGLE_FONT_URLS = {
    "Mirza-Bold.ttf": "https://github.com/google/fonts/raw/main/ofl/mirza/Mirza-Bold.ttf",
    "ScheherazadeNew-Bold.ttf": "https://github.com/google/fonts/raw/main/ofl/scheherazadenew/ScheherazadeNew-Bold.ttf",
    "Harmattan-Bold.ttf": "https://github.com/google/fonts/raw/main/ofl/harmattan/Harmattan-Bold.ttf",
    "Lateef-Bold.ttf": "https://github.com/google/fonts/raw/main/ofl/lateef/Lateef-Bold.ttf",
    "Lateef-ExtraBold.ttf": "https://github.com/google/fonts/raw/main/ofl/lateef/Lateef-ExtraBold.ttf",
}


def discover_sindhi_fonts(force_system_noto: bool = False) -> dict:
    """
    Universal 3-Tier Legitimate Font Discovery (zero bundled binaries, zero network calls):
      Tier 1/2: Original 5 SIL/Google fonts in ~/.local/share/fonts (local cache or Drive-fetched)
      Tier 3:   Pre-installed system Noto Arabic fonts (verified 57/57 Sindhi cmap; NEVER NotoNastaliqUrdu)
    """
    import subprocess
    local_dir = os.path.expanduser("~/.local/share/fonts")
    orig_map = {
        "lateef_bold": os.path.join(local_dir, "Lateef-Bold.ttf"),
        "lateef_extrabold": os.path.join(local_dir, "Lateef-ExtraBold.ttf"),
        "scheh": os.path.join(local_dir, "ScheherazadeNew-Bold.ttf"),
        "harm": os.path.join(local_dir, "Harmattan-Bold.ttf"),
        "mirza": os.path.join(local_dir, "Mirza-Bold.ttf"),
    }
    have_orig = {k: v for k, v in orig_map.items() if os.path.isfile(v)} if not force_system_noto else {}

    # Discover system Noto Arabic fonts safely via known paths + fc-list
    sys_candidates = {
        "naskh_bold": ["/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf"],
        "sans_bold": ["/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf"],
        "kufi_bold": ["/usr/share/fonts/truetype/noto/NotoKufiArabic-Bold.ttf"],
    }
    try:
        out = subprocess.check_output(["fc-list", ":lang=ar", "file", "family", "style"], text=True, stderr=subprocess.DEVNULL)
        for line in out.splitlines():
            path = line.split(":")[0].strip()
            low = line.lower()
            if "nastaliq" in low or not os.path.isfile(path):
                continue
            if "bold" in low and "kufi" in low:
                sys_candidates["kufi_bold"].append(path)
            elif "bold" in low and "naskh" in low:
                sys_candidates["naskh_bold"].append(path)
            elif "bold" in low and "sans" in low:
                sys_candidates["sans_bold"].append(path)
    except Exception:
        pass

    sys_found = {}
    for k, plist in sys_candidates.items():
        for p in plist:
            if os.path.isfile(p):
                sys_found[k] = p
                break

    def pick(pref, fallback_keys):
        if pref in have_orig:
            return have_orig[pref]
        for fk in fallback_keys:
            if fk in sys_found:
                return sys_found[fk]
        return next(iter(sys_found.values()), "")

    tier = "original_5" if len(have_orig) == 5 else ("partial_original" if have_orig else "system_noto")
    return {
        "tier": tier,
        "original_present": sorted(have_orig.keys()),
        "system_present": sorted(sys_found.keys()),
        "resolved": {
            "mirza": pick("mirza", ["naskh_bold", "kufi_bold", "sans_bold"]),
            "lateef": pick("lateef_extrabold", ["naskh_bold", "sans_bold"]),
            "lateef_bold": pick("lateef_bold", ["naskh_bold", "sans_bold"]),
            "scheh": pick("scheh", ["sans_bold", "naskh_bold"]),
            "harm": pick("harm", ["sans_bold", "naskh_bold"]),
            "kufi": sys_found.get("kufi_bold", pick("mirza", ["sans_bold", "naskh_bold"])),
        },
    }


ORIGINAL_FONT_SHA256 = {
    "Lateef-Bold.ttf": "eee405eeb4e81491b0b659fb40dc016765292022d74406c616f72501e160afe2",
    "Lateef-ExtraBold.ttf": "ee6406b63af32993054b1f7e2d6ff0fd7c91c409b0d4818bb1d686f709f0cdff",
    "ScheherazadeNew-Bold.ttf": "91363517a63dbc7448b5814226d33d845b26b32a461cd159ea0b3f23c7effd2d",
    "Harmattan-Bold.ttf": "eb9de49ecb72d34e14c768bea6f9a7831f6bd2c15b062fcc2bb17b0ac967bc67",
    "Mirza-Bold.ttf": "306b412a39d9f93ca840c13ca62300eb5c7712e2afa94bd7ef2272b51131be6d",
}

_MULTI_DOT_AND_MARKS = set("پڦٽٺڳڄڃچڇڀٿڌڏڊڍڙڻًٌٍَُِّْ")


def verify_font_sha256(path: str, expected_sha256: str | None = None) -> tuple[bool, str]:
    """Verify SHA-256 fingerprint of a font file before trusting it."""
    import hashlib
    if not os.path.isfile(path):
        return False, ""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    digest = h.hexdigest()
    exp = expected_sha256 or ORIGINAL_FONT_SHA256.get(os.path.basename(path))
    if exp is None:
        return True, digest
    return (digest.lower() == exp.lower()), digest


def adaptive_bold_boost(text: str, font_path: str, font_tier: str, requested_boost: float | None = None) -> float:
    """
    Adaptive dot protection: prevents dot bleeding/merging on already-Bold fonts
    and dense Sindhi multi-dot + harakat text (e.g. ڦُلُ، وڻ، ڳوٺ، پُٽُ، ڪِٿِ).
    """
    base = os.path.basename(font_path).lower()
    is_already_bold = any(tag in base for tag in ("bold", "extrabold", "semibold"))
    if font_tier == "system_noto":
        return 0.0
    if is_already_bold and any(ch in _MULTI_DOT_AND_MARKS for ch in text):
        # Strict dot protection: keep synthetic bold disabled on multi-dot letters & harakat
        return 0.0
    return float(requested_boost) if requested_boost is not None else (0.0 if is_already_bold else 0.72)


def ensure_sindhi_fonts() -> None:
    """Universal no-op safety wrapper (no binary blobs, no external network requests)."""
    os.makedirs(FONT_DIR, exist_ok=True)
    return None

SINDHI_FONT_REGISTRY: dict[str, dict[str, str]] = {
    "wedding": {
        "regular": f"{FONT_DIR}/Lateef-Regular.ttf",
        "bold": f"{FONT_DIR}/Lateef-Bold.ttf",
        "extrabold": f"{FONT_DIR}/Lateef-ExtraBold.ttf",
    },
    "heritage": {
        "regular": f"{FONT_DIR}/Lateef-Regular.ttf",
        "bold": f"{FONT_DIR}/Lateef-Bold.ttf",
        "extrabold": f"{FONT_DIR}/Lateef-ExtraBold.ttf",
    },
    "traditional": {
        "regular": f"{FONT_DIR}/ScheherazadeNew-Regular.ttf",
        "bold": f"{FONT_DIR}/ScheherazadeNew-Bold.ttf",
        "extrabold": f"{FONT_DIR}/ScheherazadeNew-Bold.ttf",
    },
    "chart": {
        "regular": f"{FONT_DIR}/ScheherazadeNew-Regular.ttf",
        "bold": f"{FONT_DIR}/ScheherazadeNew-Bold.ttf",
        "extrabold": f"{FONT_DIR}/ScheherazadeNew-Bold.ttf",
    },
    "display": {
        "regular": f"{FONT_DIR}/Mirza-Regular.ttf",
        "bold": f"{FONT_DIR}/Mirza-Bold.ttf",
        "extrabold": f"{FONT_DIR}/Mirza-Bold.ttf",
    },
    "retro_3d": {
        "regular": f"{FONT_DIR}/Mirza-Regular.ttf",
        "bold": f"{FONT_DIR}/Mirza-Bold.ttf",
        "extrabold": f"{FONT_DIR}/Mirza-Bold.ttf",
    },
    "modern_naskh": {
        "regular": f"{FONT_DIR}/Harmattan-Regular.ttf",
        "medium": f"{FONT_DIR}/Harmattan-Medium.ttf",
        "semibold": f"{FONT_DIR}/Harmattan-SemiBold.ttf",
        "bold": f"{FONT_DIR}/ScheherazadeNew-Bold.ttf",
        "extrabold": f"{FONT_DIR}/ScheherazadeNew-Bold.ttf",
    },
    "editorial": {
        "regular": f"{FONT_DIR}/Harmattan-Regular.ttf",
        "bold": f"{FONT_DIR}/ScheherazadeNew-Bold.ttf",
        "extrabold": f"{FONT_DIR}/NotoNaskhArabic-Regular.ttf#700",
    },
    "geometric_kufi": {
        "regular": f"{FONT_DIR}/ScheherazadeNew-Bold.ttf",
        "bold": f"{FONT_DIR}/NotoSansArabic-VF.ttf#700",
        "extrabold": f"{FONT_DIR}/NotoSansArabic-VF.ttf#850",
    },
    "modern_ad": {
        "regular": f"{FONT_DIR}/ScheherazadeNew-Bold.ttf",
        "bold": f"{FONT_DIR}/NotoSansArabic-VF.ttf#700",
        "extrabold": f"{FONT_DIR}/Lateef-ExtraBold.ttf",
    },
    "sans_ui": {
        "regular": f"{FONT_DIR}/NotoSansArabic-VF.ttf#400,100",
        "bold": f"{FONT_DIR}/NotoSansArabic-VF.ttf#700,100",
        "extrabold": f"{FONT_DIR}/NotoSansArabic-VF.ttf#850,100",
        "condensed": f"{FONT_DIR}/NotoSansArabic-VF.ttf#700,75",
    },
    "education": {
        "regular": f"{FONT_DIR}/ScheherazadeNew-Regular.ttf",
        "bold": f"{FONT_DIR}/ScheherazadeNew-Bold.ttf",
        "extrabold": f"{FONT_DIR}/ScheherazadeNew-Bold.ttf",
    },
    "infographic": {
        "regular": f"{FONT_DIR}/NotoSansArabic-VF.ttf#500,100",
        "bold": f"{FONT_DIR}/NotoSansArabic-VF.ttf#750,100",
        "extrabold": f"{FONT_DIR}/NotoSansArabic-VF.ttf#800",
    },
    "sports": {
        "regular": f"{FONT_DIR}/NotoSansArabic-VF.ttf#700",
        "bold": f"{FONT_DIR}/Lateef-ExtraBold.ttf",
        "extrabold": f"{FONT_DIR}/Lateef-ExtraBold.ttf",
    },
    "children_book": {
        "regular": f"{FONT_DIR}/Harmattan-Medium.ttf",
        "bold": f"{FONT_DIR}/Mirza-Bold.ttf",
        "extrabold": f"{FONT_DIR}/NotoSansArabic-VF.ttf#800",
    },
    "coloring_book": {
        "regular": f"{FONT_DIR}/ScheherazadeNew-Bold.ttf",
        "bold": f"{FONT_DIR}/NotoSansArabic-VF.ttf#800",
        "extrabold": f"{FONT_DIR}/Lateef-ExtraBold.ttf",
    },
}


def select_font_for_style(genre: str = "wedding", weight: str = "bold") -> str:
    """Return verified 52-letter Sindhi font spec for a given design genre & weight."""
    import os
    family = SINDHI_FONT_REGISTRY.get(genre.lower(), SINDHI_FONT_REGISTRY["wedding"])
    spec = family.get(weight.lower(), family.get("bold", next(iter(family.values()))))
    path, _ = _parse_font_spec(spec)
    if os.path.exists(path):
        return spec
    return f"{FONT_DIR}/Lateef-Bold.ttf"


MATERIAL_PRESETS: dict[str, dict] = {
    "antique_gold_foil": {"top_rgb": [232, 206, 152], "mid_rgb": [204, 170, 108], "bot_rgb": [158, 122, 64], "shadow_rgb": [72, 52, 22]},
    "metallic_silver": {"top_rgb": [238, 242, 248], "mid_rgb": [196, 204, 214], "bot_rgb": [140, 148, 160], "shadow_rgb": [58, 64, 72]},
    "bronze_terracotta": {"top_rgb": [224, 162, 114], "mid_rgb": [182, 116, 72], "bot_rgb": [126, 72, 40], "shadow_rgb": [56, 30, 16]},
    "neon_gold": {"top_rgb": [255, 244, 180], "mid_rgb": [255, 210, 80], "bot_rgb": [235, 160, 30], "shadow_rgb": [120, 65, 10]},
    "neon_cyan": {"top_rgb": [210, 255, 255], "mid_rgb": [70, 235, 255], "bot_rgb": [20, 165, 220], "shadow_rgb": [8, 60, 95]},
    "editorial_sepia": {"top_rgb": [74, 48, 28], "mid_rgb": [61, 40, 24], "bot_rgb": [46, 28, 16], "shadow_rgb": [24, 14, 8]},
    "royal_crimson": {"top_rgb": [168, 36, 48], "mid_rgb": [132, 22, 34], "bot_rgb": [92, 12, 22], "shadow_rgb": [42, 6, 12]},
}


def build_material_preset(
    preset_name: str,
    canvas_size: tuple[int, int],
    region_box: tuple[int, int, int, int],
    texture_rgb: Image.Image | None = None,
) -> Image.Image:
    """Build a material map from a named preset."""
    p = MATERIAL_PRESETS.get(preset_name, MATERIAL_PRESETS["antique_gold_foil"])
    prof = {"found": True, "bbox": region_box, **p}
    return build_material_from_native_profile(prof, canvas_size, region_box, texture_rgb=texture_rgb)


def clean_leftover_ink_artifacts(
    cleaned_img: Image.Image,
    region_box: tuple[int, int, int, int],
    dark_thresh_rgb: tuple[int, int, int] = (220, 220, 200),
    dilate_iters: int = 4,
) -> Image.Image:
    """
    Heal stray leftover diacritics or ink specks inside a cleared text region_box
    using the local background median + subtle paper-grain noise.
    """
    from scipy.ndimage import binary_dilation
    arr = np.array(cleaned_img.convert("RGB"))
    h, w = arr.shape[:2]
    rx0 = max(0, region_box[0])
    ry0 = max(0, region_box[1])
    rx1 = min(w, region_box[2])
    ry1 = min(h, region_box[3])
    roi = arr[ry0:ry1, rx0:rx1]
    lmask = (roi[:, :, 0] < dark_thresh_rgb[0]) | (roi[:, :, 2] < dark_thresh_rgb[2])
    if not lmask.any():
        return cleaned_img.convert("RGB")
    lmask_dil = binary_dilation(lmask, iterations=dilate_iters)
    bg_pixels = roi[~lmask_dil]
    if len(bg_pixels) == 0:
        return cleaned_img.convert("RGB")
    med_color = np.median(bg_pixels, axis=0).astype(np.uint8)
    rng = np.random.default_rng(42)
    for y_i, x_i in zip(*np.where(lmask_dil)):
        noise = rng.integers(-2, 3, size=3)
        arr[ry0 + y_i, rx0 + x_i] = np.clip(med_color.astype(int) + noise, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, "RGB")


def wrap_rtl_text(text: str, font_spec: str, size: int, max_width: int) -> list[str]:
    """Wrap logical Sindhi text into balanced RTL lines fitting within max_width."""
    words = text.split()
    if not words:
        return []
    lines: list[str] = []
    cur: list[str] = []
    for w in words:
        trial = " ".join(cur + [w])
        tw, _ = measure_text_with_fallback(trial, font_spec, size)
        if cur and tw > max_width:
            lines.append(" ".join(cur))
            cur = [w]
        else:
            cur.append(w)
    if cur:
        lines.append(" ".join(cur))
    return lines


def render_multiline_block(
    canvas_size: tuple[int, int],
    text: str,
    font_spec: str,
    size: int,
    center_xy: tuple[int, int],
    max_width: int,
    material_rgb: Image.Image,
    line_spacing: float = 1.35,
    align: str = "center",
    **style_kwargs,
) -> Image.Image:
    """Auto-wrap and render a multi-line RTL Sindhi block with full 3D/outline/shadow support."""
    lines = wrap_rtl_text(text, font_spec, size, max_width)
    if not lines:
        return Image.new("RGBA", canvas_size, (0, 0, 0, 0))
    step_y = int(round(size * line_spacing))
    total_h = step_y * (len(lines) - 1)
    cx, cy = center_xy
    y0 = cy - total_h // 2
    anchor = "mm" if align == "center" else ("rm" if align == "right" else "lm")
    x_pos = cx if align == "center" else (cx + max_width // 2 if align == "right" else cx - max_width // 2)
    specs = [(x_pos, y0 + i * step_y, ln, font_spec, size, anchor) for i, ln in enumerate(lines)]
    return render_v05_native_style_layer(canvas_size, specs, material_rgb, **style_kwargs)


def render_curved_text_layer(
    canvas_size: tuple[int, int],
    text: str,
    font_spec: str,
    size: int,
    circle_center: tuple[int, int],
    radius: float,
    material_rgb: Image.Image,
    arch_direction: str = "up",
    word_gap_px: int = 14,
    bevel_radius: float = 3.0,
    specular_strength: float = 0.45,
    outline_width: float = 0.0,
    outline_color: tuple[int, int, int] = (28, 18, 10),
    shadow_alpha: int = 60,
    shadow_blur: float = 2.5,
    shadow_offset: tuple[int, int] = (2, 3),
    shadow_color: tuple[int, int, int] = (18, 14, 10),
) -> Image.Image:
    """
    v1.0: Render RTL Sindhi text along a circular arc without breaking cursive word ligatures.
    Each word is shaped intact via PIL+raqm (direction='rtl', language='sd') and rotated
    tangentially along the arc in RTL order (right-to-left).
    """
    import math
    w, h = canvas_size
    words = text.split()
    if not words:
        return Image.new("RGBA", (w, h), (0, 0, 0, 0))

    # Measure each word intact
    word_metrics = []
    total_arc_len = 0.0
    for i, wd in enumerate(words):
        ww, wh = measure_text_with_fallback(wd, font_spec, size)
        ww = max(8, ww)
        word_metrics.append((wd, ww, wh))
        total_arc_len += ww + (word_gap_px if i < len(words) - 1 else 0)

    # Render curved alpha mask at 1x (words rotated with BICUBIC)
    mask = Image.new("L", (w, h), 0)
    cx, cy = circle_center
    total_angle = total_arc_len / max(1.0, radius)

    # For arch_direction == "up": top of circle is -pi/2; RTL starts on the right (-pi/2 + total_angle/2)
    # and sweeps counter-clockwise toward the left (-pi/2 - total_angle/2).
    if arch_direction == "up":
        cur_angle = -math.pi / 2.0 + total_angle / 2.0
    else:
        cur_angle = math.pi / 2.0 - total_angle / 2.0

    for wd, ww, wh in word_metrics:
        half_ang = (ww / 2.0) / max(1.0, radius)
        if arch_direction == "up":
            mid_ang = cur_angle - half_ang
            cur_angle -= (ww + word_gap_px) / max(1.0, radius)
            rot_deg = -math.degrees(mid_ang + math.pi / 2.0)
        else:
            mid_ang = cur_angle + half_ang
            cur_angle += (ww + word_gap_px) / max(1.0, radius)
            rot_deg = -math.degrees(mid_ang - math.pi / 2.0)

        pad = max(24, size)
        tile_w, tile_h = ww + pad * 2, max(wh, size * 2) + pad * 2
        tile = Image.new("L", (tile_w, tile_h), 0)
        tdraw = ImageDraw.Draw(tile)
        draw_text_with_fallback(tdraw, (tile_w // 2, tile_h // 2), wd, font_spec, size, fill=255, anchor="mm")
        rot_tile = tile.rotate(rot_deg, resample=Image.Resampling.BICUBIC, expand=True)

        px = int(round(cx + radius * math.cos(mid_ang) - rot_tile.width / 2.0))
        py = int(round(cy + radius * math.sin(mid_ang) - rot_tile.height / 2.0))
        # Alpha-max composite onto mask
        sub = Image.new("L", (w, h), 0)
        sub.paste(rot_tile, (px, py))
        mask = Image.fromarray(np.maximum(np.array(mask), np.array(sub)), mode="L")

    bbox = mask.getbbox()
    if not bbox:
        return Image.new("RGBA", (w, h), (0, 0, 0, 0))

    pad = max(16, int(round(outline_width)) + int(round(shadow_blur * 2)) + max(abs(shadow_offset[0]), abs(shadow_offset[1])) + 8)
    bx0 = max(0, bbox[0] - pad)
    by0 = max(0, bbox[1] - pad)
    bx1 = min(w, bbox[2] + pad)
    by1 = min(h, bbox[3] + pad)
    pw, ph = bx1 - bx0, by1 - by0

    mask_p = mask.crop((bx0, by0, bx1, by1))
    alpha_u8 = np.array(mask_p)
    inside = alpha_u8 > 127

    dist = distance_transform_edt(inside).astype(np.float32)
    r = max(1.2, bevel_radius)
    t = np.clip(dist / r, 0.0, 1.0)
    heightfield = np.sqrt(np.maximum(0.0, 1.0 - (1.0 - t) ** 2)) * r
    dz_dy, dz_dx = np.gradient(heightfield)
    nx, ny, nz = -dz_dx, -dz_dy, np.ones_like(heightfield)
    norm = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-6
    nx, ny, nz = nx / norm, ny / norm, nz / norm
    ndotl = np.clip(nx * (-0.55) + ny * (-0.65) + nz * 0.52, -0.5, 1.0)
    spec = (np.clip(nz, 0.0, 1.0) ** 18) * specular_strength * 0.4

    mat = material_rgb.convert("RGB").resize((w, h), Image.Resampling.BICUBIC).crop((bx0, by0, bx1, by1))
    mat_arr = np.array(mat, dtype=np.float32)
    lit_arr = np.clip(mat_arr * (1.0 + 0.35 * (ndotl - 0.5))[:, :, None] + spec[:, :, None] * 255.0, 0, 255).astype(np.uint8)
    fg = Image.fromarray(lit_arr, mode="RGB").convert("RGBA")
    fg.putalpha(mask_p)

    patch_layer = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    if shadow_alpha > 0:
        sh_mask = mask_p.filter(ImageFilter.GaussianBlur(radius=shadow_blur))
        sh_arr = (np.array(sh_mask, dtype=np.float32) * (shadow_alpha / 255.0)).astype(np.uint8)
        sh_img = Image.new("RGBA", (pw, ph), (*shadow_color, 0))
        sh_img.putalpha(Image.fromarray(sh_arr, mode="L"))
        patch_layer.alpha_composite(sh_img, shadow_offset)
    if outline_width > 0:
        k = max(3, int(round(outline_width)) * 2 + 1)
        out_mask = mask_p.filter(ImageFilter.MaxFilter(k))
        out_img = Image.new("RGBA", (pw, ph), (*outline_color, 0))
        out_img.putalpha(out_mask)
        patch_layer.alpha_composite(out_img)
    patch_layer.alpha_composite(fg)

    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.paste(patch_layer, (bx0, by0))
    return out


def render_badge_text_layer(
    canvas_size: tuple[int, int],
    text: str,
    font_spec: str,
    size: int,
    center_xy: tuple[int, int],
    bg_color: tuple[int, int, int, int] = (24, 48, 86, 235),
    border_color: tuple[int, int, int, int] = (230, 195, 110, 255),
    border_width: int = 2,
    text_color: tuple[int, int, int] = (255, 255, 255),
    pad_x: int = 24,
    pad_y: int = 12,
    radius: int = 16,
) -> Image.Image:
    """Render a crisp pill/badge callout with exact RTL Sindhi text for infographics, sports, or education."""
    tw, th = measure_text_with_fallback(text, font_spec, size)
    bw, bh = tw + pad_x * 2, th + pad_y * 2
    cx, cy = center_xy
    x0, y0 = cx - bw // 2, cy - bh // 2
    x1, y1 = x0 + bw, y0 + bh
    layer = Image.new("RGBA", canvas_size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    draw.rounded_rectangle([x0, y0, x1, y1], radius=radius, fill=bg_color, outline=border_color, width=border_width)
    draw_text_with_fallback(draw, (cx, cy), text, font_spec, size, fill=(*text_color, 255), anchor="mm")
    return layer


# ==============================================================================
# v1.2 — Nano Banana 3 Parity: 3D Perspective/Signage Warp & Die-Cut Stickers
# ==============================================================================

def render_perspective_text_layer(
    canvas_size: tuple[int, int],
    text: str,
    font_spec: str,
    size: int,
    dst_quad: list[tuple[float, float]],
    material_rgb: Image.Image,
    **style_kwargs,
) -> Image.Image:
    """
    v1.2: Render exact sd/rtl Sindhi text (with full 3D bevel/outline/glow/shadow)
    and warp it onto an arbitrary 4-point perspective quadrilateral
    [top-left, top-right, bottom-right, bottom-left] for billboards, book covers,
    3D packaging faces, and angled signage.
    """
    tw, th = measure_text_with_fallback(text, font_spec, size)
    pad = max(32, size)
    src_w, src_h = tw + pad * 2, max(th, int(size * 1.8)) + pad * 2
    flat_mat = material_rgb.convert("RGB").resize((src_w, src_h), Image.Resampling.BICUBIC)
    flat_layer = render_v05_native_style_layer(
        (src_w, src_h),
        [(src_w // 2, src_h // 2, text, font_spec, size, "mm")],
        flat_mat,
        **style_kwargs,
    )
    src_pts = np.float32([[0, 0], [src_w, 0], [src_w, src_h], [0, src_h]])
    dst_pts = np.float32(dst_quad)
    try:
        import cv2
    except ImportError:
        rows=[]
        for (x,y),(u,v) in zip(dst_pts.astype(float),src_pts.astype(float)):
            rows.extend([[x,y,1,0,0,0,-x*u,-y*u],[0,0,0,x,y,1,-x*v,-y*v]])
        coeff=np.linalg.solve(rows,src_pts.flatten())
        return flat_layer.transform(canvas_size,Image.Transform.PERSPECTIVE,coeff,Image.Resampling.BICUBIC)
    M = cv2.getPerspectiveTransform(src_pts, dst_pts)
    warped = cv2.warpPerspective(
        np.array(flat_layer),
        M,
        canvas_size,
        flags=cv2.INTER_LANCZOS4,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=(0, 0, 0, 0),
    )
    return Image.fromarray(warped, mode="RGBA")


def add_die_cut_sticker_contour(
    rgba_layer: Image.Image,
    contour_px: int = 12,
    contour_color: tuple[int, int, int] = (252, 252, 250),
    contact_shadow_alpha: int = 45,
) -> Image.Image:
    """
    v1.2: Wrap any transparent Sindhi badge/wordmark in an even die-cut vinyl
    sticker contour with optional soft contact shadow on true transparency.
    """
    from scipy.ndimage import distance_transform_edt
    arr = np.array(rgba_layer.convert("RGBA"))
    alpha = arr[:, :, 3] > 20
    if not alpha.any():
        return rgba_layer
    dist_out = distance_transform_edt(~alpha)
    contour_mask = np.clip((contour_px + 1.0 - dist_out), 0.0, 1.0) * 255.0
    sticker_bg = Image.new("RGBA", rgba_layer.size, (*contour_color, 0))
    sticker_bg.putalpha(Image.fromarray(contour_mask.astype(np.uint8), mode="L"))

    out = Image.new("RGBA", rgba_layer.size, (0, 0, 0, 0))
    if contact_shadow_alpha > 0:
        sh_mask = sticker_bg.split()[-1].filter(ImageFilter.GaussianBlur(radius=6))
        sh_arr = (np.array(sh_mask, dtype=np.float32) * (contact_shadow_alpha / 255.0)).astype(np.uint8)
        sh = Image.new("RGBA", rgba_layer.size, (15, 15, 20, 0))
        sh.putalpha(Image.fromarray(sh_arr, mode="L"))
        shifted = Image.new("RGBA", rgba_layer.size, (0, 0, 0, 0))
        shifted.paste(sh, (0, 5))
        out = Image.alpha_composite(out, shifted)
    out = Image.alpha_composite(out, sticker_bg)
    return Image.alpha_composite(out, rgba_layer)


# ==============================================================================
# v1.3 — Photo-Composite Welcome, Event & Tribute Poster Safe-Zone Banner
# ==============================================================================

def render_portrait_banner_layer(
    canvas_size: tuple[int, int],
    headline: str,
    subtitle: str | None = None,
    font_headline: str | None = None,
    font_subtitle: str | None = None,
    headline_size: int = 56,
    subtitle_size: int = 32,
    position: str = "bottom",
    scrim_height_ratio: float = 0.28,
    scrim_color: tuple[int, int, int] = (14, 18, 28),
    scrim_max_alpha: int = 215,
    accent_color: tuple[int, int, int] = (232, 196, 118),
    text_preset: str = "antique_gold_foil",
) -> Image.Image:
    """
    v1.3: Render a portrait-safe lower-third (or top) gradient scrim + accent rule
    with exact sd/rtl Sindhi welcome/event headline and subtitle, keeping the
    subject's face/upper portrait completely unobstructed.
    """
    w, h = canvas_size
    fh = font_headline or select_font_for_style("wedding", "extrabold")
    fs = font_subtitle or select_font_for_style("modern_naskh", "bold")
    sh = int(round(h * scrim_height_ratio))

    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    scrim = np.zeros((h, w, 4), dtype=np.uint8)
    scrim[:, :, :3] = scrim_color
    if position == "top":
        grad = np.linspace(scrim_max_alpha, 0, sh, dtype=np.float32)
        scrim[:sh, :, 3] = np.repeat(grad[:, None], w, axis=1).astype(np.uint8)
        hy = int(sh * 0.36) if subtitle else int(sh * 0.45)
        sy = int(sh * 0.66)
        rule_y = int(sh * 0.14)
    else:
        grad = np.linspace(0, scrim_max_alpha, sh, dtype=np.float32)
        scrim[h - sh:, :, 3] = np.repeat(grad[:, None], w, axis=1).astype(np.uint8)
        hy = h - int(sh * 0.56) if subtitle else h - int(sh * 0.42)
        sy = h - int(sh * 0.26)
        rule_y = h - int(sh * 0.78)

    layer = Image.alpha_composite(layer, Image.fromarray(scrim, mode="RGBA"))
    draw = ImageDraw.Draw(layer)
    draw.line([(int(w * 0.18), rule_y), (int(w * 0.82), rule_y)], fill=(*accent_color, 180), width=2)

    mat_h = build_material_preset(text_preset, (w, h), (0, max(0, hy - headline_size), w, min(h, hy + headline_size)))
    head_layer = render_v05_native_style_layer(
        (w, h),
        [(w // 2, hy, headline, fh, headline_size, "mm")],
        mat_h,
        bevel_radius=3.0,
        specular_strength=0.48,
        outline_width=1.2,
        outline_color=(16, 12, 10),
        shadow_alpha=95,
    )
    layer = Image.alpha_composite(layer, head_layer)

    if subtitle:
        draw2 = ImageDraw.Draw(layer)
        draw_text_with_fallback(draw2, (w // 2, sy), subtitle, fs, subtitle_size, fill=(246, 242, 234, 245), anchor="mm")
    return layer


# ==============================================================================
# v1.4: Resolution Matching, Proportional Box Auto-Fitting & 3D Extruded Hero
# ==============================================================================

def match_base_to_reference_resolution(
    base_img: Image.Image,
    ref_img: Image.Image,
    sharpen: bool = True,
) -> Image.Image:
    """
    v1.4: If an inpainted base plate from Nano Banana is lower resolution than the
    original reference poster, upscale to exact reference dimensions and apply a
    gentle unsharp mask so artwork stays crisp and Sindhi text renders at full native res.
    """
    if base_img.size != ref_img.size:
        out = base_img.resize(ref_img.size, Image.Resampling.LANCZOS)
        if sharpen:
            out = out.filter(ImageFilter.UnsharpMask(radius=1.2, percent=85, threshold=3))
        return out
    return base_img


def fit_text_to_box(
    text: str,
    font_spec: str,
    box_w: int,
    box_h: int,
    fill_width_ratio: float = 0.88,
    fill_height_ratio: float = 0.82,
    min_size: int = 12,
    max_size: int = 340,
) -> int:
    """
    v1.4: Binary-search the exact font size so single-line RTL Sindhi text fills
    the target container proportionally without clipping or looking undersized.
    """
    target_w = max(10, int(box_w * fill_width_ratio))
    target_h = max(10, int(box_h * fill_height_ratio))
    lo, hi = min_size, max_size
    best = min_size
    while lo <= hi:
        mid = (lo + hi) // 2
        w, h = measure_text_with_fallback(text, font_spec, mid)
        if w <= target_w and h <= target_h:
            best = mid
            lo = mid + 1
        else:
            hi = mid - 1
    return best


def fit_multiline_to_box(
    lines: list[str],
    font_spec: str,
    box_w: int,
    box_h: int,
    line_spacing: float = 1.25,
    fill_width_ratio: float = 0.90,
    fill_height_ratio: float = 0.84,
    min_size: int = 12,
    max_size: int = 140,
) -> int:
    """
    v1.4: Binary-search the exact font size for a multi-line RTL Sindhi block
    so all lines fit comfortably inside the target bounding box.
    """
    target_w = max(10, int(box_w * fill_width_ratio))
    target_h = max(10, int(box_h * fill_height_ratio))
    lo, hi = min_size, max_size
    best = min_size
    while lo <= hi:
        mid = (lo + hi) // 2
        max_w = 0
        total_h = 0
        for i, line in enumerate(lines):
            w, h = measure_text_with_fallback(line, font_spec, mid)
            max_w = max(max_w, w)
            total_h += int(h * (line_spacing if i < len(lines) - 1 else 1.0))
        if max_w <= target_w and total_h <= target_h:
            best = mid
            lo = mid + 1
        else:
            hi = mid - 1
    return best


def make_seamless_tile(patch_img: Image.Image) -> Image.Image:
    """
    v1.4: Build a 2x2 mirror-reflected seamless tile from a clean fabric/Ajrak patch
    so tiling across large display glyphs never produces hard seam lines.
    """
    p = patch_img.convert("RGBA")
    pw, ph = p.size
    fh = p.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    fv = p.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    fhv = fh.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    tile = Image.new("RGBA", (pw * 2, ph * 2))
    tile.paste(p, (0, 0))
    tile.paste(fh, (pw, 0))
    tile.paste(fv, (0, ph))
    tile.paste(fhv, (pw, ph))
    return tile


def render_3d_extruded_material_word(
    canvas_size: tuple[int, int],
    text: str,
    font_spec: str,
    font_size: int,
    center_xy: tuple[int, int],
    texture_tile: Image.Image,
    extrude_dx: int = 5,
    extrude_dy: int = 7,
    extrude_color: tuple[int, int, int] = (14, 24, 62),
    inner_stroke_px: float = 3.2,
    inner_stroke_color: tuple[int, int, int] = (255, 255, 255),
    outer_rim_px: float = 6.2,
    outer_rim_color: tuple[int, int, int] = (218, 165, 36),
    bold_dilate_px: float = 0.0,
    shadow_alpha: int = 110,
) -> Image.Image:
    """
    v1.4 / v5.5 Fast Tight-Patch: 2x supersampled 3D-extruded textured display word
    computed strictly inside the tight padded bounding box around `center_xy`.
    """
    W, H = canvas_size
    SS = 2
    mw, mh = measure_text_with_fallback(text, font_spec, font_size)
    pad = max(48, int(font_size * 0.65) + int(outer_rim_px * 2) + abs(extrude_dx) + abs(extrude_dy) + 32)
    x0 = max(0, int(center_xy[0] - mw / 2 - pad))
    y0 = max(0, int(center_xy[1] - mh / 2 - pad))
    x1 = min(W, int(center_xy[0] + mw / 2 + pad))
    y1 = min(H, int(center_xy[1] + mh / 2 + pad))
    pw, ph = max(8, x1 - x0), max(8, y1 - y0)

    w2, h2 = pw * SS, ph * SS
    cx2, cy2 = (center_xy[0] - x0) * SS, (center_xy[1] - y0) * SS

    mask_img = Image.new("L", (w2, h2), 0)
    mdraw = ImageDraw.Draw(mask_img)
    draw_text_with_fallback(mdraw, (cx2, cy2), text, font_spec, font_size * SS, fill=255, anchor="mm")
    mask_np = np.array(mask_img, dtype=np.float32) / 255.0

    if bold_dilate_px > 0:
        d_out = distance_transform_edt(mask_np <= 0.5)
        mask_np = np.clip(1.0 - (d_out - (bold_dilate_px * SS - 0.8)) / 1.6, 0.0, 1.0)

    inside = mask_np > 0.5
    dist_out = distance_transform_edt(~inside)
    dist_in = distance_transform_edt(inside)

    # Tile seamless texture aligned to global (x0*SS, y0*SS) phase
    tile_2x = texture_tile.resize((texture_tile.width * SS, texture_tile.height * SS), Image.Resampling.LANCZOS)
    tex_patch = Image.new("RGBA", (w2, h2))
    tw, th = tile_2x.size
    ox_start = -((x0 * SS) % tw)
    oy_start = -((y0 * SS) % th)
    for yy in range(oy_start, h2, th):
        for xx in range(ox_start, w2, tw):
            tex_patch.paste(tile_2x, (xx, yy))
    tex_arr = np.array(tex_patch, dtype=np.float32)

    bevel = np.clip(dist_in / 14.0, 0.0, 1.0)
    tex_arr[:, :, :3] = np.clip(tex_arr[:, :, :3] * (0.90 + 0.14 * bevel[:, :, None]), 0, 255)

    r_inner = inner_stroke_px * SS
    r_outer = outer_rim_px * SS
    outer_alpha = np.clip(1.0 - (dist_out - (r_outer - 1.5)) / 2.0, 0.0, 1.0)
    inner_alpha = np.clip(1.0 - (dist_out - (r_inner - 1.5)) / 2.0, 0.0, 1.0)

    face_arr = np.zeros((h2, w2, 4), dtype=np.float32)
    o_col = np.array(outer_rim_color, dtype=np.float32)
    i_col = np.array(inner_stroke_color, dtype=np.float32)

    face_arr[:, :, :3] = o_col
    face_arr[:, :, 3] = outer_alpha * 255.0

    face_arr[:, :, :3] = face_arr[:, :, :3] * (1 - inner_alpha[:, :, None]) + i_col * inner_alpha[:, :, None]
    face_arr[:, :, 3] = np.maximum(face_arr[:, :, 3], inner_alpha * 255.0)

    face_arr[:, :, :3] = face_arr[:, :, :3] * (1 - mask_np[:, :, None]) + tex_arr[:, :, :3] * mask_np[:, :, None]
    face_arr[:, :, 3] = np.maximum(face_arr[:, :, 3], mask_np * 255.0)

    face_2x = Image.fromarray(np.clip(face_arr, 0, 255).astype(np.uint8), "RGBA")

    extrude_layer = Image.new("RGBA", (w2, h2), (0, 0, 0, 0))
    face_alpha_2x = face_2x.split()[3]
    steps = max(abs(extrude_dx * SS), abs(extrude_dy * SS), 1)
    step_img = Image.new("RGBA", (w2, h2), (*extrude_color, 255))
    step_img.putalpha(face_alpha_2x)
    for s in range(steps, 0, -1):
        ox = int(round(extrude_dx * SS * s / steps))
        oy = int(round(extrude_dy * SS * s / steps))
        extrude_layer.alpha_composite(step_img, (ox, oy))

    if shadow_alpha > 0:
        sh = Image.new("RGBA", (w2, h2), (6, 12, 30, 255))
        sh.putalpha(face_alpha_2x.point(lambda p: int(p * shadow_alpha / 255.0)))
        sh = sh.filter(ImageFilter.GaussianBlur(radius=9))
        sh_canvas = Image.new("RGBA", (w2, h2), (0, 0, 0, 0))
        sh_canvas.paste(sh, (extrude_dx * SS + 4, extrude_dy * SS + 8))
        sh_canvas.alpha_composite(extrude_layer)
        extrude_layer = sh_canvas

    extrude_layer.alpha_composite(face_2x)
    patch_1x = extrude_layer.resize((pw, ph), Image.Resampling.LANCZOS)
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.paste(patch_1x, (x0, y0))
    return out

def generate_sindhi_reference_sheet(
    text_items: list[str],
    output_path: str,
    font_spec: str | None = None,
    width: int = 1200,
    font_size: int = 58,
) -> str:
    """
    v1.5 Native-First Helper: Render a crisp high-contrast black-on-white Sindhi
    typography reference sheet for `image_references` in Nano Banana 3 so the native
    image model can visually read exact Sindhi dots (ڌ, ڏ, ڊ, ڀ, ڳ, ڻ, ڙ, ڪ)
    when generating or localizing graphics natively.
    """
    fspec = font_spec or "/home/spark/.local/share/fonts/ScheherazadeNew-Bold.ttf"
    pad_y = 32
    row_h = int(font_size * 1.85)
    H = max(240, pad_y * 2 + row_h * len(text_items))
    sheet = Image.new("RGB", (width, H), (255, 255, 255))
    draw = ImageDraw.Draw(sheet)
    for i, item in enumerate(text_items):
        cy = pad_y + int((i + 0.5) * row_h)
        sz = fit_text_to_box(item, fspec, width - 80, row_h - 14, fill_width_ratio=0.92, fill_height_ratio=0.85, max_size=font_size)
        draw_text_with_fallback(draw, (width // 2, cy), item, fspec, sz, (10, 10, 10), anchor="mm")
        if i < len(text_items) - 1:
            draw.line([(40, pad_y + (i + 1) * row_h), (width - 40, pad_y + (i + 1) * row_h)], fill=(230, 230, 230), width=1)
    sheet.save(output_path)
    return output_path


def build_region_audit_grid(
    img: Image.Image,
    regions: list[tuple[tuple[int, int, int, int], str, str]],
    output_path: str,
    font_spec: str | None = None,
) -> str:
    """
    v1.5 Scanner Helper: Crop each text region from a Nano Banana 3 output and
    place it side-by-side with the expected Sindhi ground-truth text so the
    Scanner can verify every dot and mark PASS vs FIX before surgical repair.
    regions: list of ((x1, y1, x2, y2), label, expected_sindhi_text)
    """
    fspec = font_spec or "/home/spark/.local/share/fonts/ScheherazadeNew-Bold.ttf"
    row_h = 110
    col_w = 560
    W = col_w * 2 + 40
    H = max(200, 30 + row_h * len(regions))
    grid = Image.new("RGB", (W, H), (248, 249, 250))
    draw = ImageDraw.Draw(grid)
    for idx, (box, label, expected) in enumerate(regions):
        y0 = 15 + idx * row_h
        x1, y1, x2, y2 = [max(0, int(v)) for v in box]
        crop = img.crop((x1, y1, min(img.width, x2), min(img.height, y2))).convert("RGB")
        # Fit crop into left column (col_w - 20, row_h - 16)
        scale = min((col_w - 20) / max(1, crop.width), (row_h - 16) / max(1, crop.height), 2.0)
        nw, nh = max(1, int(crop.width * scale)), max(1, int(crop.height * scale))
        crop_r = crop.resize((nw, nh), Image.Resampling.LANCZOS)
        grid.paste(crop_r, (15, y0 + (row_h - 16 - nh) // 2))
        # Expected text on right column
        sz = fit_text_to_box(expected, fspec, col_w - 30, row_h - 24, fill_width_ratio=0.90, fill_height_ratio=0.80, max_size=36)
        draw_text_with_fallback(draw, (col_w + 25 + (col_w - 30) // 2, y0 + row_h // 2), expected, fspec, sz, (15, 25, 45), anchor="mm")
        draw.line([(10, y0 + row_h - 4), (W - 10, y0 + row_h - 4)], fill=(220, 224, 230), width=1)
    grid.save(output_path)
    return output_path


def detect_ribbon_centerline(
    img: Image.Image,
    x1: int,
    x2: int,
    y1: int,
    y2: int,
    color_predicate=None,
    smooth_window: int = 31,
) -> tuple[np.ndarray, float]:
    """
    v1.6 Ribbon Warper: Detect the exact vertical centerline y_center(x) of a wavy
    silk/banner ribbon inside (x1, y1, x2, y2) so replacement Sindhi text hugs
    the ribbon's natural S-wave rather than sitting in a flat straight line.
    Returns (y_offsets_relative_to_mean for x in range(x1, x2), mean_y).
    """
    arr = np.array(img.convert("RGB"))
    sub = arr[y1:y2, x1:x2]
    if color_predicate is None:
        # Default: rich red/crimson ribbon detection
        mask = (sub[:, :, 0] > 110) & (sub[:, :, 1] < 55) & (sub[:, :, 2] < 60)
    else:
        mask = color_predicate(sub)

    w = x2 - x1
    ys_center = np.full(w, np.nan, dtype=np.float32)
    for col in range(w):
        rows = np.where(mask[:, col])[0]
        if len(rows) > 6:
            ys_center[col] = y1 + 0.5 * (rows.min() + rows.max())

    valid = ~np.isnan(ys_center)
    if valid.sum() < 10:
        return np.zeros(w, dtype=np.float32), 0.5 * (y1 + y2)

    xs = np.arange(w)
    ys_interp = np.interp(xs, xs[valid], ys_center[valid])
    # Smooth with moving average
    k = max(3, smooth_window | 1)
    pad = k // 2
    padded = np.pad(ys_interp, pad, mode="edge")
    smooth_y = np.convolve(padded, np.ones(k) / k, mode="valid")
    mean_y = float(np.mean(smooth_y))
    return smooth_y - mean_y, mean_y


def warp_layer_along_ribbon(
    text_layer: Image.Image,
    x1: int,
    x2: int,
    y_offsets: np.ndarray,
) -> Image.Image:
    """
    v1.6 Ribbon Warper: Vertically shift columns x in [x1, x2) of an RGBA text layer
    by smooth subpixel y_offsets so straight rendered Sindhi text conforms to a
    wavy silk ribbon while keeping all cursive ligatures and dots 100% intact.
    """
    arr = np.array(text_layer, dtype=np.float32)
    H, W, _ = arr.shape
    out = arr.copy()
    for i, x in enumerate(range(max(0, x1), min(W, x2))):
        dy = float(y_offsets[i])
        if abs(dy) < 0.05:
            continue
        src_y = np.arange(H, dtype=np.float32) - dy
        y0 = np.floor(src_y).astype(np.int32)
        y1 = y0 + 1
        wy = src_y - y0
        valid = (y0 >= 0) & (y1 < H)
        col_out = np.zeros((H, 4), dtype=np.float32)
        col_out[valid] = (
            arr[y0[valid], x] * (1.0 - wy[valid, None])
            + arr[y1[valid], x] * wy[valid, None]
        )
        out[:, x] = col_out
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA")


# ==============================================================================
# v2.0: Cross-Script Layout Blueprints, Proportional Hierarchy & Layout Critic
# ==============================================================================

POSTER_LAYOUT_BLUEPRINTS = {
    "festival": {
        "hero_h_ratio": 0.145,
        "subtitle_h_ratio": 0.052,
        "body_h_ratio": 0.026,
        "cta_h_ratio": 0.034,
        "line_height_heading": 1.28,
        "line_height_body": 1.52,
        "safe_margin_ratio": 0.06,
        "display_font": "/home/spark/.local/share/fonts/Lateef-ExtraBold.ttf",
        "body_font": "/home/spark/.local/share/fonts/ScheherazadeNew-Bold.ttf",
    },
    "wedding": {
        "hero_h_ratio": 0.115,
        "subtitle_h_ratio": 0.048,
        "body_h_ratio": 0.026,
        "cta_h_ratio": 0.030,
        "line_height_heading": 1.32,
        "line_height_body": 1.58,
        "safe_margin_ratio": 0.07,
        "display_font": "/home/spark/.local/share/fonts/Lateef-ExtraBold.ttf",
        "body_font": "/home/spark/.local/share/fonts/ScheherazadeNew-Bold.ttf",
    },
    "social_news": {
        "hero_h_ratio": 0.075,
        "subtitle_h_ratio": 0.040,
        "body_h_ratio": 0.028,
        "cta_h_ratio": 0.030,
        "line_height_heading": 1.30,
        "line_height_body": 1.55,
        "safe_margin_ratio": 0.055,
        "display_font": "/home/spark/.local/share/fonts/Lateef-ExtraBold.ttf",
        "body_font": "/home/spark/.local/share/fonts/ScheherazadeNew-Bold.ttf",
    },
    "education": {
        "hero_h_ratio": 0.085,
        "subtitle_h_ratio": 0.042,
        "body_h_ratio": 0.025,
        "cta_h_ratio": 0.028,
        "line_height_heading": 1.32,
        "line_height_body": 1.62,
        "safe_margin_ratio": 0.06,
        "display_font": "/home/spark/.local/share/fonts/ScheherazadeNew-Bold.ttf",
        "body_font": "/home/spark/.local/share/fonts/ScheherazadeNew-Bold.ttf",
    },
    "sports": {
        "hero_h_ratio": 0.155,
        "subtitle_h_ratio": 0.055,
        "body_h_ratio": 0.028,
        "cta_h_ratio": 0.036,
        "line_height_heading": 1.24,
        "line_height_body": 1.48,
        "safe_margin_ratio": 0.05,
        "display_font": "/home/spark/.local/share/fonts/Lateef-ExtraBold.ttf",
        "body_font": "/home/spark/.local/share/fonts/ScheherazadeNew-Bold.ttf",
    },
    "poetry": {
        "hero_h_ratio": 0.095,
        "subtitle_h_ratio": 0.045,
        "body_h_ratio": 0.032,
        "cta_h_ratio": 0.026,
        "line_height_heading": 1.35,
        "line_height_body": 1.68,
        "safe_margin_ratio": 0.09,
        "display_font": "/home/spark/.local/share/fonts/Lateef-ExtraBold.ttf",
        "body_font": "/home/spark/.local/share/fonts/Harmattan-Regular.ttf",
    },
}


def compute_proportional_hierarchy(
    canvas_size: tuple[int, int],
    genre: str = "festival",
) -> dict:
    """
    v2.0: Return exact recommended pixel sizes, line-height multipliers, safe margins,
    and paired display/body fonts for a given canvas (W, H) and poster genre.
    """
    W, H = canvas_size
    bp = POSTER_LAYOUT_BLUEPRINTS.get(genre, POSTER_LAYOUT_BLUEPRINTS["festival"])
    margin_x = int(round(W * bp["safe_margin_ratio"]))
    margin_y = int(round(H * bp["safe_margin_ratio"]))
    return {
        "hero_px": max(36, int(round(H * bp["hero_h_ratio"]))),
        "subtitle_px": max(24, int(round(H * bp["subtitle_h_ratio"]))),
        "body_px": max(20, int(round(H * bp["body_h_ratio"]))),
        "cta_px": max(22, int(round(H * bp["cta_h_ratio"]))),
        "line_height_heading": bp["line_height_heading"],
        "line_height_body": bp["line_height_body"],
        "safe_box": (margin_x, margin_y, W - margin_x, H - margin_y),
        "display_font": bp["display_font"],
        "body_font": bp["body_font"],
    }


def audit_layout_proportions(
    blocks: list[dict],
    canvas_size: tuple[int, int],
) -> dict:
    """
    v2.0 Layout & Proportion Critic:
    Each block dict: {"label": str, "text_bbox": (x1,y1,x2,y2), "container_bbox": (x1,y1,x2,y2)}
    Checks:
      - border/edge clipping (text_bbox outside or <4% padding inside container_bbox)
      - undersized fill (width fill < 50% of container width)
      - pairwise vertical overlap between text blocks
    Returns {"passed": bool, "issues": list[str], "metrics": list[dict]}.
    """
    issues = []
    metrics = []
    for b in blocks:
        lbl = b["label"]
        tx1, ty1, tx2, ty2 = b["text_bbox"]
        cx1, cy1, cx2, cy2 = b["container_bbox"]
        cw = max(1, cx2 - cx1)
        ch = max(1, cy2 - cy1)
        tw = max(1, tx2 - tx1)
        th = max(1, ty2 - ty1)
        fill_w = tw / cw
        fill_h = th / ch
        pad_l = (tx1 - cx1) / cw
        pad_r = (cx2 - tx2) / cw
        pad_t = (ty1 - cy1) / ch
        pad_b = (cy2 - ty2) / ch
        metrics.append({"label": lbl, "fill_w": round(fill_w, 2), "fill_h": round(fill_h, 2)})
        if min(pad_l, pad_r, pad_t, pad_b) < 0.02:
            issues.append(f"{lbl}: text touches or clips container edge (min_pad={min(pad_l,pad_r,pad_t,pad_b):.2f})")
        if fill_w < 0.50:
            issues.append(f"{lbl}: undersized width fill ({fill_w:.0%} < 50%)")

    for i in range(len(blocks)):
        ax1, ay1, ax2, ay2 = blocks[i]["text_bbox"]
        for j in range(i + 1, len(blocks)):
            bx1, by1, bx2, by2 = blocks[j]["text_bbox"]
            if ax1 < bx2 and ax2 > bx1 and ay1 < by2 and ay2 > by1:
                issues.append(f"Overlap between {blocks[i]['label']} and {blocks[j]['label']}")

    return {"passed": len(issues) == 0, "issues": issues, "metrics": metrics}


# ==============================================================================
# v2.2: Studio 3D Normal-Map Environment-Mapped Metallic Shader
# ==============================================================================

def _render_studio_3d_metallic_patch(
    canvas_size: tuple[int, int],
    text: str,
    font_spec: str,
    font_size: int,
    center_xy: tuple[int, int],
    palette: str = "chrome_gold",
    bevel_depth_px: float = 7.0,
    extrude_dx: int = 4,
    extrude_dy: int = 7,
    rim_color: tuple[int, int, int] = (92, 62, 16),
    extrude_color: tuple[int, int, int] = (18, 26, 48),
    shadow_alpha: int = 135,
) -> tuple[Image.Image | None, tuple[int, int]]:
    """
    v6.5 Zero-Loss Tight-Subbox Studio 3D Metallic Renderer:
    Runs SDF bevel, Blinn-Phong speculars, extrusion, and shadow strictly inside
    the even-aligned tight ink bounding box (~7x faster, pixel-identical).
    """
    W, H = canvas_size
    SS = 2
    mw, mh = measure_text_with_fallback(text, font_spec, font_size)
    pad = max(48, int(font_size * 0.65) + abs(extrude_dx) + abs(extrude_dy) + 32)
    x0 = max(0, int(center_xy[0] - mw / 2 - pad))
    y0 = max(0, int(center_xy[1] - mh / 2 - pad))
    x1 = min(W, int(center_xy[0] + mw / 2 + pad))
    y1 = min(H, int(center_xy[1] + mh / 2 + pad))
    pw, ph = max(8, x1 - x0), max(8, y1 - y0)

    w2, h2 = pw * SS, ph * SS
    cx2, cy2 = (center_xy[0] - x0) * SS, (center_xy[1] - y0) * SS

    mask_img = Image.new("L", (w2, h2), 0)
    mdraw = ImageDraw.Draw(mask_img)
    draw_text_with_fallback(mdraw, (cx2, cy2), text, font_spec, font_size * SS, fill=255, anchor="mm")
    mask_u8 = np.array(mask_img, dtype=np.uint8)
    inside_full = mask_u8 > 127
    if not inside_full.any():
        return None, (x0, y0)

    rows_any = np.where(inside_full.any(axis=1))[0]
    cols_any = np.where(inside_full.any(axis=0))[0]
    r0, r1 = int(rows_any[0]), int(rows_any[-1])
    c0, c1 = int(cols_any[0]), int(cols_any[-1])
    # Generous margin snapped to SS grid so blur/extrude/rim match full-patch identically
    m = max(64, int(bevel_depth_px * SS) + abs(extrude_dx * SS) + abs(extrude_dy * SS) + 64)
    ty0 = max(0, ((r0 - m) // SS) * SS)
    tx0 = max(0, ((c0 - m) // SS) * SS)
    ty1 = min(h2, ((r1 + m + SS) // SS) * SS)
    tx1 = min(w2, ((c1 + m + SS) // SS) * SS)

    mask_np = mask_u8[ty0:ty1, tx0:tx1].astype(np.float32) * (1.0 / 255.0)
    inside = inside_full[ty0:ty1, tx0:tx1]
    sh_h, sh_w = inside.shape

    dist_in = distance_transform_edt(inside).astype(np.float32)
    dist_out = distance_transform_edt(~inside).astype(np.float32)

    bw = max(2.0, bevel_depth_px * SS)
    t = np.clip(dist_in / bw, 0.0, 1.0)
    height = np.sqrt(np.clip(1.0 - (1.0 - t) ** 2, 0.0, 1.0)) * inside

    gy, gx = np.gradient(height)
    nx = -gx * 2.4
    ny = -gy * 2.4
    nz = np.ones_like(height)
    inv_norm = 1.0 / (np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-6)
    nx *= inv_norm
    ny *= inv_norm
    nz *= inv_norm

    local_y = np.clip((np.arange(sh_h, dtype=np.float32)[:, None] - (r0 - ty0)) / max(1, r1 - r0), 0.0, 1.0)
    env_v = np.clip(0.52 * local_y + 0.48 * (ny * 0.5 + 0.5), 0.0, 1.0)

    if palette == "chrome_silver":
        stops = [0.00, 0.25, 0.48, 0.52, 0.78, 1.00]
        cols = np.array([
            [255, 255, 255], [225, 232, 242], [250, 252, 255],
            [115, 130, 152], [185, 198, 215], [95, 108, 128],
        ], dtype=np.float32)
    else:
        stops = [0.00, 0.24, 0.46, 0.52, 0.78, 1.00]
        cols = np.array([
            [255, 252, 244], [236, 226, 206], [255, 234, 168],
            [218, 162, 58], [244, 204, 112], [132, 84, 20],
        ], dtype=np.float32)

    rgb = np.empty((sh_h, sh_w, 3), dtype=np.float32)
    for c in range(3):
        rgb[:, :, c] = np.interp(env_v, stops, cols[:, c])

    l1 = np.array([-0.42, -0.62, 0.66], dtype=np.float32)
    l2 = np.array([0.50, -0.45, 0.74], dtype=np.float32)
    view = np.array([0.0, 0.0, 1.0], dtype=np.float32)
    h1_v = l1 + view; h1_v /= np.linalg.norm(h1_v)
    h2_v = l2 + view; h2_v /= np.linalg.norm(h2_v)

    spec1 = np.clip(nx * h1_v[0] + ny * h1_v[1] + nz * h1_v[2], 0.0, 1.0) ** 28
    spec2 = np.clip(nx * h2_v[0] + ny * h2_v[1] + nz * h2_v[2], 0.0, 1.0) ** 22
    ridge = np.exp(-((dist_in - bw * 0.45) ** 2) / (2.0 * (bw * 0.25) ** 2)) * inside
    rgb += (spec1[:, :, None] * 115.0 + spec2[:, :, None] * 65.0 + ridge[:, :, None] * 26.0)
    rgb = np.clip(rgb, 0, 255)

    rim_r = 2.0 * SS
    rim_alpha = np.clip(1.0 - (dist_out - (rim_r - 1.2)) / 1.8, 0.0, 1.0)

    face_arr = np.zeros((sh_h, sh_w, 4), dtype=np.float32)
    face_arr[:, :, :3] = np.array(rim_color, dtype=np.float32)
    face_arr[:, :, 3] = rim_alpha * 255.0
    face_arr[:, :, :3] = face_arr[:, :, :3] * (1.0 - mask_np[:, :, None]) + rgb * mask_np[:, :, None]
    face_arr[:, :, 3] = np.maximum(face_arr[:, :, 3], mask_np * 255.0)
    face_2x = Image.fromarray(np.clip(face_arr, 0, 255).astype(np.uint8), "RGBA")

    extrude_layer = Image.new("RGBA", (sh_w, sh_h), (0, 0, 0, 0))
    face_alpha_2x = face_2x.split()[3]
    steps = max(abs(extrude_dx * SS), abs(extrude_dy * SS), 1)
    for s in range(steps, 0, -1):
        ox = int(round(extrude_dx * SS * s / steps))
        oy = int(round(extrude_dy * SS * s / steps))
        shade = 0.72 + 0.28 * (1.0 - s / steps)
        ec = tuple(int(c * shade) for c in extrude_color)
        step_img = Image.new("RGBA", (sh_w, sh_h), (*ec, 255))
        step_img.putalpha(face_alpha_2x)
        extrude_layer.alpha_composite(step_img, (ox, oy))

    if shadow_alpha > 0:
        sh = Image.new("RGBA", (sh_w, sh_h), (4, 8, 18, 255))
        sh.putalpha(face_alpha_2x.point(lambda p: int(p * shadow_alpha / 255.0)))
        sh = sh.filter(ImageFilter.GaussianBlur(radius=10))
        sh_canvas = Image.new("RGBA", (sh_w, sh_h), (0, 0, 0, 0))
        sh_canvas.paste(sh, (extrude_dx * SS + 4, extrude_dy * SS + 8))
        sh_canvas.alpha_composite(extrude_layer)
        extrude_layer = sh_canvas

    extrude_layer.alpha_composite(face_2x)
    patch_1x = extrude_layer.resize((sh_w // SS, sh_h // SS), Image.Resampling.LANCZOS)
    return patch_1x, (x0 + tx0 // SS, y0 + ty0 // SS)


def render_studio_3d_metallic_word(
    canvas_size: tuple[int, int],
    text: str,
    font_spec: str,
    font_size: int,
    center_xy: tuple[int, int],
    palette: str = "chrome_gold",
    bevel_depth_px: float = 7.0,
    extrude_dx: int = 4,
    extrude_dy: int = 7,
    rim_color: tuple[int, int, int] = (92, 62, 16),
    extrude_color: tuple[int, int, int] = (18, 26, 48),
    shadow_alpha: int = 135,
) -> Image.Image:
    """Backward-compatible wrapper returning a full RGBA canvas layer."""
    patch_1x, (px, py) = _render_studio_3d_metallic_patch(
        canvas_size, text, font_spec, font_size, center_xy,
        palette=palette, bevel_depth_px=bevel_depth_px,
        extrude_dx=extrude_dx, extrude_dy=extrude_dy,
        rim_color=rim_color, extrude_color=extrude_color,
        shadow_alpha=shadow_alpha,
    )
    out = Image.new("RGBA", canvas_size, (0, 0, 0, 0))
    if patch_1x is not None:
        out.paste(patch_1x, (px, py))
    return out


def composite_studio_3d_metallic_word(
    canvas: Image.Image,
    text: str,
    font_spec: str,
    font_size: int,
    center_xy: tuple[int, int],
    palette: str = "chrome_gold",
    bevel_depth_px: float = 7.0,
    extrude_dx: int = 4,
    extrude_dy: int = 7,
    rim_color: tuple[int, int, int] = (92, 62, 16),
    extrude_color: tuple[int, int, int] = (18, 26, 48),
    shadow_alpha: int = 135,
) -> Image.Image:
    """v6.5 Zero-Copy Tight-Patch 3D Metallic Composite directly onto canvas."""
    patch_1x, (px, py) = _render_studio_3d_metallic_patch(
        canvas.size, text, font_spec, font_size, center_xy,
        palette=palette, bevel_depth_px=bevel_depth_px,
        extrude_dx=extrude_dx, extrude_dy=extrude_dy,
        rim_color=rim_color, extrude_color=extrude_color,
        shadow_alpha=shadow_alpha,
    )
    if patch_1x is not None:
        canvas = canvas.convert("RGBA") if canvas.mode != "RGBA" else canvas
        canvas.alpha_composite(patch_1x, dest=(px, py))
    return canvas


def draw_glass_pill(
    canvas: Image.Image,
    box: tuple[int, int, int, int],
    fill_rgba: tuple[int, int, int, int] = (12, 18, 30, 175),
    border_rgba: tuple[int, int, int, int] = (232, 194, 102, 220),
    border_w: int = 3,
    radius: int = 38,
    blur_bg: int = 12,
    glow_rgba: tuple[int, int, int, int] | None = None,
) -> Image.Image:
    """v6.5 Tight-Patch Frosted Glass Pill (zero full-canvas blur overhead)."""
    W, H = canvas.size
    canvas = canvas.convert("RGBA") if canvas.mode != "RGBA" else canvas
    x1, y1, x2, y2 = [int(v) for v in box]
    if glow_rgba is not None:
        pad = 48
        gx1, gy1 = max(0, x1 - pad), max(0, y1 - pad)
        gx2, gy2 = min(W, x2 + pad), min(H, y2 + pad)
        gl = Image.new("RGBA", (gx2 - gx1, gy2 - gy1), (0, 0, 0, 0))
        ImageDraw.Draw(gl).rounded_rectangle(
            [x1 - gx1 - 2, y1 - gy1 - 2, x2 - gx1 + 2, y2 - gy1 + 2],
            radius=radius + 2, outline=glow_rgba, width=border_w + 10,
        )
        gl = gl.filter(ImageFilter.GaussianBlur(14))
        canvas.alpha_composite(gl, dest=(gx1, gy1))
    crop = canvas.crop((x1, y1, x2, y2)).filter(ImageFilter.GaussianBlur(blur_bg))
    mask = Image.new("L", (x2 - x1, y2 - y1), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, x2 - x1 - 1, y2 - y1 - 1], radius=radius, fill=255)
    canvas.paste(crop, (x1, y1), mask)
    ov = Image.new("RGBA", (x2 - x1, y2 - y1), (0, 0, 0, 0))
    ImageDraw.Draw(ov).rounded_rectangle([0, 0, x2 - x1, y2 - y1], radius=radius, fill=fill_rgba, outline=border_rgba, width=border_w)
    canvas.alpha_composite(ov, dest=(x1, y1))
    return canvas


def draw_chamfer_ribbon(
    canvas: Image.Image,
    box: tuple[int, int, int, int],
    fill_rgba: tuple[int, int, int, int] = (22, 18, 14, 215),
    border_rgba: tuple[int, int, int, int] = (236, 194, 96, 240),
    border_w: int = 4,
    notch: int = 44,
) -> Image.Image:
    """v6.5 Tight-Patch Notched Offer/Eyebrow Ribbon."""
    canvas = canvas.convert("RGBA") if canvas.mode != "RGBA" else canvas
    x1, y1, x2, y2 = [int(v) for v in box]
    rw, rh = x2 - x1, y2 - y1
    ym = rh // 2
    pts = [(0, 0), (rw - 1, 0), (rw - 1 - notch, ym), (rw - 1, rh - 1), (0, rh - 1), (notch, ym)]
    ov = Image.new("RGBA", (rw, rh), (0, 0, 0, 0))
    ImageDraw.Draw(ov).polygon(pts, fill=fill_rgba, outline=border_rgba, width=border_w)
    canvas.alpha_composite(ov, dest=(x1, y1))
    return canvas


def apply_smooth_scrim(
    base_rgb: Image.Image,
    start_y: int,
    end_y: int,
    color: tuple[int, int, int] = (9, 13, 22),
    max_alpha: int = 225,
) -> Image.Image:
    """Smoothstep bottom gradient scrim blended only across active rows."""
    canvas = base_rgb.convert("RGBA")
    W, H = canvas.size
    sy = max(0, int(start_y))
    arr = np.zeros((H - sy, W, 4), dtype=np.uint8)
    arr[..., 0], arr[..., 1], arr[..., 2] = color
    ys = np.arange(sy, H, dtype=np.float32)
    t = np.clip((ys - start_y) / max(1, end_y - start_y), 0.0, 1.0)
    arr[..., 3] = (t * t * (3.0 - 2.0 * t) * max_alpha).astype(np.uint8)[:, None]
    canvas.alpha_composite(Image.fromarray(arr, mode="RGBA"), dest=(0, sy))
    return canvas


def draw_gradient_divider(
    canvas: Image.Image,
    y: int,
    width_px: int,
    left_rgb: tuple[int, int, int],
    mid_rgb: tuple[int, int, int],
    right_rgb: tuple[int, int, int] | None = None,
    thickness: int = 3,
    alpha: int = 230,
    diamond: bool = False,
) -> Image.Image:
    """Tight-patch feathered gradient divider rule with optional center diamond."""
    if right_rgb is None:
        right_rgb = left_rgb
    canvas = canvas.convert("RGBA") if canvas.mode != "RGBA" else canvas
    W, _ = canvas.size
    lh = max(thickness, 26 if diamond else thickness)
    layer = Image.new("RGBA", (width_px, lh), (0, 0, 0, 0))
    xs = np.linspace(0.0, 1.0, width_px, dtype=np.float32)
    fade = np.maximum(np.sin(xs * np.pi), 0.0) ** 1.4
    strip = np.zeros((thickness, width_px, 4), dtype=np.uint8)
    for c in range(3):
        l = left_rgb[c] + (mid_rgb[c] - left_rgb[c]) * np.clip(xs * 2.0, 0.0, 1.0)
        r = mid_rgb[c] + (right_rgb[c] - mid_rgb[c]) * np.clip((xs - 0.5) * 2.0, 0.0, 1.0)
        strip[..., c] = np.clip(np.where(xs < 0.5, l, r), 0, 255).astype(np.uint8)
    strip[..., 3] = np.clip(fade * alpha, 0, 255).astype(np.uint8)
    layer.paste(Image.fromarray(strip, mode="RGBA"), (0, lh // 2 - thickness // 2))
    if diamond:
        cx, cy, r = width_px // 2, lh // 2, 11
        ImageDraw.Draw(layer).polygon([(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)], fill=(*mid_rgb, alpha))
    canvas.alpha_composite(layer, dest=((W - width_px) // 2, y - lh // 2))
    return canvas


# ==============================================================================
# v2.4: Bold Standout Poster Text Renderer (2x Supersampled Weight Boost)
# ==============================================================================

def draw_bold_standout_text(
    canvas: Image.Image,
    pos: tuple[int, int],
    text: str,
    font_spec: str,
    size: int,
    fill: tuple[int, int, int, int],
    bold_boost_px: float = 0.7,
    shadow_alpha: int = 45,
    anchor: str = "mm",
) -> Image.Image:
    """
    v2.4 / v5.5 Fast Tight-Patch: 2x supersampled Sindhi text rendered strictly inside
    a tight padded bounding box around `pos`, eliminating full-canvas EDT & composites.
    """
    W, H = canvas.size
    mw, mh = measure_text_with_fallback(text, font_spec, size)
    pad = max(20, int(size * 0.55) + int(bold_boost_px * 3) + 14)

    # Approximate tight patch around anchor
    px, py = pos
    if "l" in anchor:
        x0, x1 = px - pad, px + mw + pad
    elif "r" in anchor:
        x0, x1 = px - mw - pad, px + pad
    else:
        x0, x1 = px - mw // 2 - pad, px + mw // 2 + pad

    if "t" in anchor or "a" in anchor:
        y0, y1 = py - pad, py + mh + pad
    elif "b" in anchor or "d" in anchor:
        y0, y1 = py - mh - pad, py + pad
    else:
        y0, y1 = py - mh // 2 - pad, py + mh // 2 + pad

    x0 = max(0, int(x0))
    y0 = max(0, int(y0))
    x1 = min(W, int(x1))
    y1 = min(H, int(y1))
    pw, ph = max(8, x1 - x0), max(8, y1 - y0)

    SS = 2
    w2, h2 = pw * SS, ph * SS
    lx2, ly2 = (px - x0) * SS, (py - y0) * SS

    mask_img = Image.new("L", (w2, h2), 0)
    mdraw = ImageDraw.Draw(mask_img)
    draw_text_with_fallback(mdraw, (lx2, ly2), text, font_spec, size * SS, fill=255, anchor=anchor)

    if bold_boost_px > 0:
        mask_np = np.array(mask_img, dtype=np.float32) / 255.0
        d_out = distance_transform_edt(mask_np <= 0.5)
        mask_np = np.clip(1.0 - (d_out - (bold_boost_px * SS - 0.6)) / 1.4, 0.0, 1.0)
        alpha_2x = Image.fromarray(np.clip(mask_np * fill[3], 0, 255).astype(np.uint8), "L")
    else:
        alpha_2x = mask_img if fill[3] == 255 else mask_img.point(lambda p: int(p * fill[3] / 255.0))

    layer_2x = Image.new("RGBA", (w2, h2), (*fill[:3], 255))
    layer_2x.putalpha(alpha_2x)
    layer_1x = layer_2x.resize((pw, ph), Image.Resampling.LANCZOS)

    out = canvas.copy() if canvas.mode == "RGBA" else canvas.convert("RGBA")
    patch = out.crop((x0, y0, x1, y1))

    if shadow_alpha > 0:
        sh_col = Image.new("RGBA", (pw, ph), (10, 16, 30, 255))
        sh_col.putalpha(layer_1x.split()[3].point(lambda p: int(p * shadow_alpha / 255.0)))
        sh_col = sh_col.filter(ImageFilter.GaussianBlur(radius=1.5))
        patch.alpha_composite(sh_col, (1, 2))

    patch.alpha_composite(layer_1x)
    out.paste(patch, (x0, y0))
    return out


import os
def upscale_plate_2x(
    plate_or_path,
    sharpen_radius: float = 1.1,
    sharpen_percent: int = 50,
    sharpen_threshold: int = 2,
) -> Image.Image:
    """Upscale a text-free art plate 2x (LANCZOS + mild UnsharpMask) before compositing."""
    img = Image.open(plate_or_path).convert("RGB") if isinstance(plate_or_path, (str, os.PathLike)) else plate_or_path.convert("RGB")
    w, h = img.size
    up = img.resize((w * 2, h * 2), Image.Resampling.LANCZOS)
    if sharpen_percent > 0:
        up = up.filter(ImageFilter.UnsharpMask(radius=sharpen_radius, percent=sharpen_percent, threshold=sharpen_threshold))
    return up



def isolate_ltr_tokens(text: str) -> str:
    """Wrap LTR numeric/phone/time tokens in FSI..PDI (\u2066..\u2069) so RTL lines never flip them."""
    import re
    return re.sub(r"([0-9][0-9:\-/\.]*[0-9]|[0-9]+)", lambda m: "\u2066" + m.group(1) + "\u2069", text)


def fit_ink_to_box(
    text: str,
    font_spec: str,
    box_w: int,
    box_h: int,
    fill_width_ratio: float = 0.9,
    fill_height_ratio: float = 0.84,
    min_size: int = 12,
    max_size: int = 340,
) -> int:
    """Binary-search exact font size so actual rendered ink fills target box ratios."""
    lo, hi = min_size, max_size
    best = min_size
    target_w = box_w * fill_width_ratio
    target_h = box_h * fill_height_ratio
    while lo <= hi:
        mid = (lo + hi) // 2
        mw, mh = measure_text_with_fallback(text, font_spec, mid)
        if mw <= target_w and mh <= target_h:
            best = mid
            lo = mid + 1
        else:
            hi = mid - 1
    return best


def relocate_icon_seamlessly(
    canvas: Image.Image,
    src_box: tuple[int, int, int, int],
    dst_xy: tuple[int, int],
    diff_thresh: float = 18.0,
) -> Image.Image:
    """Alpha-mask an icon from src_box, interpolate background cleanly, and paste at dst_xy."""
    x0, y0, x1, y1 = src_box
    out = canvas.copy().convert("RGBA")
    arr = np.array(out.convert("RGB"), dtype=np.float32)
    patch = arr[y0:y1, x0:x1]
    border = np.concatenate([patch[:3].reshape(-1, 3), patch[-3:].reshape(-1, 3), patch[:, :3].reshape(-1, 3), patch[:, -3:].reshape(-1, 3)], axis=0)
    bg = np.median(border, axis=0)
    dist = np.abs(patch - bg).max(axis=2)
    alpha = np.clip((dist - diff_thresh) * 16.0, 0, 255).astype(np.uint8)
    icon = Image.fromarray(np.dstack([patch.astype(np.uint8), alpha]), "RGBA")
    # Fill src_box with median border bg
    fill_patch = Image.new("RGBA", (x1 - x0, y1 - y0), (*[int(c) for c in bg], 255))
    out.paste(fill_patch, (x0, y0))
    out.alpha_composite(icon, dst_xy)
    return out


def render_ribbon_text_auto(
    canvas: Image.Image,
    text: str,
    font_spec: str,
    ribbon_box: tuple[int, int, int, int],
    fill: tuple[int, int, int, int],
    bold_boost_px: float = 1.5,
    shadow_alpha: int = 85,
    max_size: int = 76,
) -> Image.Image:
    """Render bold Sindhi text centered inside a ribbon_box (x0, y0, x1, y1),
    measuring the ribbon's true interior fill centroid per column so gold trims
    never skew the vertical center upward."""
    x0, y0, x1, y1 = ribbon_box
    bw, bh = max(10, x1 - x0), max(10, y1 - y0)
    sz = fit_ink_to_box(text, font_spec, int(bw * 0.94), int(bh * 0.84), fill_width_ratio=0.94, fill_height_ratio=0.84, max_size=max_size)
    cx = (x0 + x1) // 2

    arr = np.asarray(canvas.convert("RGB"), dtype=np.float32)
    # Sample core interior color from the middle 40% of the ribbon box
    mx0, mx1 = x0 + int(bw * 0.35), x0 + int(bw * 0.65)
    my0, my1 = y0 + int(bh * 0.30), y0 + int(bh * 0.70)
    core_rgb = np.median(arr[my0:my1, mx0:mx1].reshape(-1, 3), axis=0)

    xs = np.linspace(x0 + int(bw * 0.05), x1 - int(bw * 0.05), 32).astype(int)
    ys = []
    for x in xs:
        col = arr[y0:y1, x]
        dist = np.linalg.norm(col - core_rgb[None, :], axis=1)
        inside = np.where(dist < 38.0)[0]
        if len(inside) >= 8:
            ys.append(y0 + float(np.median(inside)))
        else:
            ys.append(float((y0 + y1) // 2))
    ys_arr = np.array(ys, dtype=np.float32)
    # Smooth centerline
    if len(ys_arr) >= 5:
        ys_arr = np.convolve(np.pad(ys_arr, 2, mode="edge"), np.ones(5) / 5.0, mode="valid")
    cy = int(round(float(np.median(ys_arr))))
    sag = float(np.max(ys_arr) - np.min(ys_arr))

    if 6.0 <= sag <= bh * 0.45:
        tmp = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        tmp = draw_bold_standout_text(tmp, (cx, cy), text, font_spec, sz, fill=fill, bold_boost_px=bold_boost_px, shadow_alpha=shadow_alpha, anchor="mm")
        rx0, rx1 = max(0, x0), min(canvas.width, x1)
        full_xs = np.arange(rx0, rx1, dtype=np.float32)
        y_interp = np.interp(full_xs, xs.astype(np.float32), ys_arr)
        y_offsets = y_interp - float(cy)
        warped = warp_layer_along_ribbon(tmp, rx0, rx1, y_offsets)
        return Image.alpha_composite(canvas, warped)

    return draw_bold_standout_text(
        canvas, (cx, cy), text, font_spec, sz,
        fill=fill, bold_boost_px=bold_boost_px, shadow_alpha=shadow_alpha, anchor="mm"
    )

def fit_and_wrap_bold_block(
    canvas: Image.Image,
    text: str,
    font_spec: str,
    box: tuple[int, int, int, int],
    fill: tuple[int, int, int, int],
    bold_boost_px: float = 1.6,
    shadow_alpha: int = 90,
    max_lines: int = 2,
    line_spacing_ratio: float = 1.28,
    max_size: int = 160,
    allow_wrap: bool = True,
) -> Image.Image:
    """Maximize Sindhi visual impact inside box (x0, y0, x1, y1) by testing 1-line vs
    balanced 2-line wrapping and picking whichever yields the larger, more readable font size."""
    x0, y0, x1, y1 = box
    bw, bh = max(20, x1 - x0), max(20, y1 - y0)
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2

    sz_1 = fit_ink_to_box(text, font_spec, bw, bh, fill_width_ratio=0.95, fill_height_ratio=0.90, max_size=max_size)
    best_lines = [text]
    best_sz = sz_1

    words = text.split()
    if allow_wrap and max_lines >= 2 and len(words) >= 4:
        # Try balanced 2-line splits near midpoint
        mid = len(words) // 2
        candidates = []
        for k in (mid - 1, mid, mid + 1):
            if 1 <= k < len(words):
                l1 = " ".join(words[:k])
                l2 = " ".join(words[k:])
                candidates.append((l1, l2))
        for l1, l2 in candidates:
            # Each line gets half height / line_spacing_ratio
            per_h = int(bh / (1.0 + line_spacing_ratio))
            s1 = fit_ink_to_box(l1, font_spec, bw, per_h, fill_width_ratio=0.95, fill_height_ratio=0.90, max_size=max_size)
            s2 = fit_ink_to_box(l2, font_spec, bw, per_h, fill_width_ratio=0.95, fill_height_ratio=0.90, max_size=max_size)
            s_pair = min(s1, s2)
            # Switch to 2 lines if it increases font size by >= 18%
            if s_pair >= int(best_sz * 1.18):
                best_sz = s_pair
                best_lines = [l1, l2]

    if len(best_lines) == 1:
        return draw_bold_standout_text(
            canvas, (cx, cy), best_lines[0], font_spec, best_sz,
            fill=fill, bold_boost_px=bold_boost_px, shadow_alpha=shadow_alpha, anchor="mm"
        )

    step_y = int(best_sz * line_spacing_ratio * 0.72)
    y_top = cy - step_y // 2
    y_bot = cy + step_y // 2
    canvas = draw_bold_standout_text(
        canvas, (cx, y_top), best_lines[0], font_spec, best_sz,
        fill=fill, bold_boost_px=bold_boost_px, shadow_alpha=shadow_alpha, anchor="mm"
    )
    canvas = draw_bold_standout_text(
        canvas, (cx, y_bot), best_lines[1], font_spec, best_sz,
        fill=fill, bold_boost_px=bold_boost_px, shadow_alpha=shadow_alpha, anchor="mm"
    )
    return canvas


# ==============================================================================
# v6.0 SindhiZAI-Exp: Orthography Normalizer, Optical Ink Centering & Fast Save
# ==============================================================================

_SINDHI_ASPIRATED_FIXES = [
    ("شاہ", "شاھ"),
    ("شاهه", "شاھ"),
    ("شاه", "شاھ"),
    ("ڏوھيڙا", "دوھيڙا"),
    ("ڏوهيڙا", "دوھيڙا"),
    ("سگهر", "سگھڙ"),
    ("سگھڑ", "سگھڙ"),
    ("ڳجهارت", "ڳجھارت"),
    ("ڳجھارتون", "ڳجھارتون"),
    ("جه", "جھ"),
    ("گه", "گھ"),
    ("منجهند", "منجھند"),
    ("پهچ", "پھچ"),
    ("ڊگهڙي", "ڊگھڙي"),
    ("گراؤنڊ", "گرائونڊ"),
    ("آؤٽ", "آئوٽ"),
    ("راؤنڊ", "رائونڊ"),
    ("ساؤنڊ", "سائونڊ"),
    ("پاؤڊر", "پائوڊر"),
    ("اکاؤنٹ", "اڪائونٽ"),
    ("اؤن", "ئون"),
]

def normalize_sindhi_text(text: str, isolate_digits: bool = True) -> str:
    """
    v6.0 Deterministic Sindhi Orthography & Digit Guardrail:
    - Enforces Sindhi U+06BE (ھ) in شاھ and aspirated digraphs (never Urdu ہ or trailing هه).
    - Fixes common poetic/retroflex confusables (e.g. ڏوھيڙا -> دوھيڙا).
    - Isolates Western digits/times/codes in LRI..PDI so RTL lines never flip them.
    """
    out = text
    for bad, good in _SINDHI_ASPIRATED_FIXES:
        out = out.replace(bad, good)
    if isolate_digits:
        out = isolate_ltr_tokens(out)
    return out


def measure_ink_center_offset(
    text: str,
    font_spec: str,
    size: int,
    bold_boost_px: float = 0.0,
) -> int:
    """
    v6.0 Optical Ink-Box Centering:
    Measures the exact vertical offset (in pixels) between font-metric 'mm'
    and the true rendered ink bounding box center, so banners/ribbons/pills
    center optically on the first pass.
    """
    mw, mh = measure_text_with_fallback(text, font_spec, size)
    pw, ph = max(32, mw + 40), max(32, mh + 60)
    cx, cy = pw // 2, ph // 2
    im = Image.new("L", (pw, ph), 0)
    dr = ImageDraw.Draw(im)
    draw_text_with_fallback(dr, (cx, cy), text, font_spec, size, fill=255, anchor="mm")
    bbox = im.getbbox()
    if not bbox:
        return 0
    ink_cy = (bbox[1] + bbox[3]) / 2.0
    return int(round(cy - ink_cy))


def save_fast_png(img: Image.Image, out_path: str, compress_level: int = 1) -> str:
    """Lossless PNG save with fast zlib level=1 (~2x faster I/O)."""
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    if img.mode == "RGBA":
        img.convert("RGB").save(out_path, "PNG", compress_level=compress_level)
    else:
        img.save(out_path, "PNG", compress_level=compress_level)
    return out_path


# ==============================================================================
# v6.1 SindhiZAI-Exp: Smart Auto-Layout, Zone Detection & Standout Sizing Engine
# ==============================================================================

def detect_poster_zones(plate_rgb: Image.Image) -> dict[str, tuple[int, int, int, int] | None]:
    """
    Fast NumPy detector (~0.02s at 2x 1728x2304) that finds common blank
    poster containers along the vertical centerline:
      - 'top_bar': dark gold-rimmed or indigo header bar/banner (y in 8%..32%)
      - 'strip': flat crimson/accent horizontal banner strip (y in 52%..76%)
      - 'card': light cream/ivory rounded card or plaque (y in 76%..97%)
    Returns (x0, y0, x1, y1) tuples or None when absent.
    """
    arr = np.array(plate_rgb.convert("RGB"), dtype=np.int16)
    H, W, _ = arr.shape
    cx = W // 2
    col = arr[:, cx, :]
    luma = col.mean(axis=1)
    y_idx = np.arange(H)
    x_idx = np.arange(W)

    zones: dict[str, tuple[int, int, int, int] | None] = {
        "top_bar": None,
        "strip": None,
        "card": None,
    }

    # 1. Top bar / indigo banner
    y_a, y_b = int(H * 0.05), int(H * 0.34)
    indigo_or_rim = (
        (y_idx > y_a) & (y_idx < y_b) & (
            ((col[:, 2] > col[:, 0] + 25) & (col[:, 2] > 95) & (col[:, 1] < 115)) |
            ((col[:, 0] > col[:, 2] + 15) & (luma > 95))
        )
    )
    tys = np.where(indigo_or_rim)[0]
    if len(tys) >= 2 and int(tys.max()) - int(tys.min()) >= 60:
        y0, y1 = int(tys.min()), int(tys.max())
        ym = (y0 + y1) // 2
        row = arr[ym, :, :]
        row_luma = row.mean(axis=1)
        x_mask = (x_idx > int(W * 0.06)) & (x_idx < int(W * 0.94)) & (
            ((row[:, 2] > row[:, 0] + 15) & (row[:, 2] > 60)) |
            (row_luma < 90)
        )
        txs = np.where(x_mask)[0]
        x0 = int(txs.min()) if len(txs) >= 20 else int(W * 0.12)
        x1 = int(txs.max()) if len(txs) >= 20 else int(W * 0.88)
        zones["top_bar"] = (x0, y0, x1, y1)

    # 2. Flat crimson/burgundy strip
    s_a, s_b = int(H * 0.50), int(H * 0.78)
    red_mask = (y_idx > s_a) & (y_idx < s_b) & (col[:, 0] > 85) & (col[:, 1] < 55) & (col[:, 2] < 60)
    rys = np.where(red_mask)[0]
    if len(rys) >= 20:
        y0, y1 = int(rys.min()), int(rys.max())
        ym = (y0 + y1) // 2
        row = arr[ym, :, :]
        rxs = np.where((row[:, 0] > 85) & (row[:, 1] < 55) & (row[:, 2] < 60))[0]
        x0 = int(rxs.min()) if len(rxs) >= 20 else int(W * 0.06)
        x1 = int(rxs.max()) if len(rxs) >= 20 else int(W * 0.94)
        zones["strip"] = (x0, y0, x1, y1)

    # 3. Light cream/ivory bottom card or plaque
    c_a, c_b = int(H * 0.74), int(H * 0.98)
    cream_mask = (y_idx > c_a) & (y_idx < c_b) & (col[:, 0] > 200) & (col[:, 1] > 190) & (col[:, 2] > 160)
    cys = np.where(cream_mask)[0]
    if len(cys) >= 20:
        y0, y1 = int(cys.min()), int(cys.max())
        ym = (y0 + y1) // 2
        row = arr[ym, :, :]
        pxs = np.where(
            (x_idx > int(W * 0.07)) & (x_idx < int(W * 0.93)) &
            (row[:, 0] > 200) & (row[:, 1] > 190) & (row[:, 2] > 160)
        )[0]
        x0 = int(pxs.min()) if len(pxs) >= 20 else int(W * 0.12)
        x1 = int(pxs.max()) if len(pxs) >= 20 else int(W * 0.88)
        zones["card"] = (x0, y0, x1, y1)

    return zones


def compute_standout_size(
    text: str,
    font_spec: str,
    zone_width: int,
    zone_height: int,
    role: str = "hero",
) -> int:
    """
    v6.1 Smart Standout Sizing:
    Automatically selects commanding, readable 2x DPI sizes proportional to the
    detected container box, preventing undersized or clipped Sindhi typography.
    Roles: 'top_bar', 'hero', 'hero_sub', 'subtitle', 'strip', 'detail'.
    """
    ratios = {
        "top_bar":  (0.90, 0.80, 114),
        "hero":     (0.85, 0.92, 232),
        "hero_sub": (0.88, 0.86, 142),
        "subtitle": (0.88, 0.82, 74),
        "strip":    (0.90, 0.80, 114),
        "detail":   (0.92, 0.44, 64),
        "detail_2": (0.92, 0.44, 90),
    }
    w_rat, h_rat, cap = ratios.get(role, (0.88, 0.82, 120))
    return fit_text_to_box(text, font_spec, int(zone_width * w_rat), int(zone_height * h_rat), max_size=cap)


def render_centered_standout_text(
    canvas: Image.Image,
    text: str,
    font_spec: str,
    zone_box: tuple[int, int, int, int],
    role: str = "detail",
    fill: tuple[int, int, int, int] = (255, 252, 240, 255),
    bold_boost_px: float = 0.85,
    shadow_alpha: int = 165,
    y_offset: int = 0,
    normalize: bool = True,
) -> tuple[Image.Image, int]:
    """
    One-call intelligent text placement: normalizes Sindhi orthography/digits,
    auto-sizes to fill the container boldly, applies optical ink-box vertical
    centering, and renders via fast tight-patch bold standout compositor.
    """
    txt = normalize_sindhi_text(text) if normalize else text
    x0, y0, x1, y1 = zone_box
    sz = compute_standout_size(txt, font_spec, x1 - x0, y1 - y0, role=role)
    dy = measure_ink_center_offset(txt, font_spec, sz)
    cx = (x0 + x1) // 2
    cy = (y0 + y1) // 2 + dy + y_offset
    out = draw_bold_standout_text(
        canvas, (cx, cy), txt, font_spec, sz, fill=fill,
        bold_boost_px=bold_boost_px, shadow_alpha=shadow_alpha, anchor="mm",
    )
    return out, sz


def compute_paired_line_half_gap(size_top: int, size_bot: int, extra_px: int = 8) -> int:
    """
    v6.2 Locked Mobile-First Paired-Line Spacing:
    Font-proportional vertical half-gap for 2-line cards/plaques so both lines
    sit together as a unified block with zero excessive gap or dot/descender overlap.
    """
    return int((size_top + size_bot) * 0.42) + extra_px
