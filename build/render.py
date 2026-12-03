#!/usr/bin/env python3
"""Render the JavaScript-28 explainer to a 720x1280 MP4 (H.264 + AAC)."""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from functools import lru_cache
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from theme import (ACCENT, ACCENT_2, H, INK, INK_DIM, W, c, clamp, ease_out_cubic, font,
                   radial_rgb, scrim, temp_color)
import scenes
import timeline

FPS = 30
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "output",
                   "javascript28-pasta-termal-720x1280.mp4")

# ---------------------------------------------------------------- background
@lru_cache(maxsize=1)
def background():
    """Deep base gradient + faint vignette + soft top glow."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    t = (yy / H)[..., None]
    top = np.array([10, 11, 18], dtype=np.float32)
    mid = np.array([13, 15, 25], dtype=np.float32)
    bot = np.array([6, 7, 12], dtype=np.float32)
    f = np.clip(t * 2, 0, 1)
    base = top + (mid - top) * f
    f2 = np.clip((t - 0.5) * 2, 0, 1)
    base = base + (bot - mid) * f2
    # soft light from the top
    d = np.sqrt((xx - W * 0.5) ** 2 + (yy - H * 0.22) ** 2) / 620.0
    glow = np.clip(1 - d, 0, 1) ** 2.2
    base = base + glow[..., None] * np.array([26, 26, 40], dtype=np.float32) * 0.55
    # vignette
    dv = np.sqrt((xx - W / 2) ** 2 + (yy - H / 2) ** 2) / 780.0
    vig = np.clip(1 - dv, 0, 1) ** 1.6
    base = base * (0.55 + 0.45 * vig[..., None])
    return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB").convert("RGBA")


@lru_cache(maxsize=1)
def noise_layers():
    rng = np.random.default_rng(28)
    a = (rng.normal(0, 5.2, (H, W, 1))).repeat(3, axis=2)
    b = (rng.normal(0, 5.2, (H, W, 1))).repeat(3, axis=2)
    return a, b


@lru_cache(maxsize=1)
def top_scrim():
    return scrim(W, 210, max_alpha=105, power=1.7)


@lru_cache(maxsize=1)
def bottom_scrim():
    return scrim(W, 420, max_alpha=225, power=1.25, from_top=False)


@lru_cache(maxsize=1)
def watermark():
    """Channel wordmark for the top-left corner."""
    pad = 26
    d0 = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    f_badge = font("xbold", 17)
    f_name = font("bold", 25)
    badge = "JS"
    name = timeline.CHANNEL
    bw = int(d0.textlength(badge, font=f_badge)) + 18
    nw = int(d0.textlength(name, font=f_name))
    total = bw + 10 + nw
    w, h = total + pad * 2, 56
    img = Image.new("RGBA", (w + 8, h + 8), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # drop shadow + glass panel
    d.rounded_rectangle([pad - 8, 8, pad + total + 10, 8 + h], radius=14, fill=c((0, 0, 0), 110))
    d.rounded_rectangle([pad, 4, pad + total + 2, 4 + h], radius=13, fill=c((11, 13, 20), 170),
                        outline=c((255, 255, 255), 42), width=1)
    # JS badge
    bx, by = pad + 9, 4 + (h - 30) // 2
    d.rounded_rectangle([bx, by, bx + bw, by + 30], radius=8, fill=c(ACCENT, 255))
    d.text((bx + 9, by + 4), badge, font=f_badge, fill=c((22, 20, 8), 255))
    # gradient-ish name text
    d.text((bx + bw + 10, 4 + (h - 34) // 2), name, font=f_name, fill=c((255, 255, 255), 255))
    return img


@lru_cache(maxsize=1)
def progress_bar_track():
    img = Image.new("RGBA", (W, 4), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 3], fill=c((255, 255, 255), 26))
    return img


# ---------------------------------------------------------------- captions
def draw_captions(img, t):
    cap = None
    for start, end, text in timeline.CAPTIONS:
        if start <= t <= end:
            cap = (start, end, text)
            break
    if not cap:
        return img
    start, end, text = cap
    fade_in = clamp((t - start) / 0.16)
    fade_out = clamp((end - t) / 0.16)
    a = min(fade_in, fade_out)
    # full-frame veil so captions always sit on darkness
    veil = bottom_scrim()
    if a < 0.999:
        veil = veil.copy()
        veil.putalpha(veil.getchannel("A").point(lambda v: int(v * a)))
    img.alpha_composite(veil, (0, H - veil.height))

    f = font("semi", 30)
    from theme import wrap
    lines_txt = wrap(text, f, W - 92, spacing=8)
    d0 = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    box = d0.multiline_textbbox((0, 0), lines_txt, font=f, spacing=9)
    tw, th = box[2] - box[0], box[3] - box[1]
    pad_x, pad_y = 22, 13
    lay = Image.new("RGBA", (int(tw + pad_x * 2), int(th + pad_y * 2)), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle([0, 0, lay.width - 1, lay.height - 1], radius=15, fill=c((8, 10, 16), 185))
    d.multiline_text((pad_x, pad_y - box[1]), lines_txt, font=f, fill=c((244, 247, 252), 255),
                     spacing=9, align="center")
    if a < 0.999:
        lay.putalpha(lay.getchannel("A").point(lambda v: int(v * a)))
    x = (W - lay.width) // 2
    y = 1046 - lay.height + int((1 - fade_in) * 12)
    img.alpha_composite(lay, (x, y))
    return img


# ---------------------------------------------------------------- frame
def compose(t: float) -> Image.Image:
    bg = background().copy()
    # scene
    for key, start, dur in timeline.SCENES:
        if start - 0.0001 <= t < start + dur - 0.0001 or (key == timeline.SCENES[-1][0] and t >= start):
            scene_fn = scenes.SCENES[key]
            st = t - start
            layer = scene_fn(st, dur)
            if layer is not None:
                k = clamp(st / 0.28) if st < 0.28 else 1.0
                if k < 0.999:
                    layer = layer.copy()
                    layer.putalpha(layer.getchannel("A").point(lambda v: int(v * k)))
                bg.alpha_composite(layer)
            break

    bg.alpha_composite(top_scrim())
    # watermark: top-left
    bg.alpha_composite(watermark(), (30, 26))

    draw_captions(bg, t)

    # progress bar
    total = sum(s[2] for s in timeline.SCENES)
    p = clamp(t / total)
    bg.alpha_composite(progress_bar_track(), (0, H - 4))
    if p > 0:
        bar = Image.new("RGBA", (max(1, int(W * p)), 3), (0, 0, 0, 0))
        bd = ImageDraw.Draw(bar)
        for x in range(bar.width):
            f = x / max(1, bar.width)
            col = (int(247 - 40 * f), int(216 - 60 * f), int(74 + 120 * f))
            bd.line([(x, 0), (x, 3)], fill=(*col, 235))
        bg.alpha_composite(bar, (0, H - 4))

    # film grain (two noise patterns alternating at 15 Hz feel)
    noise = noise_layers()[int(t * 15) % 2]
    arr = np.asarray(bg.convert("RGB"), dtype=np.int16) + noise
    total_dur = sum(s[2] for s in timeline.SCENES)
    end_fade = clamp((total_dur - t) / 0.9)
    if end_fade < 1.0:
        arr = arr * end_fade
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def render_frame(args):
    idx, path = args
    t = idx / FPS
    compose(t).save(path, format="PNG", compress_level=1)
    return idx


# ---------------------------------------------------------------- audio
def build_audio(path, total):
    from audio import write_audio
    write_audio(path, total)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", type=int, default=0, help="render only N frames (preview)")
    ap.add_argument("--workers", type=int, default=os.cpu_count() or 2)
    ap.add_argument("--from-scratch", action="store_true")
    ap.add_argument("--out", default=OUT)
    args = ap.parse_args()

    total = sum(s[2] for s in timeline.SCENES)
    n_frames = int(total * FPS) + 1
    if args.frames:
        n_frames = min(n_frames, args.frames)

    tmp = tempfile.mkdtemp(prefix="js28-frames-")
    print(f"[render] {n_frames} frames @ {FPS}fps -> {tmp}", flush=True)
    jobs = [(i, os.path.join(tmp, f"f{i:05d}.png")) for i in range(n_frames)]
    with Pool(args.workers) as pool:
        for k, _ in enumerate(pool.imap_unordered(render_frame, jobs, chunksize=4)):
            if k % 90 == 0:
                print(f"  {k}/{n_frames}", flush=True)

    audio_path = os.path.join(tmp, "mix.wav")
    build_audio(audio_path, total)
    print("[render] encoding", flush=True)

    import imageio_ffmpeg
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [
        ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
        "-framerate", str(FPS), "-i", os.path.join(tmp, "f%05d.png"),
        "-i", audio_path,
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-profile:v", "high", "-level", "4.1", "-pix_fmt", "yuv420p",
        "-x264-params", "keyint=60:min-keyint=30:scenecut=0",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-t", f"{total:.3f}", "-movflags", "+faststart",
        args.out,
    ]
    subprocess.run(cmd, check=True)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"[render] done -> {args.out} ({os.path.getsize(args.out)/1e6:.1f} MB)", flush=True)


if __name__ == "__main__":
    main()
