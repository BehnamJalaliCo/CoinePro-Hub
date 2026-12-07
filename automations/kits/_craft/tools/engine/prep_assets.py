#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prepare sharpened 16:9 stills (Lanczos + light unsharp mask) and optional 2.5D ISNet parallax layers."""
import json
import os
import sys
from pathlib import Path

import numpy as np
import onnxruntime as ort
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent
PICS_DIR = ROOT / "pics"
ASSETS_DIR = ROOT / "assets"
STILLS_DIR = ASSETS_DIR / "stills"
BG_DIR = ASSETS_DIR / "bg"
FG_DIR = ASSETS_DIR / "fg"
QC_CUT_DIR = ROOT / "qc" / "cut_check"

MODEL_PATH = os.environ.get("CRAFT_ISNET_MODEL", "/home/studio/kits/models/isnet-general-use.onnx")
ISNET_SIZE = 1024

# Base render canvas is 1920x1080. Pre-scale 1672x941 -> 2208x1242 (1.15x canvas = 1.320x native < 1.40x)
# so Canvas zooms of 1.00..1.15 never bilinearly upscale past our Lanczos+unsharp-masked bitmap.
PREP_W, PREP_H = 2208, 1242


def cover_resize_sharpen(img: Image.Image, target_w: int = PREP_W, target_h: int = PREP_H) -> Image.Image:
    """Scale image to cover target_w x target_h with Lanczos + light unsharp mask."""
    sw, sh = img.size
    scale = max(target_w / sw, target_h / sh)
    nw, nh = round(sw * scale), round(sh * scale)
    resized = img.convert("RGB").resize((nw, nh), Image.LANCZOS)
    if nw != target_w or nh != target_h:
        left = (nw - target_w) // 2
        top = (nh - target_h) // 2
        resized = resized.crop((left, top, left + target_w, top + target_h))
    return resized.filter(ImageFilter.UnsharpMask(radius=1.0, percent=52, threshold=2))


def isnet_mask(sess: ort.InferenceSession, img: Image.Image, feather: float = 1.0) -> Image.Image:
    im = img.convert("RGB").resize((ISNET_SIZE, ISNET_SIZE), Image.LANCZOS)
    a = np.asarray(im, dtype=np.float32)
    a = a / max(1.0, float(a.max()))
    a = (a - 0.5) / 1.0
    x = a.transpose(2, 0, 1)[None].astype(np.float32)
    out = sess.run(None, {sess.get_inputs()[0].name: x})[0][0, 0]
    lo, hi = float(out.min()), float(out.max())
    pred = (out - lo) / max(1e-6, hi - lo)
    arr = np.where(pred * 255 < 20, 0, pred * 255).clip(0, 255).astype(np.uint8)
    m = Image.fromarray(arr, "L").resize(img.size, Image.LANCZOS)
    if feather > 0:
        m = m.filter(ImageFilter.GaussianBlur(feather))
    return m


def push_pull_inpaint(rgb: np.ndarray, mask: np.ndarray, dilate_px: int = 14) -> np.ndarray:
    """Pyramid push-pull fill for background plates behind parallax foregrounds."""
    m_img = Image.fromarray((mask > 0).astype(np.uint8) * 255, "L")
    if dilate_px > 0:
        m_img = m_img.filter(ImageFilter.MaxFilter(dilate_px * 2 + 1))
    hole = np.asarray(m_img) > 127

    valid = (~hole).astype(np.float32)
    cur_rgb = rgb.astype(np.float32) * valid[..., None]
    cur_w = valid

    pyr = [(cur_rgb, cur_w)]
    while cur_rgb.shape[0] > 2 and cur_rgb.shape[1] > 2:
        hh, ww = cur_rgb.shape[0] // 2 * 2, cur_rgb.shape[1] // 2 * 2
        c = cur_rgb[:hh, :ww]
        cw = cur_w[:hh, :ww]
        down_rgb = c.reshape(hh // 2, 2, ww // 2, 2, 3).sum(axis=(1, 3))
        down_w = cw.reshape(hh // 2, 2, ww // 2, 2).sum(axis=(1, 3))
        nz = down_w > 1e-6
        down_rgb[nz] /= down_w[nz][..., None]
        down_w_bin = nz.astype(np.float32)
        pyr.append((down_rgb, down_w_bin))
        cur_rgb, cur_w = down_rgb, down_w_bin

    fill = pyr[-1][0].copy()
    for lvl in range(len(pyr) - 2, -1, -1):
        tgt_rgb, tgt_w = pyr[lvl]
        th, tw = tgt_rgb.shape[:2]
        up = np.asarray(
            Image.fromarray(fill.clip(0, 255).astype(np.uint8)).resize((tw, th), Image.BILINEAR),
            dtype=np.float32,
        )
        alpha = tgt_w[..., None]
        fill = tgt_rgb * alpha + up * (1.0 - alpha)

    fill_img = Image.fromarray(fill.clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.5))
    fill_arr = np.asarray(fill_img, dtype=np.float32)
    soft_hole = np.asarray(m_img.filter(ImageFilter.GaussianBlur(1.5)), dtype=np.float32)[..., None] / 255.0
    out = rgb.astype(np.float32) * (1.0 - soft_hole) + fill_arr * soft_hole
    return out.clip(0, 255).astype(np.uint8)


def evaluate_cutout_quality(mask_arr: np.ndarray) -> dict:
    fg = mask_arr > 128
    fg_frac = float(fg.mean())
    soft = (mask_arr > 25) & (mask_arr < 230)
    soft_frac = float(soft.mean())
    return {
        "fg_pct": round(fg_frac * 100, 1),
        "soft_pct": round(soft_frac * 100, 2),
    }


def main():
    STILLS_DIR.mkdir(parents=True, exist_ok=True)
    BG_DIR.mkdir(parents=True, exist_ok=True)
    FG_DIR.mkdir(parents=True, exist_ok=True)
    QC_CUT_DIR.mkdir(parents=True, exist_ok=True)

    check_all_cutouts = "--check-cutouts" in sys.argv
    max_id = None
    for arg in sys.argv[1:]:
        if arg.startswith("--max-id="):
            max_id = int(arg.split("=", 1)[1])

    ep_path = ROOT / "episode_long.json"
    if ep_path.exists():
        ep = json.load(open(ep_path, encoding="utf-8"))
        shots = ep["shots"]
    else:
        shots = [{"id": int(f.stem), "pic": f.name, "parallax": False} for f in sorted(PICS_DIR.glob("[0-9][0-9][0-9].png"))]

    if max_id is not None:
        shots = [s for s in shots if s["id"] <= max_id]

    need_isnet = check_all_cutouts or any(bool(s.get("parallax", False)) for s in shots)
    sess = ort.InferenceSession(MODEL_PATH, providers=["CPUExecutionProvider"]) if need_isnet else None
    green_tiles = []
    cut_stats = {}

    for sh in shots:
        pic_name = sh["pic"]
        src_path = PICS_DIR / pic_name
        if not src_path.exists():
            print(f"SKIP missing {pic_name}")
            continue
        stem = Path(pic_name).stem
        out_jpg = STILLS_DIR / f"{stem}.jpg"
        need_parallax = bool(sh.get("parallax", False))
        if out_jpg.exists() and not check_all_cutouts and not (need_parallax and (not (BG_DIR / f"{stem}.jpg").exists() or not (FG_DIR / f"{stem}.png").exists())):
            continue
        if out_jpg.exists() and not check_all_cutouts:
            sharp = Image.open(out_jpg).convert("RGB")
        else:
            raw = Image.open(src_path).convert("RGB")
            sharp = cover_resize_sharpen(raw, PREP_W, PREP_H)
            sharp.save(out_jpg, quality=95, subsampling=0)
        if (need_parallax or check_all_cutouts) and sess is not None:
            m = isnet_mask(sess, sharp, feather=1.0)
            m_arr = np.asarray(m)
            stats = evaluate_cutout_quality(m_arr)
            cut_stats[stem] = stats

            fg = sharp.convert("RGBA")
            fg.putalpha(m)
            g = Image.new("RGB", (PREP_W, PREP_H), (0, 165, 80))
            g.paste(fg, (0, 0), fg)
            g_small = g.resize((480, 270), Image.LANCZOS)
            g_small.save(QC_CUT_DIR / f"{stem}_green.jpg", quality=90)
            green_tiles.append((stem, g_small))

            if need_parallax:
                fg.save(FG_DIR / f"{stem}.png", compress_level=4)
                bg_arr = push_pull_inpaint(np.asarray(sharp), (m_arr > 40).astype(np.uint8) * 255, dilate_px=14)
                Image.fromarray(bg_arr).save(BG_DIR / f"{stem}.jpg", quality=95, subsampling=0)
                print(f"Prepared {stem}: still + 2.5D parallax ({stats['fg_pct']}% fg)")
            else:
                print(f"Prepared {stem}: still + green check ({stats['fg_pct']}% fg)")
        else:
            print(f"Prepared {stem}: still ({PREP_W}x{PREP_H})")

    if green_tiles:
        cols = 4
        rows = (len(green_tiles) + cols - 1) // cols
        tw, th = 416, 234
        pad = 10
        sheet = Image.new("RGB", (cols * tw + (cols + 1) * pad, rows * (th + 24) + (rows + 1) * pad), (22, 24, 30))
        draw = ImageDraw.Draw(sheet)
        for i, (stem, tile) in enumerate(green_tiles):
            r, c = divmod(i, cols)
            x = pad + c * (tw + pad)
            y = pad + r * (th + 24 + pad)
            sheet.paste(tile.resize((tw, th), Image.LANCZOS), (x, y))
            st = cut_stats.get(stem, {})
            draw.text((x + 4, y + th + 4), f"{stem} fg={st.get('fg_pct',0)}%", fill=(220, 225, 235))
        sheet.save(QC_CUT_DIR / "all_green_sheet.jpg", quality=90)
        json.dump(cut_stats, open(QC_CUT_DIR / "cut_stats.json", "w"), indent=2)
        print("Saved green-screen contact sheet:", QC_CUT_DIR / "all_green_sheet.jpg")


if __name__ == "__main__":
    main()
