"""Hardware props: IHS, tower cooler, thermal paste, die, heat and flow FX.

All props are drawn as RGBA layers in screen space so scenes can move, scale and
fade them independently. Light comes from the top-left in every prop.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from theme import (canvas,CYAN, GOOD, HOT, INK, INK_2, INK_3, MINT, VIOLET, YELLOW, c, clamp,
                   ease_out_cubic, font, glow, lerp, mix, paste_c, radial, shade,
                   temp_color, text_layer)

LIGHT = (-0.55, -0.85)  # top-left


# ------------------------------------------------------------------ helpers
def brushed_plate(w, h, base_rgb, hot=0.0, radius=12, grit=1.0, rng_seed=3):
    """Metal plate with vertical sheen + micro scratches (used for IHS, blocks)."""
    rng = np.random.default_rng(rng_seed)
    arr = np.zeros((h, w, 3), np.float32)
    xs = np.linspace(0, 1, w)[None, :]
    # cylindrical sheen
    sheen = 0.62 + 0.55 * np.exp(-((xs - 0.30) ** 2) / 0.045) + 0.22 * np.exp(-((xs - 0.78) ** 2) / 0.09)
    for ch in range(3):
        arr[..., ch] = base_rgb[ch] * sheen
    # fine horizontal machining lines
    lines = rng.normal(0, 7 * grit, (h, 1, 1))
    arr = arr + lines
    if hot > 0:
        hc = np.array(temp_color(hot), np.float32)
        arr = arr * (1 - 0.55 * hot) + hc * (0.55 * hot)
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], radius=radius, fill=255)
    img.putalpha(mask)
    return img


def bevel(img, rgb_hi=(255, 255, 255, 70), rgb_lo=(0, 0, 0, 120), w=2):
    d = canvas(img)
    W_, H_ = img.size
    d.line([(3, 2), (W_ - 3, 2)], fill=rgb_hi, width=w)
    d.line([(3, H_ - 2), (W_ - 3, H_ - 2)], fill=rgb_lo, width=w)
    return img


# ------------------------------------------------------------------ CPU package
def cpu_layer(size=300, temp=0.15, label="CPU", t=0.0, alpha=255, show_pins=True,
              show_die=False, tint_alpha=1.0, show_readout=True):
    pad = int(size * 0.22)
    S = size + pad * 2
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    o = pad
    ht = temp_color(temp)
    # heat bloom underneath
    img.alpha_composite(radial((S, S), (S / 2, S / 2), size * (0.95 + 0.1 * temp), ht,
                               falloff=1.8, strength=(0.16 + 0.52 * temp) * tint_alpha))
    d = canvas(img)
    # substrate + pins
    sub = int(size * 0.055)
    d.rounded_rectangle([o - sub, o - sub, o + size + sub, o + size + sub], radius=int(size * 0.09),
                        fill=c((24, 30, 34)))
    if show_pins:
        step = max(8, int(size * 0.042))
        gold = (206, 174, 96)
        n = int((size + sub * 2) // step)
        for i in range(n + 1):
            p = o - sub + 6 + i * step
            if p > o + size + sub - 4:
                break
            for yy in (o - sub + 4, o + size + sub - 4):
                d.rectangle([p, yy - 2, p + step * 0.52, yy + 2], fill=c(shade(gold, 0.85)))
            for xx in (o - sub + 4, o + size + sub - 4):
                d.rectangle([xx - 2, p, xx + 2, p + step * 0.52], fill=c(shade(gold, 0.85)))
    # IHS
    ihs = brushed_plate(size, size, (150, 158, 172), hot=temp * tint_alpha, radius=int(size * 0.052),
                        rng_seed=int(size))
    img.alpha_composite(ihs, (o, o))
    d = canvas(img)
    d.rounded_rectangle([o, o, o + size, o + size], radius=int(size * 0.052), outline=(22, 26, 32, 210),
                        width=max(2, size // 110))
    d.rounded_rectangle([o + size * 0.035, o + size * 0.035, o + size * 0.965, o + size * 0.965],
                        radius=int(size * 0.04), outline=(232, 238, 248, 32), width=1)
    # alignment notch + engraving
    d.polygon([(o + size * 0.06, o + size * 0.94), (o + size * 0.16, o + size * 0.94),
               (o + size * 0.06, o + size * 0.84)], fill=(226, 188, 92, 220))
    f1 = font("bebas", int(size * 0.17))
    # engraved readout plate keeps the number readable on brushed metal
    if show_readout:
        pw, ph = size * 0.44, size * 0.215
        plate = Image.new("RGBA", (int(pw), int(ph)), (0, 0, 0, 0))
        pd = canvas(plate)
        pd.rounded_rectangle([0, 0, int(pw) - 1, int(ph) - 1], radius=int(ph * 0.28),
                             fill=c((18, 22, 30), 120 + int(70 * temp)))
        img.alpha_composite(plate, (int(o + size * 0.5 - pw / 2), int(o + size * 0.285)))
        d = canvas(img)
        tcol = mix((246, 250, 255), ht, 0.72)
        draw_shadow_text(d, (o + size * 0.5, o + size * 0.385), f"{int(lerp(34, 102, temp))}°", f1,
                         c(tcol, 255), shadow=(8, 10, 14, 150))
    f2 = font("semi", int(size * 0.072))
    draw_shadow_text(d, (o + size * 0.5, o + size * 0.625), label, f2, (34, 40, 50, 252),
                     shadow=(255, 255, 255, 46))
    f3 = font("med", int(size * 0.045))
    d.text((o + size * 0.5, o + size * 0.71), "LGA1700 · 8C/16T", font=f3, fill=(58, 64, 76, 190), anchor="mm")
    if show_die:
        ds = size * 0.42
        dd = canvas(img)
        dd.rounded_rectangle([o + size * 0.29, o + size * 0.29, o + size * 0.29 + ds, o + size * 0.29 + ds],
                             radius=6, fill=c(mix((46, 52, 66), ht, 0.5), 255),
                             outline=(190, 200, 216, 120), width=2)
    if alpha < 255:
        img.putalpha(img.getchannel("A").point(lambda v: int(v * alpha / 255)))
    return img


def draw_shadow_text(d, xy, text, fnt, rgb, shadow=(0, 0, 0, 90), off=2, anchor="mm"):
    d.text((xy[0] + off, xy[1] + off), text, font=fnt, fill=shadow, anchor=anchor)
    d.text(xy, text, font=fnt, fill=c(rgb), anchor=anchor)


# ------------------------------------------------------------------ fan
def fan_layer(size, angle=0.0, hot=0.0, blades=7, frame=True, motion=0.0):
    pad = int(size * 0.10)
    S = size + pad * 2
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = canvas(img)
    cx = cy = S / 2
    r = size / 2
    if frame:
        d.ellipse([cx - r - pad * 0.55, cy - r - pad * 0.55, cx + r + pad * 0.55, cy + r + pad * 0.55],
                  fill=(20, 23, 31, 245), outline=(62, 68, 84, 255), width=max(2, pad // 4))
        d.ellipse([cx - r - 2, cy - r - 2, cx + r + 2, cy + r + 2], fill=(11, 13, 19, 255),
                  outline=(36, 40, 52, 255), width=2)
    # blades with per-blade shading
    blade = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    bd = ImageDraw.Draw(blade)
    for i in range(blades):
        a0 = math.radians(angle + i * 360 / blades)
        pts, inner = [], []
        for k in range(8):
            aa = a0 + math.radians(k * 8.5)
            rr = r * (0.26 + 0.70 * (k / 7))
            pts.append((cx + rr * math.cos(aa), cy + rr * math.sin(aa)))
        for k in range(7, -1, -1):
            aa = a0 + math.radians(16 + k * 6.0)
            rr = r * (0.26 + 0.64 * (k / 7))
            inner.append((cx + rr * math.cos(aa), cy + rr * math.sin(aa)))
        face = mix((196, 206, 224), (120, 130, 150), (i % 2) * 0.55)
        bd.polygon(pts + inner, fill=c(face, 232))
        bd.line(pts, fill=(244, 250, 255, 120), width=2)
        bd.line(inner, fill=(40, 46, 60, 120), width=2)
    if motion:
        blade = blade.filter(ImageFilter.GaussianBlur(motion))
    img.alpha_composite(blade)
    d = canvas(img)
    # hub
    hr = r * 0.235
    d.ellipse([cx - hr, cy - hr, cx + hr, cy + hr], fill=(38, 43, 55), outline=(104, 112, 130), width=3)
    d.ellipse([cx - hr * 0.62, cy - hr * 0.62, cx + hr * 0.62, cy + hr * 0.62],
              fill=c(mix((150, 158, 176), (196, 204, 220), 0.4)))
    d.arc([cx - hr * 0.62, cy - hr * 0.62, cx + hr * 0.62, cy + hr * 0.62], 200, 330,
          fill=(255, 255, 255, 110), width=2)
    return img


# ------------------------------------------------------------------ tower cooler
def cooler_layer(width=420, height=380, fan_angle=0.0, hot=0.2, rpm=None, alpha=255,
                 fan_pct=1.0, pipes=4, label=None):
    """Top-down tower air cooler: base, heatpipes, fin stack, mounted fan, clips."""
    pad = 62
    w, h = width + pad * 2, height + pad * 2
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = canvas(img)
    cx = pad + width / 2
    base_h = int(height * 0.115)
    base_y = pad + height - base_h - 6
    fin_top = pad + int(height * 0.06)
    fin_bot = base_y + 4

    # ambient shadow of the tower
    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    canvas(sh).rounded_rectangle([cx - width / 2 - 6, fin_top + 10, cx + width / 2 + 6, base_y + 26],
                                         radius=18, fill=(0, 0, 0, 130))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)))

    # heatpipes (behind fins)
    for i in range(pipes):
        px = cx - width * 0.30 + i * (width * 0.60 / max(1, pipes - 1))
        pw = max(10, int(width * 0.042))
        ph = int(base_y - fin_top + 22)
        pipe = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
        pd = ImageDraw.Draw(pipe)
        for g in range(ph):
            f = g / ph
            col = mix(shade((188, 126, 84), 0.85), (246, 206, 164), 0.35 + 0.45 * math.sin(f * 2.6))
            pd.line([(0, g), (pw, g)], fill=c(col), width=1)
        pd.line([(2, 0), (2, ph)], fill=(255, 236, 208, 120), width=2)
        pd.line([(pw - 3, 0), (pw - 3, ph)], fill=(92, 56, 32, 150), width=2)
        m = Image.new("L", pipe.size, 0)
        ImageDraw.Draw(m).rounded_rectangle([0, 0, pw - 1, ph - 1], radius=pw // 2, fill=255)
        pipe.putalpha(m)
        img.alpha_composite(pipe, (int(px - pw / 2), fin_top - 10))
    d = canvas(img)

    # fin stack
    d.rounded_rectangle([cx - width / 2 + 6, fin_top, cx + width / 2 - 6, fin_bot], radius=10,
                        fill=c((56, 62, 76)))
    n = max(13, int(width / 24))
    span = width - 46
    for i in range(n):
        fx = cx - span / 2 + i * (span / (n - 1))
        face = mix((170, 180, 198), (96, 104, 122), 0.18 + 0.30 * ((i * 7) % 5) / 4)
        d.rounded_rectangle([fx - 5, fin_top + 4, fx + 5, fin_bot - 4], radius=3, fill=c(face))
        d.line([(fx - 4, fin_top + 8), (fx - 4, fin_bot - 8)], fill=(236, 244, 255, 80), width=1)
        d.line([(fx + 4, fin_top + 8), (fx + 4, fin_bot - 8)], fill=(28, 32, 42, 90), width=1)
    # heat wash over the stack
    if hot > 0.02:
        tint = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(tint).rounded_rectangle([cx - width / 2 + 10, fin_top + 8, cx + width / 2 - 10, fin_bot - 2],
                                               radius=8, fill=c(temp_color(min(0.95, hot + 0.18)),
                                                                int(20 + 92 * hot)))
        img.alpha_composite(tint.filter(ImageFilter.GaussianBlur(10)))
        d = canvas(img)
    # top edge highlight
    d.line([(cx - width / 2 + 14, fin_top + 2), (cx + width / 2 - 14, fin_top + 2)],
           fill=(240, 248, 255, 60), width=2)

    # retention clips
    for sx in (-1, 1):
        bx = cx + sx * (width / 2 - 2)
        d.rounded_rectangle([bx - 7, fin_top + 26, bx + 7, fin_bot + 12], radius=6, fill=c((44, 48, 60)),
                            outline=(104, 112, 132, 255), width=2)

    # copper base with mounting screws
    base = brushed_plate(int(width), base_h, (208, 148, 100), hot=hot * 0.55, radius=9, rng_seed=12)
    img.alpha_composite(base, (int(cx - width / 2), int(base_y)))
    d = canvas(img)
    d.rounded_rectangle([cx - width / 2, base_y, cx + width / 2, base_y + base_h], radius=9,
                        outline=(56, 38, 26, 190), width=2)
    for sx in (-1, 1):
        for sy in (base_y + base_h * 0.26, base_y + base_h * 0.74):
            sx0 = cx + sx * (width / 2 - 16)
            d.ellipse([sx0 - 7, sy - 7, sx0 + 7, sy + 7], fill=(66, 70, 84), outline=(140, 148, 166, 255), width=2)
            d.line([(sx0 - 4, sy), (sx0 + 4, sy)], fill=(34, 38, 48, 255), width=2)
            d.line([(sx0, sy - 4), (sx0, sy + 4)], fill=(34, 38, 48, 255), width=2)

    # fan
    if fan_pct > 0:
        fr = width * (0.30 + 0.03 * fan_pct)
        fcy = fin_top + (fin_bot - fin_top) * 0.47
        motion = 0.0
        fan = fan_layer(int(fr * 2), fan_angle, hot, motion=motion)
        img.alpha_composite(fan, (int(cx - fr - fan.width / 2 + fr), int(fcy - fr - fan.height / 2 + fr)))
        d = canvas(img)
        # screw corners
        for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            px = cx + sx * fr * 0.86
            py = fcy + sy * fr * 0.86
            d.ellipse([px - 4, py - 4, px + 4, py + 4], fill=(120, 128, 146, 220))
        if rpm:
            lay = text_layer(rpm, "bebas", int(fr * 0.34), (255, 255, 255))
            px = cx + fr * 0.52
            py = fcy - lay.height / 2
            d.rounded_rectangle([px - 7, py - 2, px + lay.width + 5, py + lay.height], radius=6,
                                fill=(0, 0, 0, 150))
            img.alpha_composite(lay, (int(px), int(py)))
            d = canvas(img)
    if label:
        lay = text_layer(label, "semi", 18, INK_2)
        img.alpha_composite(lay, (int(pad), int(pad - 26)))
    if alpha < 255:
        img.putalpha(img.getchannel("A").point(lambda v: int(v * alpha / 255)))
    return img


# ------------------------------------------------------------------ thermal paste
def paste_dot(size=120, rgb=(228, 234, 246), sheen=True):
    pad = int(size * 0.18)
    S = size + pad * 2
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = canvas(img)
    cx = cy = S / 2
    r = size / 2
    d.ellipse([cx - r * 1.02, cy - r * 0.40, cx + r * 1.02, cy + r * 0.62], fill=(0, 0, 0, 70))  # contact shade
    d.ellipse([cx - r, cy - r * 0.95, cx + r, cy + r * 0.95], fill=c(rgb))
    d.ellipse([cx - r, cy - r * 0.95, cx + r, cy - r * 0.30], fill=c(shade(rgb, 1.10)))
    if sheen:
        d.ellipse([cx - r * 0.58, cy - r * 0.72, cx + r * 0.06, cy - r * 0.22], fill=(255, 255, 255, 150))
        d.ellipse([cx + r * 0.10, cy + r * 0.30, cx + r * 0.62, cy + r * 0.58], fill=(120, 128, 148, 70))
    d.arc([cx - r, cy - r * 0.95, cx + r, cy + r * 0.95], 200, 340, fill=(255, 255, 255, 110), width=2)
    return img


def paste_disc(width=260, height=54, rgb=(226, 232, 244)):
    """Spread film seen edge-on (thin ellipse)."""
    img = Image.new("RGBA", (width + 12, height + 12), (0, 0, 0, 0))
    d = canvas(img)
    d.ellipse([6, 6, width + 6, height + 6], fill=c(rgb))
    d.ellipse([6, 6, width + 6, height * 0.55 + 6], fill=c(shade(rgb, 1.08)))
    d.arc([6, 6, width + 6, height + 6], 200, 340, fill=(255, 255, 255, 120), width=2)
    d.arc([6, 6, width + 6, height + 6], 20, 160, fill=(90, 98, 116, 90), width=2)
    return img


def paste_smear(width=250, height=70, seed=4, rgb=(222, 228, 240), p=1.0):
    """Ragged, spreading film: a solid body with a wobbly outline (not a zig-zag)."""
    rng = np.random.default_rng(seed)
    pad = 14
    img = Image.new("RGBA", (int(width + 2 * pad), int(height + 2 * pad)), (0, 0, 0, 0))
    d = canvas(img)
    cx, cy = pad + width / 2, pad + height / 2
    rx, ry = width / 2, height / 2 * max(0.25, p)
    n = 72
    ph1, ph2, ph3 = rng.uniform(0, 6.28, 3)
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        wob = 1.0 + 0.055 * math.sin(a * 5 + ph1) + 0.032 * math.sin(a * 9 + ph2) + 0.018 * math.sin(a * 17 + ph3)
        pts.append((cx + math.cos(a) * rx * wob, cy + math.sin(a) * ry * wob))
    d.polygon(pts, fill=c(rgb, 236))
    # soft highlight sweep along the top edge
    hi = Image.new("RGBA", img.size, (0, 0, 0, 0))
    hd = canvas(hi)
    hd.polygon([(cx - rx * 0.82, cy - ry * 0.42), (cx + rx * 0.78, cy - ry * 0.5),
                (cx + rx * 0.66, cy - ry * 0.06), (cx - rx * 0.7, cy + ry * 0.02)],
               fill=(255, 255, 255, 64))
    img.alpha_composite(hi.filter(ImageFilter.GaussianBlur(3)))
    # fine speckle so it reads as a paste, not a sticker
    sp = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sd = canvas(sp)
    for _ in range(int(width * height / 90)):
        a = rng.uniform(0, 2 * math.pi)
        rr = math.sqrt(rng.random())
        x = cx + math.cos(a) * rx * 0.92 * rr
        y = cy + math.sin(a) * ry * 0.9 * rr
        r = rng.uniform(0.8, 2.0)
        sd.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, int(rng.uniform(30, 90))))
    img.alpha_composite(sp)
    return img


# ------------------------------------------------------------------ FX
def heat_plume(w, h, t, temp=0.7, count=16, seed=2, rise=1.0):
    rng = np.random.default_rng(seed)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = canvas(img)
    for i in range(count):
        ph = (t * (0.30 + 0.22 * rng.random()) + rng.random()) % 1.0
        y = h - ph * h * rise
        x = w / 2 + math.sin(ph * 5.5 + i * 1.9) * w * 0.20 + rng.uniform(-6, 6)
        r = 2.5 + 7.5 * ph
        a = int(190 * (1 - ph) ** 1.1)
        col = mix(temp_color(temp), (255, 255, 255), 0.15 * (1 - ph))
        d.ellipse([x - r, y - r, x + r, y + r], fill=c(col, a))
    return img.filter(ImageFilter.GaussianBlur(1.2))


def heat_arrows(x, y, w, h, t, count=5, rgb=HOT, alpha=255):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = canvas(img)
    for i in range(count):
        x0 = 14 + i * (w - 28) / max(1, count - 1)
        ph = (t * 0.85 + i * 0.19) % 1.0
        yy = h - ph * h
        a = alpha * math.sin(ph * math.pi)
        s = 8
        d.line([(x0 - s, yy + s), (x0, yy), (x0 + s, yy + s)], fill=c(rgb, a), width=4, joint="curve")
    return img.filter(ImageFilter.GaussianBlur(0.4))


def arrow_flow(d, p0, p1, t, rgb, width=3, alpha=255, dots=3, speed=1.0):
    """Animated dashed arrow with travelling dots."""
    x0, y0 = p0
    x1, y1 = p1
    dist = math.hypot(x1 - x0, y1 - y0)
    if dist < 2:
        return
    ux, uy = (x1 - x0) / dist, (y1 - y0) / dist
    dash, gap = 10, 8
    off = (t * 90 * speed) % (dash + gap)
    s = off - gap
    while s < dist:
        a = max(0.0, s)
        b = min(dist, s + dash)
        if b > a:
            d.line([(x0 + ux * a, y0 + uy * a), (x0 + ux * b, y0 + uy * b)], fill=c(rgb, alpha), width=width)
        s += dash + gap
    ang = math.atan2(uy, ux)
    hs = width * 3.4
    d.polygon([(x1, y1),
               (x1 - hs * math.cos(ang - 0.44), y1 - hs * math.sin(ang - 0.44)),
               (x1 - hs * math.cos(ang + 0.44), y1 - hs * math.sin(ang + 0.44))], fill=c(rgb, alpha))


def flow_tube(d, pts, t, rgb, width=6, alpha=255, speed=1.0, dashes=2):
    """Energy flowing along a polyline."""
    total = sum(math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1))
    for k in range(dashes):
        pos = ((t * 150 * speed) + k * total / dashes) % total
        acc = 0.0
        for i in range(len(pts) - 1):
            seglen = math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1])
            if acc + seglen >= pos:
                f = (pos - acc) / max(seglen, 1e-6)
                x = lerp(pts[i][0], pts[i + 1][0], f)
                y = lerp(pts[i][1], pts[i + 1][1], f)
                d.ellipse([x - width, y - width, x + width, y + width], fill=c(rgb, alpha))
                break
            acc += seglen


def particle_field(w, h, t, count=40, seed=9, rgb=(120, 140, 190), alpha=90, speed=12):
    rng = np.random.default_rng(seed)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = canvas(img)
    for i in range(count):
        x = (rng.random() * w + t * speed * rng.uniform(0.3, 1.0)) % w
        y = (rng.random() * h + t * speed * 0.4 * rng.uniform(-1, 1)) % h
        r = rng.uniform(0.6, 2.0)
        d.ellipse([x - r, y - r, x + r, y + r], fill=c(rgb, alpha * rng.uniform(0.4, 1.0)))
    return img


def dust_specks(w, h, t, rgb=(255, 220, 180), count=26, seed=13):
    rng = np.random.default_rng(seed)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = canvas(img)
    for i in range(count):
        x = (rng.random() * w + math.sin(t * 0.6 + i) * 8) % w
        y = (rng.random() * h + t * rng.uniform(4, 14)) % h
        r = rng.uniform(0.8, 2.2)
        d.ellipse([x - r, y - r, x + r, y + r], fill=c(rgb, rng.uniform(40, 110)))
    return img
