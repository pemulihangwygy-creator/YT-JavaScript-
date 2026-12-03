"""Scene-by-scene composition for the thermal-paste explainer (720x1280).

Safe area: 32..1000 px vertically (top watermark + bottom captions live outside).
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from components import (chevron_up, cooler_layer, cpu_layer, fan_layer, heat_stream,
                        paste_blob)
from theme import (ACCENT, ACCENT_2, ACCENT_3, ACCENT_4, H, INK, INK_DIM, INK_FAINT,
                   METAL, METAL_DARK, METAL_HI, PANEL, PANEL_HI, W, c, clamp, draw_text,
                   ease_in_cubic, ease_in_out, ease_out_back, ease_out_cubic, font, glow,
                   lerp, mix, pulse, radial_rgb, temp_color, text_layer, vgrad_alpha)

TX = 56
CX = W // 2


def q(x, step=0.02):
    return round(x / step) * step


# ------------------------------------------------------------------ text helpers
def spaced(d, xy, text, fnt, color, tracking=6):
    x, y = xy
    for ch in text:
        d.text((x, y), ch, font=fnt, fill=color)
        x += d.textlength(ch, font=fnt) + tracking
    return x


def kicker(d, text, y=104, color=ACCENT, t=0, t0=0.0, size=23):
    a = ease_out_cubic((t - t0) / 0.5)
    if a <= 0:
        return
    f = font("bold", size)
    xx = TX + int(26 - 26 * a)
    col = c(color, int(255 * a))
    d.rounded_rectangle([xx, y + 3, xx + 5, y + size + 5], radius=3, fill=col)
    spaced(d, (xx + 17, y), text.upper(), f, col, tracking=size * 0.20)


def paste_alpha(img, lay, xy, a=1.0, scale=1.0):
    if a <= 0.003:
        return
    if scale != 1.0:
        lay = lay.resize((max(1, int(lay.width * scale)), max(1, int(lay.height * scale))), Image.LANCZOS)
    if a < 0.999:
        lay = lay.copy()
        lay.putalpha(lay.getchannel("A").point(lambda v: int(v * a)))
    img.alpha_composite(lay, (int(xy[0]), int(xy[1])))


def big_title(img, lines, t, t0=0.22, size=104, y=150, gap=2, colors=None, max_w=W - 2 * TX,
              align="left", center=False, shadow=5):
    """Stack of tight display lines that slide up + fade in sequentially."""
    f = font("bebas", size)
    lh = int(f.size * 0.83)
    for i, line in enumerate(lines):
        a = ease_out_cubic((t - t0 - i * 0.10) / 0.55)
        if a <= 0:
            continue
        col = (colors[i] if colors and i < len(colors) else INK)
        lay = text_layer(line, "bebas", size, col, max_w=max_w, spacing=0.94, shadow=shadow)
        x = (W - lay.width) / 2 if center else TX
        paste_alpha(img, lay, (x, y + i * (lh + gap) + int((1 - a) * 30)), a)
    return y + len(lines) * (lh + gap)


def marker(img, x0, y0, x1, y1, color=ACCENT, a=255, seed=3):
    if a <= 0:
        return
    lay = Image.new("RGBA", (max(2, int(x1 - x0)), max(2, int(y1 - y0))), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    pts = [(0, lay.height * 0.22), (lay.width * 0.35, lay.height * 0.06),
           (lay.width * 0.7, lay.height * 0.16), (lay.width, lay.height * 0.02),
           (lay.width, lay.height * 0.92), (lay.width * 0.6, lay.height * 0.99),
           (lay.width * 0.3, lay.height * 0.88), (0, lay.height * 0.96)]
    d.polygon(pts, fill=c(color, int(a * 0.85)))
    lay = lay.filter(ImageFilter.GaussianBlur(1.5))
    img.alpha_composite(lay, (int(x0), int(y0)))


def caption_block(d, cx, y, text, size=22, color=INK_FAINT):
    f = font("med", size)
    d.text((cx, y), text, font=f, fill=c(color, 230), anchor="ma")


def small_label(d, xy, text, color=INK_FAINT, size=16, tracking=2.4, anchor="la"):
    f = font("semi", size)
    if anchor == "ma":
        w = sum(d.textlength(ch, font=f) + tracking for ch in text) - tracking
        x = xy[0] - w / 2
        spaced(d, (x, xy[1]), text.upper(), f, c(color, 210), tracking)
    else:
        spaced(d, xy, text.upper(), f, c(color, 210), tracking)


# ------------------------------------------------------------------ shared chrome
def grid_bg(img, t, hue=(42, 60, 130)):
    d = ImageDraw.Draw(img)
    off = int((t * 14) % 48)
    for y in range(-48, H + 48, 48):
        d.line([(0, y + off), (W, y + off)], fill=c(hue, 15), width=1)
    for x in range(0, W + 48, 48):
        d.line([(x, 0), (x, H)], fill=c(hue, 11), width=1)


def gauge(img, center, value, t, t0=0.0, h=190, w=34):
    """Compact vertical thermometer."""
    a = ease_out_cubic((t - t0) / 0.6)
    if a <= 0:
        return
    cx, cy = center
    d = ImageDraw.Draw(img)
    x0, y0 = cx - w / 2, cy - h / 2
    d.rounded_rectangle([x0, y0, x0 + w, y0 + h], radius=w / 2, fill=c((15, 18, 27), int(230 * a)),
                        outline=c((74, 82, 100), int(210 * a)), width=2)
    fh = h * clamp(value)
    col = temp_color(value)
    d.rounded_rectangle([x0 + 5, y0 + h - fh, x0 + w - 5, y0 + h - 5], radius=w / 2 - 5,
                        fill=c(col, int(235 * a)))
    for i in range(5):
        yy = y0 + h * i / 4
        d.line([(x0 + w + 5, yy), (x0 + w + 14, yy)], fill=c((120, 130, 150), int(110 * a)), width=2)
    d.text((cx, y0 - 42), f"{int(lerp(30, 105, value))}°", font=font("bebas", 40),
           fill=c(col, int(245 * a)), anchor="ma")


# ================================================================== SCENES
def scene_hook(t, dur):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    grid_bg(img, t, (50, 44, 90))
    heat = clamp((t - 6.2) / 3.6)
    img.alpha_composite(radial_rgb((W, H), (CX, 790), 720, (255, 90, 40), falloff=1.6,
                                   strength=0.08 + 0.26 * heat))

    kicker(d, "tanpa pasta termal", y=104, color=ACCENT, t=t, t0=0.12)
    big_title(img, ["APA YANG", "TERJADI?"], t, t0=0.30, size=106, y=146, colors=[INK, ACCENT])

    sw = ease_out_cubic((t - 1.05) / 0.55)
    if sw > 0:
        ul_y = 366
        d.line([(TX + 6, ul_y), (TX + 6 + int(300 * sw), ul_y)], fill=c(ACCENT, 150), width=4)
    sa = ease_out_cubic((t - 1.35) / 0.5)
    if sa > 0:
        d.text((TX + 6, 374), "Di bawah cooler CPU tanpa pasta.", font=font("med", 24),
               fill=c(INK_DIM, int(248 * sa)))

    # --- stage: CPU + descending cooler
    cpu_t = 0.08 + 0.74 * clamp((t - 5.0) / 4.4)
    cpu = cpu_layer(size=286, temp=q(cpu_t), label="CPU", pulse_t=t)
    ccy = 842
    img.alpha_composite(cpu, (int(CX - cpu.width / 2), int(ccy - cpu.height / 2 - 6)))
    d = ImageDraw.Draw(img)

    drop = ease_out_back((t - 2.75) / 1.30, 1.10)
    hover = 1 - drop
    cool_top = lerp(300, 396, drop) + math.sin(t * 2.1) * 7 * hover
    cool = cooler_layer(width=330, height=290, fan_angle=(t * (240 + 900 * heat)) % 360,
                        fan_rpm_label=("MAX" if heat > 0.55 else None), hot=q(0.12 + 0.75 * heat))
    img.alpha_composite(cool, (int(CX - cool.width / 2), int(cool_top - 70)))
    d = ImageDraw.Draw(img)

    if hover > 0.12:
        hs = heat_stream(220, 130, t, temp=0.32, count=7, seed=5)
        img.alpha_composite(hs, (int(CX - 110), int(cool_top + 250)))
        d = ImageDraw.Draw(img)

    ar_a = ease_out_cubic((t - 4.9) / 0.6)
    if ar_a > 0:
        for i, sx in enumerate((-182, 182)):
            ay = 826 - ((t * 64 + i * 26) % 50)
            ch = chevron_up((0, 0), 11, c(ACCENT_3, int(190 * ar_a)), width=6)
            img.alpha_composite(ch, (int(CX + sx - ch.width / 2), int(ay - ch.height / 2)))
            d = ImageDraw.Draw(img)

    # --- danger badge (right of the cooler, clear of titles)
    ba = ease_out_cubic((t - 6.9) / 0.45)
    if ba > 0:
        sh = math.sin(t * 24) * 3 * ba
        f = font("bebas", 52)
        w = int(d.textlength("100°C", font=f)) + 30
        bx, by = W - 32 - w + sh, 350
        d.rounded_rectangle([bx, by, bx + w, by + 70], radius=12, fill=c((188, 38, 28), int(242 * ba)),
                            outline=c((255, 200, 120), int(210 * ba)), width=2)
        d.text((bx + 15, by + 3), "100°C", font=f, fill=c((255, 246, 232), int(255 * ba)))
        d.text((bx + 16, by + 54), "THERMAL TRIP", font=font("bold", 13), fill=c((255, 214, 190), int(230 * ba)))
    return img


def scene_anatomy(t, dur):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    grid_bg(img, t, (40, 54, 84))
    kicker(d, "susunannya", y=104, color=ACCENT_2, t=t, t0=0.05)
    big_title(img, ["3 LAPISAN"], t, t0=0.15, size=96, y=144)
    d = ImageDraw.Draw(img)
    sa = ease_out_cubic((t - 0.55) / 0.5)
    d.text((TX + 4, 262), "yang memisahkan panas CPU", font=font("med", 26), fill=c(INK_DIM, int(245 * sa)))

    lift = ease_out_cubic((t - 0.5) / 0.9)
    ucy = 872
    cpu_cy = lerp(ucy - 34, ucy, lift)
    cpu = cpu_layer(size=272, temp=q(0.26), label="CPU", pulse_t=t)
    img.alpha_composite(cpu, (int(CX - cpu.width / 2), int(cpu_cy - cpu.height / 2)))
    d = ImageDraw.Draw(img)

    pa = ease_out_cubic((t - 1.3) / 0.7)
    if pa > 0:
        by = int(lerp(700, 672, lift))
        blob = paste_blob(240, color=(218, 226, 240))
        blob = blob.resize((244, int(244 * 0.26)), Image.LANCZOS)
        blob.putalpha(blob.getchannel("A").point(lambda v: int(v * pa)))
        img.alpha_composite(blob, (int(CX - 122), by))
        d = ImageDraw.Draw(img)
        d.text((CX + 150, by - 4), "±0,05 mm", font=font("semi", 20), fill=c(ACCENT_4, int(235 * pa)))

    cool_top = lerp(430, 362, lift)
    cool = cooler_layer(width=286, height=250, fan_angle=(t * 120) % 360, hot=0.15)
    img.alpha_composite(cool, (int(CX - cool.width / 2), int(cool_top - 66)))
    d = ImageDraw.Draw(img)

    labels = [("HEATSINK", cool_top + 60, ACCENT_2, 0.85),
              ("PASTA", 690, ACCENT_4, 1.45),
              ("CPU", cpu_cy - 6, ACCENT, 2.05)]
    for name, ty, col, t0 in labels:
        a = ease_out_cubic((t - t0) / 0.5)
        if a <= 0:
            continue
        px = TX + 10
        d.line([(px + 8, ty), (CX - 150, ty)], fill=c(col, int(150 * a)), width=2)
        d.ellipse([px + 4, ty - 4, px + 12, ty + 4], fill=c(col, int(235 * a)))
        d.text((px + 22, ty - 13), name, font=font("semi", 20), fill=c(col, int(248 * a)))

    na = ease_out_cubic((t - 4.0) / 0.6)
    if na > 0:
        d.text((CX, 954), "Tugas pasta: isi celah, bukan mendinginkan",
               font=font("med", 23), fill=c(INK_DIM, int(245 * na)), anchor="ma")
    return img


def scene_micro(t, dur):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    grid_bg(img, t, (60, 46, 40))
    kicker(d, "di bawah mikroskop", y=104, color=ACCENT_3, t=t, t0=0.05)
    out = big_title(img, ["CELAH UDARA"], t, t0=0.15, size=96, y=144)
    d = ImageDraw.Draw(img)

    px0, py0, px1, py1 = 40, 262, 680, 610
    a = ease_out_cubic((t - 0.3) / 0.6)
    if a <= 0:
        return img
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    ld.rounded_rectangle([px0, py0, px1, py1], radius=22, fill=c((13, 16, 24), 255),
                         outline=c((66, 74, 92), 235), width=2)
    gap_h = 30
    mid = (py0 + py1) / 2 + 26
    rng = np.random.default_rng(7)
    tooth = 8
    xs = list(range(int(px0 + 6), int(px1 - 6), tooth))
    ld.rectangle([px0 + 2, py0 + 2, px1 - 2, mid], fill=c((188, 142, 98)))
    ld.rectangle([px0 + 2, mid - gap_h / 2 - 46, px1 - 2, mid], fill=c((214, 168, 116)))
    top_pts = [(px0 + 2, mid)]
    for x in xs:
        h = gap_h / 2 - rng.uniform(0.5, 6)
        top_pts += [(x, mid - h), (x + tooth / 2, mid - h + rng.uniform(-2.0, 2.0))]
    top_pts += [(px1 - 2, mid - gap_h / 2)]
    ld.polygon(top_pts + [(px1 - 2, py0 + 2), (px0 + 2, py0 + 2)], fill=c((206, 158, 108)))
    ld.rectangle([px0 + 2, mid, px1 - 2, py1 - 2], fill=c((92, 100, 118)))
    ld.rectangle([px0 + 2, mid, px1 - 2, mid + gap_h / 2 + 46], fill=c((126, 136, 156)))
    bot_pts = [(px0 + 2, mid)]
    for x in xs:
        h = gap_h / 2 - rng.uniform(0.5, 6)
        bot_pts += [(x, mid + h), (x + tooth / 2, mid + h + rng.uniform(-2.0, 2.0))]
    bot_pts += [(px1 - 2, mid + gap_h / 2)]
    ld.polygon(bot_pts + [(px1 - 2, py1 - 2), (px0 + 2, py1 - 2)], fill=c((126, 136, 156)))
    air = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ad = ImageDraw.Draw(air)
    for i in range(15):
        ax = px0 + 26 + i * 42 + rng.uniform(-6, 6)
        ay = mid + rng.uniform(-gap_h / 2.6, gap_h / 2.6)
        r = rng.uniform(3, 6.5)
        ad.ellipse([ax - r, ay - r, ax + r, ay + r], fill=c((255, 104, 74), 190))
    # magnified micro-structure at the interface
    micro = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    md = ImageDraw.Draw(micro)
    grains = 90
    gx0, gw = 24, (px1 - px0 - 48) / grains
    gy0 = mid - 78
    for i in range(grains):
        for j in range(2):
            h = 64 + rng.uniform(-18, 18)
            gy = mid - gap_h / 2 - h if j == 0 else mid + gap_h / 2 + 6
            a = rng.uniform(0.15, 0.55)
            top = mix((214, 168, 116), (250, 216, 176), rng.random()) if j == 0 else                 mix((126, 136, 156), (176, 188, 208), rng.random())
            bottom = mix((150, 106, 70), (196, 150, 104), rng.random()) if j == 0 else                 mix((70, 78, 94), (96, 106, 124), rng.random())
            md.polygon([(gx0 + i * gw, gy), (gx0 + (i + 1) * gw - 1.5, gy + rng.uniform(-2, 2)),
                        (gx0 + (i + 1) * gw - 1.5, gy + h), (gx0 + i * gw, gy + h)],
                       fill=c(top, int(a * 150)))
            md.line([(gx0 + i * gw, gy + h * 0.15), (gx0 + i * gw, gy + h)],
                    fill=c(bottom, int(a * 120)), width=1)
    lay.alpha_composite(micro)
    lay.alpha_composite(air.filter(ImageFilter.GaussianBlur(4)))

    fill_a = ease_in_out((t - 3.6) / 1.5)
    if fill_a > 0:
        pl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        pd = ImageDraw.Draw(pl)
        gh = gap_h * fill_a
        pd.rectangle([px0 + 4, mid - gh / 2, px1 - 4, mid + gh / 2], fill=c((226, 232, 244), 238))
        lay.alpha_composite(pl)
    ld = ImageDraw.Draw(lay)
    ld.rounded_rectangle([px0 + 12, py0 + 10, px0 + 250, py0 + 42], radius=7, fill=c((8, 10, 15), 200))
    ld.text((px0 + 22, py0 + 15), "POTONGAN MELINTANG  ·  ×1000", font=font("bold", 16),
            fill=c((176, 186, 206), 240))
    lay.putalpha(lay.getchannel("A").point(lambda v: int(v * a)))
    img.alpha_composite(lay)
    d = ImageDraw.Draw(img)

    lb = ease_out_cubic((t - 1.2) / 0.5)
    if lb > 0:
        d.text((px0 + 22, mid - gap_h / 2 - 40), "COOLER", font=font("semi", 19),
               fill=c((120, 86, 56), int(255 * lb)))
        d.text((px0 + 22, mid + gap_h / 2 + 12), "CPU", font=font("semi", 19),
               fill=c((222, 230, 242), int(240 * lb)))

    ca = ease_out_cubic((t - 1.7) / 0.5) * (1 - clamp(fill_a * 1.4))
    if ca > 0.01:
        f2 = font("bold", 19)
        bx0, by0 = px1 - 198, 276
        d.rounded_rectangle([bx0, by0, px1 - 16, by0 + 34], radius=8, fill=c((92, 22, 16), int(238 * ca)))
        d.text((bx0 + 12, by0 + 5), "UDARA = ISOLATOR", font=f2, fill=c((255, 176, 156), int(255 * ca)))
        d.line([(bx0 + 96, by0 + 36), (cx_mid := (px0 + px1) / 2, mid - 18)],
               fill=c((255, 120, 90), int(150 * ca)), width=2)

    # comparison bars
    by = 690
    small_label(d, (TX, by - 26), "DAYA HANTAR PANAS", INK_FAINT, 15)
    for name, val, frac, col, t0 in [("TEMBAGA", "~400 W/mK", 1.0, ACCENT_2, 2.55),
                                     ("PASTA", "~8 W/mK", 0.5, ACCENT_4, 2.75),
                                     ("UDARA", "~0,026 W/mK", 0.03, ACCENT_3, 2.95)]:
        aa = ease_out_cubic((t - t0) / 0.5)
        if aa <= 0:
            by += 62
            continue
        d.text((TX, by - 3), name, font=font("semi", 20), fill=c(col, int(245 * aa)))
        bx = TX + 128
        d.rounded_rectangle([bx, by, bx + 300, by + 16], radius=8, fill=c((255, 255, 255), int(16 * aa)))
        bw = max(6, int(300 * (0.10 + 0.90 * frac) * aa))
        d.rounded_rectangle([bx, by, bx + bw, by + 16], radius=8, fill=c(col, int(240 * aa)))
        d.text((W - TX, by - 2), val, font=font("med", 17), fill=c(INK_DIM, int(240 * aa)), anchor="ra")
        by += 62
    da = ease_out_cubic((t - 4.6) / 0.5)
    if da > 0:
        d.text((TX, by + 6), "Udara 15.000× lebih buruk", font=font("semi", 22),
               fill=c(ACCENT_3, int(245 * da)))
        d.text((TX, by + 34), "menghantar panas", font=font("semi", 22),
               fill=c(ACCENT_3, int(245 * da)))
    return img


def scene_symptoms(t, dur):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    grid_bg(img, t, (44, 50, 70))
    kicker(d, "gejalanya", y=104, color=ACCENT, t=t, t0=0.05)
    big_title(img, ["TANDA-TANDANYA"], t, t0=0.12, size=94, y=144)

    rows = [("01", "SUHU 100°C", "Panas mentok, CPU langsung throttle", ACCENT_3, 1.0),
            ("02", "KIPAS NGAMUK", "Suara berisik, putaran selalu maksimal", ACCENT_2, 2.5),
            ("03", "PERFORMA ANJLOK", "FPS & skor benchmark turun drastis", ACCENT, 4.0)]
    for i, (num, head, desc, col, t0) in enumerate(rows):
        a = ease_out_cubic((t - t0) / 0.55)
        if a <= 0:
            continue
        y = 336 + i * 190 + int((1 - a) * 36)
        card = Image.new("RGBA", (W - 2 * TX + 8, 168), (0, 0, 0, 0))
        cd = ImageDraw.Draw(card)
        cd.rounded_rectangle([0, 0, card.width - 8, 162], radius=20, fill=c((17, 20, 30), int(240 * a)),
                             outline=c(col, int(120 * a)), width=2)
        cd.rounded_rectangle([0, 8, 8, 154], radius=4, fill=c(col, int(235 * a)))
        cd.text((26, 14), num, font=font("bebas", 38), fill=c(col, int(215 * a)))
        cd.text((26, 60), head, font=font("bold", 28), fill=c(INK, int(255 * a)))
        cd.text((26, 106), desc, font=font("reg", 20), fill=c(INK_DIM, int(242 * a)))
        ic = (card.width - 92, 81)
        cd.ellipse([ic[0] - 45, ic[1] - 45, ic[0] + 45, ic[1] + 45],
                   fill=c(col, int(30 * a)), outline=c(col, int(145 * a)), width=2)
        if i == 0:
            cd.rounded_rectangle([ic[0] - 6, ic[1] - 30, ic[0] + 6, ic[1] + 10], radius=6,
                                 fill=c(col, int(235 * a)))
            cd.ellipse([ic[0] - 14, ic[1] + 2, ic[0] + 14, ic[1] + 30], fill=c(col, int(245 * a)))
            for k in range(3):
                yy = ic[1] - 24 + k * 12
                cd.line([(ic[0] + 15, yy), (ic[0] + 26, yy)], fill=c(col, int(170 * a)), width=2)
        elif i == 1:
            fl = fan_layer(54, t * 420, hot=0.5)
            fl = fl.resize((76, 76), Image.LANCZOS)
            card.alpha_composite(fl, (int(ic[0] - fl.width / 2), int(ic[1] - fl.height / 2)))
            cd = ImageDraw.Draw(card)
        else:
            pts = [(ic[0] - 30, ic[1] - 24), (ic[0] - 10, ic[1] - 10),
                   (ic[0] + 6, ic[1] - 18), (ic[0] + 28, ic[1] + 14)]
            cd.line(pts, fill=c(col, int(235 * a)), width=4, joint="curve")
            cd.polygon([(ic[0] + 28, ic[1] + 14), (ic[0] + 11, ic[1] + 11),
                        (ic[0] + 24, ic[1] - 3)], fill=c(col, int(235 * a)))
        card.putalpha(card.getchannel("A").point(lambda v: int(v * a)))
        img.alpha_composite(card, (TX - 4, y))
        d = ImageDraw.Draw(img)

    fa = ease_out_cubic((t - 6.0) / 0.6)
    if fa > 0:
        d.line([(TX, 918), (W - TX, 918)], fill=c((90, 100, 120), int(80 * fa)), width=1)
        d.text((CX, 937), "Semua ini bisa terjadi cuma dalam hitungan detik",
               font=font("med", 21), fill=c(INK_FAINT, int(240 * fa)), anchor="ma")
    return img


def scene_cause(t, dur):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    grid_bg(img, t, (66, 40, 36))
    kicker(d, "penyebabnya", y=104, color=ACCENT_3, t=t, t0=0.05)
    big_title(img, ["PASTA KERING"], t, t0=0.12, size=94, y=144)

    px0, py0, px1, py1 = 40, 258, 680, 636
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    ld.rounded_rectangle([px0, py0, px1, py1], radius=22, fill=c((14, 16, 23), 255),
                         outline=c((76, 64, 60), 235), width=2)
    grow = ease_in_out((t - 2.0) / 5.6)
    gap = 6 + 20 * grow
    mid = (py0 + py1) / 2 + 16
    ld.rectangle([px0 + 2, py0 + 2, px1 - 2, mid - gap / 2], fill=c((176, 126, 86)))
    ld.rectangle([px0 + 2, mid - gap / 2 - 30, px1 - 2, mid - gap / 2], fill=c((212, 166, 116)))
    ld.rectangle([px0 + 2, mid + gap / 2, px1 - 2, py1 - 2], fill=c((90, 98, 116)))
    ld.rectangle([px0 + 2, mid + gap / 2, px1 - 2, mid + gap / 2 + 30], fill=c((132, 142, 162)))

    rng = np.random.default_rng(11)
    crust = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cd = ImageDraw.Draw(crust)
    for side in (-1, 1):
        for i in range(7):
            x = px0 + 58 + i * 84 + rng.uniform(-16, 16)
            base_y = mid - gap / 2 - 2 if side < 0 else mid + gap / 2 + 2
            w = rng.uniform(36, 64)
            h = rng.uniform(5, 9)
            cd.rounded_rectangle([x - w / 2, base_y - h if side < 0 else base_y, x + w / 2,
                                  base_y if side < 0 else base_y + h], radius=3,
                                 fill=c((182, 178, 170), 240))
            for _ in range(2):
                sx = x + rng.uniform(-14, 14)
                cd.line([(sx, base_y - h / 2 if side < 0 else base_y + h / 2),
                         (sx + rng.uniform(-6, 6), base_y + h * side * 0.5)],
                        fill=c((64, 60, 56), 225), width=2)
    crust.putalpha(crust.getchannel("A").point(lambda v: int(v * clamp(t / 1.4))))
    lay.alpha_composite(crust)

    heat = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    hd = ImageDraw.Draw(heat)
    hd.rectangle([px0 + 4, mid - gap / 2, px1 - 4, mid + gap / 2],
                 fill=c((255, 92, 52), int(36 + 110 * grow)))
    for i in range(10):
        ax = px0 + 42 + i * 60
        r = 6 + 4 * math.sin(t * 3 + i)
        hd.ellipse([ax - r, mid - r * 0.6, ax + r, mid + r * 0.6], fill=c((255, 200, 100), int(120 * grow)))
    lay.alpha_composite(heat.filter(ImageFilter.GaussianBlur(9)))
    ld = ImageDraw.Draw(lay)
    ld.rounded_rectangle([px0, py0, px1, py1], radius=22, outline=c((82, 68, 62), 240), width=2)
    ld.rounded_rectangle([px0 + 12, py0 + 10, px0 + 268, py0 + 42], radius=7, fill=c((8, 7, 10), 200))
    ld.text((px0 + 22, py0 + 15), "PERBESAR  ·  CELAH MELEBAR", font=font("bold", 16),
            fill=c((204, 166, 144), 240))
    img.alpha_composite(lay)
    d = ImageDraw.Draw(img)

    for i in range(4):
        x = px0 + 92 + i * 122
        phase = (t * 0.9 + i * 0.25) % 1.0
        yy = mid + 52 - 46 * phase
        aa = int(200 * math.sin(phase * math.pi) * grow)
        if aa <= 0:
            continue
        ch = chevron_up((0, 0), 10, c(ACCENT_3, aa), width=5)
        img.alpha_composite(ch, (int(x - ch.width / 2), int(yy - ch.height / 2)))
    d = ImageDraw.Draw(img)

    s1 = ease_out_cubic((t - 1.2) / 0.5)
    if s1 > 0:
        d.text((CX, 664), "1.  kontak logam makin sempit", font=font("semi", 26),
               fill=c(INK, int(248 * s1)), anchor="ma")
    s2 = ease_out_cubic((t - 4.6) / 0.6)
    if s2 > 0:
        d.rounded_rectangle([TX + 20, 718, W - TX - 20, 794], radius=15,
                            fill=c((62, 18, 14), int(240 * s2)), outline=c(ACCENT_3, int(200 * s2)), width=2)
        d.text((CX, 733), "2.  panas tertahan di CPU,", font=font("semi", 23),
               fill=c((255, 198, 178), int(252 * s2)), anchor="ma")
        d.text((CX, 763), "tidak naik ke heatsink", font=font("semi", 23),
               fill=c((255, 198, 178), int(252 * s2)), anchor="ma")

    ea = ease_out_cubic((t - 5.6) / 0.5)
    if ea > 0:
        d.text((TX, 826), "UMUR PASTA", font=font("semi", 15), fill=c(INK_FAINT, int(230 * ea)))
        d.text((TX, 848), "3–5 tahun", font=font("bebas", 40), fill=c(ACCENT, int(248 * ea)))
        d.text((W - TX, 826), "GEJALA", font=font("semi", 15), fill=c(INK_FAINT, int(230 * ea)), anchor="ra")
        d.text((W - TX, 856), "suhu naik perlahan", font=font("semi", 22),
               fill=c(ACCENT_3, int(248 * ea)), anchor="ra")
    return img


def scene_proof(t, dur):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    grid_bg(img, t, (40, 56, 84))
    kicker(d, "hasil pengujian", y=104, color=ACCENT_2, t=t, t0=0.05)
    big_title(img, ["BEDA 16°C"], t, t0=0.12, size=98, y=144)
    d = ImageDraw.Draw(img)
    sa = ease_out_cubic((t - 0.5) / 0.5)
    d.text((TX + 4, 260), "CPU yang sama, cooler yang sama", font=font("med", 24),
           fill=c(INK_DIM, int(242 * sa)))

    base_y = 862
    bx0, bx1 = 96, 336
    for temp_v in (40, 60, 80, 100):
        yy = base_y - (temp_v - 30) / 80 * 470
        d.line([(64, yy), (W - 64, yy)], fill=c((100, 110, 130), int(58 * sa)), width=1)
        d.text((66, yy - 21), f"{temp_v}°", font=font("med", 16), fill=c((110, 120, 140), int(180 * sa)))

    for label, val, x, col, t0 in [("PAKAI PASTA", 77.5, bx0, ACCENT_4, 1.0),
                                   ("TANPA PASTA", 93.6, 384, ACCENT_3, 1.55)]:
        a = ease_out_cubic((t - t0) / 0.9)
        if a <= 0:
            continue
        hh = (val - 30) / 80 * 470 * a
        bw = 200
        grd = Image.new("RGBA", (bw, max(2, int(hh))), (0, 0, 0, 0))
        gd = ImageDraw.Draw(grd)
        for i in range(grd.height):
            f = i / grd.height
            gd.line([(0, i), (bw, i)], fill=c(mix(mix(col, (0, 0, 0), 0.30), col, f)))
        m = Image.new("L", grd.size, 0)
        ImageDraw.Draw(m).rounded_rectangle([0, 0, bw - 1, grd.height - 1], radius=14, fill=255)
        grd.putalpha(m)
        img.alpha_composite(grd, (x, int(base_y - hh)))
        d = ImageDraw.Draw(img)
        d.text((x + bw / 2, base_y - hh - 44), f"{val:.1f}°C", font=font("bebas", 44),
               fill=c(mix(col, (255, 255, 255), 0.25), int(255 * a)), anchor="ma")
        d.text((x + bw / 2, base_y + 14), label, font=font("bold", 20), fill=c(INK_DIM, int(248 * a)), anchor="ma")
    d.line([(64, base_y), (W - 64, base_y)], fill=c((140, 150, 170), 150), width=2)

    da = ease_out_cubic((t - 2.7) / 0.55)
    if da > 0:
        cy = 470
        d.rounded_rectangle([CX - 92, cy, CX + 92, cy + 60], radius=13,
                            fill=c((72, 20, 16), int(242 * da)), outline=c(ACCENT_3, int(205 * da)), width=2)
        d.text((CX, cy + 4), "+16°C", font=font("bebas", 46), fill=c((255, 196, 176), int(255 * da)), anchor="ma")

    fa = ease_out_cubic((t - 3.5) / 0.55)
    if fa > 0:
        d.rounded_rectangle([TX, 912, W - TX, 978], radius=14, fill=c((18, 21, 31), int(238 * fa)),
                            outline=c((70, 78, 96), int(200 * fa)), width=2)
        d.text((CX, 927), "Tanpa kipas: tembus 100°C lalu mati sendiri",
               font=font("semi", 21), fill=c(INK, int(242 * fa)), anchor="ma")
    return img


def scene_fix(t, dur):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    grid_bg(img, t, (36, 60, 60))
    kicker(d, "solusinya", y=104, color=ACCENT_4, t=t, t0=0.05)
    big_title(img, ["CARA BENERIN"], t, t0=0.12, size=86, y=144)

    steps = [("01", "Bersihkan pasta lama", "alkohol 90% + kain bersih", 0.8),
             ("02", "Sebutir jagung di tengah", "jangan penuhi seluruh IHS", 1.8),
             ("03", "Kencangkan sekrup menyilang", "tekanan harus rata", 2.8),
             ("04", "Cek suhu di HWiNFO", "idle & saat beban penuh", 3.8)]
    for i, (num, head, desc, t0) in enumerate(steps):
        a = ease_out_cubic((t - t0) / 0.5)
        if a <= 0:
            continue
        y = 252 + i * 88 + int((1 - a) * 24)
        d.rounded_rectangle([TX - 4, y + 2, TX + 38, y + 40], radius=10, fill=c(ACCENT_4, int(30 * a)),
                            outline=c(ACCENT_4, int(150 * a)), width=2)
        d.text((TX + 3, y + 5), num, font=font("bebas", 28), fill=c(ACCENT_4, int(240 * a)))
        d.text((TX + 54, y - 2), head, font=font("semi", 23), fill=c(INK, int(252 * a)))
        d.text((TX + 54, y + 30), desc, font=font("reg", 18), fill=c(INK_FAINT, int(242 * a)))

    # --- demonstration stage
    scy = 878
    cpu = cpu_layer(size=196, temp=q(0.10 + 0.06 * clamp((t - 7) / 3)), label="CPU", pulse_t=t)
    img.alpha_composite(cpu, (int(CX - cpu.width / 2), int(scy - cpu.height / 2)))
    d = ImageDraw.Draw(img)

    ba = ease_out_cubic((t - 4.6) / 0.6)
    if ba > 0:
        blob = paste_blob(120)
        blob = blob.resize((150, 74), Image.LANCZOS)
        blob.putalpha(blob.getchannel("A").point(lambda v: int(v * ba)))
        img.alpha_composite(blob, (int(CX - 75), int(712 - 36 * (1 - ba))))
        d = ImageDraw.Draw(img)

    pr = ease_out_cubic((t - 5.6) / 1.1)
    cool_top = lerp(512, 592, pr)
    cool = cooler_layer(width=230, height=214, fan_angle=(t * 200) % 360, hot=q(0.10))
    img.alpha_composite(cool, (int(CX - cool.width / 2), int(cool_top - 70)))
    d = ImageDraw.Draw(img)

    if pr > 0.86:
        sa = clamp((pr - 0.86) / 0.14)
        rr = 56 + 54 * sa
        d.ellipse([CX - rr, 792 - rr * 0.18, CX + rr, 792 + rr * 0.18],
                  outline=c(ACCENT_4, int(190 * sa)), width=3)
        f = font("semi", 18)
        txt = "pasta menyebar rata"
        tw = int(d.textlength(txt, font=f))
        d.rounded_rectangle([TX - 4, 830, TX + tw + 22, 866], radius=9,
                            fill=c((10, 24, 20), int(230 * sa)), outline=c(ACCENT_4, int(170 * sa)), width=2)
        d.text((TX + 8, 838), txt, font=f, fill=c(ACCENT_4, int(245 * sa)))
    # payoff: the CPU is cool again
    fa = ease_out_cubic((t - 7.6) / 0.5)
    if fa > 0:
        d.text((W - TX, 838), "47°C  ·  aman", font=font("semi", 19),
               fill=c(ACCENT_4, int(240 * fa)), anchor="ra")
    return img


def scene_outro(t, dur):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    grid_bg(img, t, (44, 58, 70))
    img.alpha_composite(radial_rgb((W, H), (CX, 470), 540, (255, 206, 80), falloff=2.0, strength=0.11))

    cpu = cpu_layer(size=286, temp=q(0.10), label="CPU", pulse_t=t)
    cpu.putalpha(cpu.getchannel("A").point(lambda v: int(v * 0.14)))
    img.alpha_composite(cpu, (int(CX - cpu.width / 2), int(676 - cpu.height / 2)))
    d = ImageDraw.Draw(img)

    a1 = ease_out_cubic((t - 0.15) / 0.55)
    lay = text_layer("SATU TETES", "bebas", 124, INK, max_w=W - 96, spacing=0.94, shadow=6)
    paste_alpha(img, lay, (CX - lay.width / 2, 172 - 18 * (1 - a1)), a1)
    a2 = ease_out_cubic((t - 0.55) / 0.55)
    lay2 = text_layer("BEDA 16°C", "bebas", 132, ACCENT, max_w=W - 96, spacing=0.94, shadow=6)
    paste_alpha(img, lay2, (CX - lay2.width / 2, 292 - 18 * (1 - a2)), a2)

    a3 = ease_out_cubic((t - 1.05) / 0.55)
    if a3 > 0:
        sub = text_layer("Pasta termal bukan pendingin.\nDia yang bikin pendingin bisa kerja.",
                         "med", 26, INK_DIM, max_w=520, spacing=1.35)
        paste_alpha(img, sub, (CX - sub.width / 2, 458 + (1 - a3) * 16), a3)

    a4 = ease_out_cubic((t - 1.7) / 0.5)
    d = ImageDraw.Draw(img)
    if a4 > 0:
        p = pulse(t, 1.6) * 0.25 + 0.75
        f = font("bold", 26)
        w = int(d.textlength("SUBSCRIBE", font=f)) + 58
        d.rounded_rectangle([CX - w / 2, 560, CX + w / 2, 560 + 60], radius=30,
                            fill=c((228, 32, 38), int(246 * a4)),
                            outline=c((255, 255, 255), int(64 * a4 * p)), width=3)
        d.text((CX, 573), "SUBSCRIBE", font=f, fill=c((255, 255, 255), int(255 * a4)), anchor="ma")
        a5 = ease_out_cubic((t - 2.2) / 0.5)
        d.text((CX, 642), "JavaScript-28", font=font("semi", 23), fill=c(ACCENT, int(242 * a5)), anchor="ma")

    a6 = ease_out_cubic((t - 2.8) / 0.5)
    if a6 > 0:
        d.rounded_rectangle([TX + 20, 792, W - TX - 20, 872], radius=16,
                            fill=c((16, 19, 28), int(230 * a6)), outline=c((80, 88, 106), int(180 * a6)), width=2)
        d.text((CX, 806), "Selanjutnya: cara cek suhu CPU", font=font("semi", 21),
               fill=c(INK, int(240 * a6)), anchor="ma")
        d.text((CX, 838), "tanpa aplikasi berat", font=font("reg", 18),
               fill=c(INK_FAINT, int(230 * a6)), anchor="ma")
    return img


SCENES = {
    "hook": scene_hook,
    "anatomy": scene_anatomy,
    "micro": scene_micro,
    "symptoms": scene_symptoms,
    "cause": scene_cause,
    "proof": scene_proof,
    "fix": scene_fix,
    "outro": scene_outro,
}
