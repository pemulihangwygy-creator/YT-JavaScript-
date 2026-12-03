"""Reusable hardware-art primitives (CPU, cooler, paste, heat) as RGBA layers."""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from theme import (ACCENT, ACCENT_2, ACCENT_3, ACCENT_4, H, INK, INK_DIM, INK_FAINT,
                   METAL, METAL_DARK, METAL_HI, PANEL, PANEL_HI, W, add, c, clamp,
                   draw_text, ease_out_cubic, font, glow, lerp, mix, pulse, radial_rgb,
                   rounded_mask, temp_color, text_layer)

# ------------------------------------------------------------------ CPU


def cpu_layer(size=380, temp=0.15, label="CPU", pulse_t=0.0, die_glow=True, mask_alpha=255,
              pins=True, tooltip=None):
    """Top-down CPU: metal IHS, heat tint, optional pins around the edge."""
    key = ("cpu", size, round(temp, 2), label, round(pulse_t % 2, 2), die_glow, pins)
    pad = 60
    S = size + pad * 2
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    o = pad
    x0, y0, x1, y1 = o, o, o + size, o + size
    ht = temp_color(temp)
    # heat halo
    halo = radial_rgb((S, S), (S / 2, S / 2), size * 0.95, ht, falloff=1.7,
                      strength=0.55 + 0.45 * temp)
    img = Image.alpha_composite(img, halo)
    d = ImageDraw.Draw(img)
    # pins / substrate
    sub_pad = 16
    d.rounded_rectangle([x0 - sub_pad, y0 - sub_pad, x1 + sub_pad, y1 + sub_pad],
                        radius=26, fill=c((26, 34, 40, 255)))
    if pins:
        step = 17
        for i in range(int((size + sub_pad * 2) // step)):
            px = x0 - sub_pad + 8 + i * step
            if px > x1 + sub_pad - 8:
                break
            for yy in (y0 - sub_pad + 3, y1 + sub_pad - 3):
                d.rectangle([px, yy - 3, px + 7, yy + 3], fill=c((196, 168, 96)))
            for xx in (x0 - sub_pad + 3, x1 + sub_pad - 3):
                d.rectangle([xx - 3, px, xx + 3, px + 7], fill=c((196, 168, 96)))
    # IHS body: subtle vertical sheen
    body = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    bd = ImageDraw.Draw(body)
    for i in range(size):
        f = i / size
        shade = mix(METAL_HI, METAL_DARK, 0.15 + 0.75 * abs(f - 0.42) ** 1.2)
        bd.line([(0, i), (size, i)], fill=c(shade), width=1)
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, size - 1, size - 1], radius=18, fill=255)
    body.putalpha(mask)
    img.alpha_composite(body, (o, o))
    d = ImageDraw.Draw(img)
    # heat tint over IHS
    tint = Image.new("RGBA", (size, size), c(ht, int(70 + 120 * temp)))
    tint.putalpha(Image.composite(tint.getchannel("A"), Image.new("L", (size, size), 0), mask))
    img.alpha_composite(tint, (o, o))
    d = ImageDraw.Draw(img)
    # engraved marks
    d.rounded_rectangle([x0, y0, x1, y1], radius=18, outline=c((30, 34, 42), 190), width=3)
    d.rounded_rectangle([x0 + 9, y0 + 9, x1 - 9, y1 - 9], radius=14, outline=c((210, 216, 226), 40), width=2)
    # corner notch (alignment triangle)
    d.polygon([(x0 + 20, y1 - 20), (x0 + 46, y1 - 20), (x0 + 20, y1 - 46)], fill=c((232, 196, 92), 210))
    # die shadow under transparent-ish center for depth
    if die_glow:
        core = radial_rgb((size, size), (size / 2, size / 2), size * 0.30, ht,
                          falloff=1.4, strength=0.30 + 0.55 * temp)
        img.alpha_composite(core, (o, o))
        d = ImageDraw.Draw(img)
    # temperature read-out etched
    f = font("bebas", int(size * 0.20))
    temp_c = int(lerp(34, 102, temp))
    draw_text(d, (x0 + size / 2, y0 + size * 0.40), f"{temp_c}°", f, c(mix((235, 240, 248), ht, 0.75), 235), anchor="mm")
    f2 = font("semi", int(size * 0.085))
    draw_text(d, (x0 + size / 2, y0 + size * 0.60), label, f2, c((40, 46, 58), 220), anchor="mm")
    f3 = font("med", int(size * 0.05))
    draw_text(d, (x0 + size / 2, y0 + size * 0.71), "LGA · 8-CORE", f3, c((52, 58, 70), 170), anchor="mm")
    if mask_alpha < 255:
        img.putalpha(img.getchannel("A").point(lambda v: int(v * mask_alpha / 255)))
    return img


def cooler_layer(width=420, height=380, fan_angle=0.0, fan_rpm_label=None, hot=0.2,
                 show_fins=True, show_pipes=True, show_fan=True, base_temp=None):
    """Top-down tower cooler: copper base, fin stack, heatpipes, mounted fan, clips."""
    pad = 66
    w, h = width + pad * 2, height + pad * 2
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = pad + width / 2
    base_h = 40
    base_y = pad + height - base_h
    bt = base_temp if base_temp is not None else 0.22 + 0.62 * hot
    fin_top = pad + 22
    fin_bot = base_y + 4

    if show_fins:
        # heatpipes behind the stack
        if show_pipes:
            for i in range(4):
                px = cx - width * 0.31 + i * (width * 0.207)
                pw = 18
                pipe = Image.new("RGBA", (pw + 8, int(base_y - fin_top + 26)), (0, 0, 0, 0))
                pd = ImageDraw.Draw(pipe)
                for g in range(pipe.height):
                    f = g / pipe.height
                    col = mix((186, 128, 88), (238, 192, 146), 0.30 + 0.45 * math.sin(f * 3.0))
                    pd.line([(0, g), (pipe.width, g)], fill=c(col), width=1)
                m = Image.new("L", pipe.size, 0)
                ImageDraw.Draw(m).rounded_rectangle([0, 0, pipe.width - 1, pipe.height - 1],
                                                    radius=pw // 2 + 3, fill=255)
                pipe.putalpha(m)
                img.alpha_composite(pipe, (int(px - (pw + 8) / 2), fin_top - 12))
                d = ImageDraw.Draw(img)
        # fin block
        d.rounded_rectangle([cx - width / 2 + 8, fin_top, cx + width / 2 - 8, fin_bot],
                            radius=10, fill=c((62, 68, 82)))
        n = 17
        span = width - 54
        for i in range(n):
            fx = cx - span / 2 + i * (span / (n - 1))
            d.rounded_rectangle([fx - 5, fin_top + 4, fx + 5, fin_bot - 4], radius=4,
                                fill=c(mix((158, 168, 186), (84, 92, 108), 0.22)))
            d.line([(fx - 5, fin_top + 9), (fx - 5, fin_bot - 9)], fill=c((200, 208, 222), 85), width=1)
        tcol = temp_color(min(0.95, bt + 0.16))
        tint = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(tint).rounded_rectangle(
            [cx - width / 2 + 10, fin_top + 6, cx + width / 2 - 10, fin_bot - 2], radius=8,
            fill=c(tcol, int(26 + 80 * hot)))
        img = Image.alpha_composite(img, tint.filter(ImageFilter.GaussianBlur(9)))
        d = ImageDraw.Draw(img)

    # retention clips on both sides
    for sx in (-1, 1):
        bx = cx + sx * (width / 2 - 4)
        d.rounded_rectangle([bx - 7, fin_top + 30, bx + 7, fin_bot + 14], radius=6,
                            fill=c((46, 50, 62)), outline=c((96, 104, 122)), width=2)

    # copper base plate
    base = Image.new("RGBA", (int(width), int(base_h)), (0, 0, 0, 0))
    bdd = ImageDraw.Draw(base)
    for i in range(base.height):
        f = i / base.height
        col = mix(mix((176, 114, 76), (234, 178, 126), f), (255, 124, 84), hot * 0.30)
        bdd.line([(0, i), (base.width, i)], fill=c(col), width=1)
    m = Image.new("L", base.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, base.width - 1, base.height - 1], radius=9, fill=255)
    base.putalpha(m)
    img.alpha_composite(base, (int(cx - width / 2), int(base_y)))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([cx - width / 2, base_y, cx + width / 2, base_y + base_h], radius=9,
                        outline=c((58, 42, 32), 170), width=2)
    d.line([(cx - width / 2 + 8, base_y + 3), (cx + width / 2 - 8, base_y + 3)],
           fill=c((255, 232, 194), 130), width=1)
    # 4 mounting screws on the base corners
    for sx in (-1, 1):
        for sy in (base_y + 8, base_y + base_h - 8):
            sx0 = cx + sx * (width / 2 - 18)
            d.ellipse([sx0 - 6, sy - 6, sx0 + 6, sy + 6], fill=c((70, 74, 88)), outline=c((130, 138, 156)), width=2)
            d.line([(sx0 - 3, sy), (sx0 + 3, sy)], fill=c((40, 44, 54)), width=2)

    # fan mounted on the stack (smaller than the block so the fins stay visible)
    if show_fan:
        fr = width * 0.325
        fcy = fin_top + (fin_bot - fin_top) * 0.46
        fan = fan_layer(int(fr * 2), fan_angle, hot)
        img.alpha_composite(fan, (int(cx - fr), int(fcy - fr * 0.42)))
        d = ImageDraw.Draw(img)
        if fan_rpm_label:
            f = font("bebas", 26)
            lbl = text_layer(fan_rpm_label, "bebas", 26, (255, 255, 255))
            px0 = int(cx + fr * 0.55)
            d.rounded_rectangle([px0 - 6, fcy - 4, px0 + lbl.width + 6, fcy + lbl.height - 2],
                                radius=6, fill=c((0, 0, 0), 150))
            paste = lbl
            img.alpha_composite(paste, (int(px0), int(fcy - 2)))
            d = ImageDraw.Draw(img)
    return img


def fan_layer(size, angle, hot=0.2, blades=7, speed_hot=1.0):
    pad = 12
    S = size + pad * 2
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = cy = S / 2
    r = size / 2
    # frame
    d.ellipse([cx - r - 6, cy - r - 6, cx + r + 6, cy + r + 6], fill=c((24, 27, 36), 235),
              outline=c((58, 64, 78), 255), width=4)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=c((16, 18, 26), 255))
    # blades
    blade = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    bd = ImageDraw.Draw(blade)
    for i in range(blades):
        a0 = math.radians(angle + i * 360 / blades)
        pts = []
        for k in range(7):
            aa = a0 + math.radians(k * 9)
            rr = r * (0.30 + 0.66 * (k / 6))
            pts.append((cx + rr * math.cos(aa), cy + rr * math.sin(aa)))
        for k in range(6, -1, -1):
            aa = a0 + math.radians(14 + k * 5)
            rr = r * (0.30 + 0.62 * (k / 6))
            pts.append((cx + rr * math.cos(aa), cy + rr * math.sin(aa)))
        bd.polygon(pts, fill=c((188, 198, 216), 205))
        bd.line(pts[:7], fill=c((230, 238, 250), 140), width=2)
    img = Image.alpha_composite(img, blade)
    d = ImageDraw.Draw(img)
    # motion blur ring when hot
    if hot > 0.45:
        ring = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        rd = ImageDraw.Draw(ring)
        rd.ellipse([cx - r * 0.94, cy - r * 0.94, cx + r * 0.94, cy + r * 0.94],
                   outline=c((190, 205, 230), int(45 + 55 * hot)), width=10)
        img = Image.alpha_composite(img, ring.filter(ImageFilter.GaussianBlur(5)))
        d = ImageDraw.Draw(img)
    # hub
    hr = r * 0.24
    d.ellipse([cx - hr, cy - hr, cx + hr, cy + hr], fill=c((42, 47, 60)), outline=c((96, 104, 122)), width=3)
    d.ellipse([cx - hr * 0.55, cy - hr * 0.55, cx + hr * 0.55, cy + hr * 0.55], fill=c((150, 158, 176)))
    return img


def paste_blob(size=150, color=(196, 198, 210), highlight=True, wobble=0.0):
    pad = 14
    S = size + pad * 2
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = cy = S / 2
    r = size / 2
    d.ellipse([cx - r, cy - r * (1 - 0.06 * wobble), cx + r, cy + r * (1 + 0.06 * wobble)], fill=c(color))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=c(color))
    if highlight:
        d.ellipse([cx - r * 0.55, cy - r * 0.68, cx + r * 0.05, cy - r * 0.18], fill=c((255, 255, 255), 120))
        d.ellipse([cx - r * 0.30, cy + r * 0.25, cx + r * 0.45, cy + r * 0.55], fill=c((80, 84, 96), 60))
    d.arc([cx - r, cy - r, cx + r, cy + r], 200, 340, fill=c((255, 255, 255), 90), width=2)
    return img


def heat_stream(width, height, t, temp=0.5, count=9, direction=-1, seed=1):
    """Rising heat particles + wavy heat lines."""
    rng = np.random.default_rng(seed)
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    col = temp_color(temp)
    for i in range(count):
        phase = (t * (0.35 + 0.2 * (i % 3)) + i / count) % 1.0
        y = height * (1 - phase) * direction if direction < 0 else height * phase
        y = height - (height * phase) if direction < 0 else height * phase
        amp = width * 0.11
        x = width / 2 + amp * math.sin(phase * 6 + i * 1.7 + rng.uniform(-0.4, 0.4))
        r = 2 + 4 * phase
        a = int(200 * (1 - phase) ** 0.8)
        d.ellipse([x - r, y - r, x + r, y + r], fill=c(col, a))
    return img.filter(ImageFilter.GaussianBlur(0.6))


def chevron_up(center, size, color, width=7):
    img = Image.new("RGBA", (int(size * 3), int(size * 3)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx, cy = img.width / 2, img.height / 2
    d.line([(cx - size, cy + size * 0.5), (cx, cy - size * 0.5), (cx + size, cy + size * 0.5)],
           fill=c(color), width=width, joint="curve")
    return img
