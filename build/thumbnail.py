#!/usr/bin/env python3
"""1280x720 clickbait-but-clean thumbnail in the video's visual language."""
from __future__ import annotations

import os

from PIL import Image, ImageDraw, ImageFilter

from components import cooler_layer, cpu_layer
from theme import (ACCENT, ACCENT_2, ACCENT_3, ACCENT_4, c, font, mix, radial_rgb,
                   text_layer, vgradient, W as VW, H as VH)

W, H = 1280, 720
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "output",
                   "thumbnail-1280x720.png")


def main():
    bg = vgradient([(10, 11, 19), (14, 16, 27), (6, 7, 12)]).resize((W, H)).convert("RGBA")
    d = ImageDraw.Draw(bg)
    # grid
    off = 0
    for y in range(0, H + 64, 64):
        d.line([(0, y), (W, y)], fill=c((60, 70, 130), 20), width=1)
    for x in range(0, W + 64, 64):
        d.line([(x, 0), (x, H)], fill=c((60, 70, 130), 16), width=1)
    # hot glow behind the hardware
    bg.alpha_composite(radial_rgb((W, H), (930, 400), 520, (255, 96, 52), falloff=1.7, strength=0.34))

    # hardware on the right: CPU + cooler above it with a heat wash
    cpu = cpu_layer(size=330, temp=0.86, label="CPU", pulse_t=0)
    bg.alpha_composite(cpu, (int(950 - cpu.width / 2), int(452 - cpu.height / 2 + 20)))
    cool = cooler_layer(width=330, height=290, fan_angle=18, hot=0.85, fan_rpm_label="MAX")
    cool = cool.rotate(-8, resample=Image.BICUBIC, expand=True)
    bg.alpha_composite(cool, (int(950 - cool.width / 2), int(232 - cool.height / 2)))
    d = ImageDraw.Draw(bg)

    # badge
    d.rounded_rectangle([64, 52, 300, 116], radius=14, fill=c((186, 38, 28), 255),
                        outline=c((255, 206, 130), 220), width=3)
    d.text((78, 62), "TANPA PASTA", font=font("bebas", 46), fill=c((255, 246, 232), 255))
    # headline
    l1 = text_layer("APA YANG", "bebas", 132, (238, 243, 250), spacing=0.94, shadow=8)
    l2 = text_layer("TERJADI?", "bebas", 132, ACCENT, spacing=0.94, shadow=8)
    bg.alpha_composite(l1, (60, 152))
    bg.alpha_composite(l2, (60, 272))
    l3 = text_layer("CPU tanpa pasta termal", "med", 40, (168, 178, 196))
    bg.alpha_composite(l3, (66, 420))
    # stat chips
    d = ImageDraw.Draw(bg)
    d.rounded_rectangle([64, 500, 330, 574], radius=12, fill=c((60, 18, 14), 240),
                        outline=c(ACCENT_3, 210), width=3)
    d.text((82, 512), "100°C", font=font("bebas", 52), fill=c((255, 196, 176), 255))
    d.text((214, 530), "TRIP", font=font("bold", 22), fill=c((255, 214, 190), 240))
    d.rounded_rectangle([64, 586, 470, 660], radius=12, fill=c((14, 40, 32), 240),
                        outline=c(ACCENT_4, 200), width=3)
    d.text((82, 594), "BEDA 16°C", font=font("bebas", 52), fill=c(ACCENT_4, 255))
    d.text((300, 614), "77,5° vs 93,6°", font=font("bold", 20), fill=c((200, 255, 220), 235))

    # channel watermark, bottom-right corner (clear of the headline)
    f_badge = font("xbold", 19)
    f_name = font("bold", 27)
    tw = int(d.textlength("JavaScript-28", font=f_name))
    x0 = W - 44 - (tw + 54)
    d.rounded_rectangle([x0 - 8, 636, W - 34, 690], radius=13, fill=c((11, 13, 20), 190),
                        outline=c((255, 255, 255), 60), width=2)
    d.rounded_rectangle([x0 + 2, 646, x0 + 46, 690], radius=9, fill=c(ACCENT, 255))
    d.text((x0 + 12, 652), "JS", font=f_badge, fill=c((22, 20, 8), 255))
    d.text((x0 + 56, 650), "JavaScript-28", font=f_name, fill=c((255, 255, 255), 255))

    bg.convert("RGB").save(OUT, quality=94)
    print("thumbnail ->", OUT)


if __name__ == "__main__":
    main()
