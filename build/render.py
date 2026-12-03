#!/usr/bin/env python3
"""Frame renderer. Reads build/timings.json so picture, captions and VO share one clock."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from functools import lru_cache
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import imageio_ffmpeg
import scenes
import script as SC
from theme import (BG0, CYAN, FPS, H, INK, INK_2, INK_3, SAFE_L, W, YELLOW, base_plate, c,
                   clamp, ease_out_cubic, font, glass, grain, lerp, mix, paste, pop, pulse,
                   radial, scrim, shade, text_layer, text_w)

ROOT = os.path.dirname(HERE)
TIMING = os.path.join(HERE, "timings.json")
OUT = os.path.join(ROOT, "output", "javascript28-pasta-termal-720x1280.mp4")

DATA = json.load(open(TIMING))
TIMELINE = DATA["timeline"]
TOTAL = DATA["total"]
CHAPTERS = {ch["key"]: ch for ch in DATA["chapters"]}


# ------------------------------------------------------------------ chrome
@lru_cache(maxsize=1)
def watermark():
    """Channel wordmark, top-left, always on screen."""
    name = SC.CHANNEL
    f_badge = font("xbold", 16)
    f_name = font("bold", 23)
    nw = int(text_w(name, f_name))
    bw = 34
    pad = 30
    img = Image.new("RGBA", (pad * 2 + bw + 11 + nw + 8, 78), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([pad - 8, 12, pad + bw + 11 + nw + 12, 66], radius=14, fill=(10, 12, 18, 160))
    d.rounded_rectangle([pad - 8, 12, pad + bw + 11 + nw + 12, 66], radius=14,
                        outline=(255, 255, 255, 40), width=1)
    d.rounded_rectangle([pad, 20, pad + bw, 58], radius=9, fill=c(YELLOW))
    d.text((pad + 8, 27), "JS", font=f_badge, fill=(26, 22, 8, 255))
    d.text((pad + bw + 11, 24), name, font=f_name, fill=(255, 255, 255, 250))
    return img


@lru_cache(maxsize=8)
def chapter_pill(idx, label, rgb):
    f = font("bold", 13)
    tw = int(text_w(f"{idx:02d} / 08", f, 1.4))
    lw = int(text_w(label.upper(), f, 1.4))
    w = tw + lw + 44
    img = Image.new("RGBA", (w + 16, 56), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([8, 16, 8 + w, 48], radius=16, fill=(10, 12, 18, 150), outline=c(rgb, 110), width=1)
    d.text((20, 25), f"{idx:02d}", font=f, fill=c(rgb, 250))
    d.text((20 + tw + 4, 25), label.upper(), font=f, fill=(214, 222, 236, 210))
    d.line([(20 + tw + 2, 23), (20 + tw + 2, 41)], fill=(255, 255, 255, 60), width=1)
    return img


@lru_cache(maxsize=1)
def cap_scrim():
    return scrim(W, 300, max_alpha=232, power=1.15, rgb=(4, 5, 9), top=False)


@lru_cache(maxsize=1)
def top_scrim():
    return scrim(W, 176, max_alpha=120, power=1.6, rgb=(4, 5, 9))


@lru_cache(maxsize=1)
def vignette_edges():
    return radial((W, H), (W / 2, H / 2), W * 0.78, (0, 0, 0), falloff=1.3, strength=0.55)


def draw_captions(img, t, caps):
    """Karaoke-style captions: full sentence, spoken words light up."""
    active = None
    for cp in caps:
        if cp["t0"] - 0.08 <= t <= cp["t1"] + 0.26:
            active = cp
            break
    if not active:
        return img
    words = active["text"].split()
    # word windows are interpolated inside the sentence span
    t0, t1 = active["t0"], active["t1"]
    n = max(1, len(words))
    weights = np.array([max(1, len(w.strip(",."))) ** 0.75 for w in words], dtype=float)
    cum = np.cumsum(weights) / weights.sum()
    starts = np.concatenate([[0.0], cum[:-1]]) * (t1 - t0) + t0
    ends = cum * (t1 - t0) + t0

    fade_in = clamp((t - (t0 - 0.08)) / 0.14)
    fade_out = clamp(((t1 + 0.26) - t) / 0.18)
    a = min(fade_in, fade_out)
    if a <= 0:
        return img

    f = font("semi", 29)
    # layout words into lines
    lines, cur, cur_w = [], [], 0.0
    max_w = W - 2 * 34
    d0 = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    space = d0.textlength(" ", font=f)
    for i, wd in enumerate(words):
        wl = d0.textlength(wd, font=f)
        if cur and cur_w + space + wl > max_w:
            lines.append(cur)
            cur, cur_w = [], 0.0
        if cur:
            cur_w += space
        cur.append((i, wd, wl))
        cur_w += wl
    if cur:
        lines.append(cur)

    lh = 38
    pad_x, pad_y = 22, 13
    block_w = max(sum(wl for _, _, wl in ln) + space * (len(ln) - 1) for ln in lines)
    bw = int(block_w) + pad_x * 2
    bh = lh * len(lines) + pad_y * 2 - 6
    lay = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    ld.rounded_rectangle([0, 0, bw - 1, bh - 1], radius=16, fill=(7, 9, 14, 196))
    ld.rounded_rectangle([0, 0, bw - 1, bh - 1], radius=16, outline=(255, 255, 255, 26), width=1)

    for li, ln in enumerate(lines):
        lw = sum(wl for _, _, wl in ln) + space * (len(ln) - 1)
        x = (bw - lw) / 2
        y = pad_y + li * lh - 4
        for i, wd, wl in ln:
            spoken = t >= starts[i] - 0.02
            speaking = starts[i] - 0.02 <= t <= ends[i] + 0.04
            col = (249, 251, 255, 255) if spoken else (128, 138, 156, 235)
            if speaking:
                col = (YELLOW[0], YELLOW[1], YELLOW[2], 255)
            ld.text((x, y), wd, font=f, fill=col)
            x += wl + space

    veil = cap_scrim()
    if a < 0.999:
        veil = veil.copy()
        veil.putalpha(veil.getchannel("A").point(lambda v: int(v * a)))
        lay.putalpha(lay.getchannel("A").point(lambda v: int(v * a)))
    img.alpha_composite(veil, (0, H - veil.height))
    img.alpha_composite(lay, (int((W - bw) / 2), int(H - 34 - bh)))


def draw_hud(img, t, idx, key):
    img.alpha_composite(top_scrim())
    img.alpha_composite(watermark(), (16, 14))
    label, rgb = SC.CHAPTERS[key]
    pill = chapter_pill(idx + 1, label, rgb)
    img.alpha_composite(pill, (W - pill.width - 12, 12))
    # progress bar
    p = clamp(t / TOTAL)
    d = ImageDraw.Draw(img)
    d.rectangle([0, H - 4, W, H], fill=(255, 255, 255, 0))
    d.rectangle([0, H - 4, int(W * p), H], fill=(255, 255, 255, 0))
    bar = Image.new("RGBA", (W, 4), (255, 255, 255, 22))
    bd = ImageDraw.Draw(bar)
    for x in range(max(1, int(W * p))):
        f = x / W
        bd.line([(x, 0), (x, 3)], fill=(int(lerp(247, 120, f)), int(lerp(216, 255, f)), int(lerp(74, 200, f)), 235))
    img.alpha_composite(bar, (0, H - 4))


def chapter_at(t):
    """Gaps between chapters belong to the chapter that just started; the tail
    before the first cue belongs to the first chapter (never a blank frame)."""
    idx = 0
    for i, tl in enumerate(TIMELINE):
        if t >= tl["start"] - 0.001:
            idx = i
    return idx, TIMELINE[idx]


# ------------------------------------------------------------------ frame
def compose(t):
    idx, tl = chapter_at(t)
    key = tl["key"]
    ch = CHAPTERS[key]
    st = max(0.0, t - tl["start"])

    bg = base_plate().copy()
    img = bg
    ctx = {
        "t": st, "img": img, "dur": tl["dur"], "key": key, "stage": None,
        "accent": SC.CHAPTERS[key][1],
        "s": [(s["t0"] + tl["audio_off"], s["t1"] + tl["audio_off"]) for s in ch["sentences"]],
    }
    scenes.SCENES[key](ctx)

    # scene entrance: soft fade (0.26 s) so cuts feel intentional
    if st < 0.26 and idx > 0:
        veil = Image.new("RGBA", (W, H), (6, 7, 12, int(255 * (1 - st / 0.26))))
        img.alpha_composite(veil)
    # accent sweep on chapter change
    if 0 <= st < 0.5 and idx > 0:
        sp = ease_out_cubic(st / 0.5)
        sweep = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sweep)
        x = -260 + sp * (W + 520)
        rgb = SC.CHAPTERS[key][1]
        sd.polygon([(x, 0), (x + 110, 0), (x + 20, H), (x - 90, H)], fill=c(rgb, 26))
        sd.polygon([(x + 118, 0), (x + 130, 0), (x + 40, H), (x + 28, H)], fill=c(rgb, 40))
        img.alpha_composite(sweep.filter(ImageFilter.GaussianBlur(6)))

    draw_hud(img, t, idx, key)
    draw_captions(img, t, DATA["captions"])

    # fade in from black at the very start, out at the end
    fade = 1.0
    if t < 0.4:
        fade = t / 0.4
    if t > TOTAL - 1.0:
        fade = min(fade, max(0.0, (TOTAL - t) / 1.0))

    arr = np.asarray(img.convert("RGB"), dtype=np.int16)
    arr = grain(arr, t)
    if fade < 1.0:
        arr = (arr.astype(np.float32) * fade).astype(np.uint8)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def render_frame(args):
    i, path = args
    compose(i / FPS).save(path, "PNG", compress_level=1)
    return i


# ------------------------------------------------------------------ audio
def build_audio(path):
    from audio import write_mix
    write_mix(path, DATA)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", type=int, default=0)
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--workers", type=int, default=os.cpu_count() or 2)
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--preview-dir", default="")
    args = ap.parse_args()

    n_frames = int(TOTAL * FPS) + 1
    if args.frames:
        n_frames = min(n_frames, args.frames)

    if args.preview_dir:
        os.makedirs(args.preview_dir, exist_ok=True)
        for t in np.arange(args.start, args.start + n_frames / FPS, 1.0 / FPS):
            compose(float(t)).save(os.path.join(args.preview_dir, f"f{int(t*FPS):05d}.png"))
        print("preview frames ->", args.preview_dir)
        return

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="js28-")
    jobs = [(i, os.path.join(tmp, f"f{i:05d}.png")) for i in range(n_frames)]
    print(f"[render] {n_frames} frames, {TOTAL:.2f}s -> {tmp}", flush=True)
    with Pool(args.workers) as pool:
        for k, _ in enumerate(pool.imap_unordered(render_frame, jobs, chunksize=3)):
            if k % 120 == 0:
                print(f"   {k}/{n_frames}", flush=True)

    wav = os.path.join(tmp, "mix.wav")
    build_audio(wav)
    print("[render] encoding", flush=True)
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.run([
        ff, "-y", "-hide_banner", "-loglevel", "error",
        "-framerate", str(FPS), "-i", os.path.join(tmp, "f%05d.png"),
        "-i", wav,
        "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-profile:v", "high", "-level", "4.1",
        "-pix_fmt", "yuv420p", "-x264-params", "keyint=60:min-keyint=30:scenecut=0",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-t", f"{TOTAL:.3f}", "-movflags", "+faststart", args.out,
    ], check=True)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"[render] done -> {args.out} ({os.path.getsize(args.out)/1e6:.1f} MB)", flush=True)


if __name__ == "__main__":
    main()
