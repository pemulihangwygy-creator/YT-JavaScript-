#!/usr/bin/env python3
"""1280x720 thumbnail in the same visual language as the video."""
from __future__ import annotations

import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from components import cooler_layer, cpu_layer, heat_plume  # noqa: E402
from theme import (CYAN, GOOD, HOT, INK, INK_2, YELLOW, c, canvas, font, glass, grain,  # noqa: E402
                   paste, paste_c, radial, text_layer, vgrad, W as VW, H as VH)

W, H = 1280, 720
OUT = os.path.join(os.path.dirname(HERE), "output", "thumbnail-1280x720.png")


def main():
    img = vgrad((W, H), [(0.0, (12, 13, 21)), (0.55, (16, 18, 30)), (1.0, (7, 8, 13))])
    d = canvas(img)
    # grid
    for y in range(0, H + 64, 64):
        d.line([(0, y), (W, y)], fill=c((60, 70, 130), 18), width=1)
    for x in range(0, W + 64, 64):
        d.line([(x, 0), (x, H)], fill=c((60, 70, 130), 14), width=1)
    img.alpha_composite(radial((W, H), (930, 380), 560, HOT, falloff=1.7, strength=0.30))
    img.alpha_composite(radial((W, H), (330, 300), 520, YELLOW, falloff=2.2, strength=0.07))

    # hardware right
    cpu = cpu_layer(size=340, temp=0.9, label="CPU")
    paste_c(img, cpu, (952, 470))
    cool = cooler_layer(width=340, height=300, fan_angle=18, hot=0.86, rpm="MAX", fan_pct=1.0)
    paste_c(img, cool, (952, 236), rot=-7)
    d = canvas(img)
    img.alpha_composite(heat_plume(280, 200, 1.4, temp=0.8, count=14, seed=11), (812, 392))

    # kicker
    pill_w = 330
    d.rounded_rectangle([64, 48, 64 + pill_w, 108], radius=30, fill=c((176, 28, 22), 240),
                        outline=c((255, 200, 140), 220), width=3)
    d.text((88, 62), "TANPA PASTA TERMAL", font=font("bold", 26), fill=c((255, 240, 228)))

    # headline
    paste(img, text_layer("APA YANG", "bebas", 118, INK, shadow=8), (62, 132))
    paste(img, text_layer("TERJADI?", "bebas", 118, YELLOW, shadow=8), (62, 232))
    paste(img, text_layer("di bawah cooler CPU", "med", 38, INK_2), (66, 352))

    # stat chips
    card, pad = glass((330, 104), radius=18, fill=(38, 16, 13), alpha=242, border=HOT,
                      border_a=210, glow_rgb=HOT, glow_a=110)
    img.alpha_composite(card, (62 - pad, 424 - pad))
    d = canvas(img)
    d.text((84, 438), "100°C", font=font("bebas", 66), fill=c((255, 196, 176)))
    d.text((84, 502), "THERMAL TRIP · CLOCK TURUN", font=font("bold", 15), fill=c((255, 214, 190)))

    card2, pad2 = glass((330, 104), radius=18, fill=(12, 38, 30), alpha=242, border=GOOD,
                        border_a=200, glow_rgb=GOOD, glow_a=90)
    img.alpha_composite(card2, (62 - pad2, 546 - pad2))
    d = canvas(img)
    d.text((84, 556), "+16°C", font=font("bebas", 62), fill=c(GOOD))
    d.text((248, 566), "77,5° vs 93,6°", font=font("bold", 20), fill=c((206, 255, 226)))
    d.text((248, 594), "data uji lab", font=font("med", 16), fill=c(INK_2))

    # channel watermark, bottom-right
    f_badge = font("xbold", 20)
    f_name = font("bold", 28)
    tw = int(d.textlength("JavaScript-28", font=f_name))
    x0 = W - 40 - (tw + 56)
    d.rounded_rectangle([x0 - 10, 630, W - 30, 690], radius=14, fill=c((10, 12, 18), 200),
                        outline=c((255, 255, 255), 60), width=2)
    d.rounded_rectangle([x0 + 2, 642, x0 + 44, 684], radius=9, fill=c(YELLOW))
    d.text((x0 + 11, 647), "JS", font=f_badge, fill=c((26, 22, 8)))
    d.text((x0 + 54, 644), "JavaScript-28", font=f_name, fill=c((255, 255, 255)))

    import numpy as np
    rng = np.random.default_rng(5)
    arr = np.asarray(img.convert("RGB"), dtype=np.int16) + rng.normal(0, 3.5, (H, W, 1)).repeat(3, axis=2).astype(np.int16)
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB").save(OUT, quality=95)
    print("thumbnail ->", OUT)


if __name__ == "__main__":
    main()
