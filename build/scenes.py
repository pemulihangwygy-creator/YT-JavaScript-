"""Scene compositions. Every animation beat is keyed to the VO timing data
(`ctx['s'][i]` = sentence i window in chapter-local seconds), so picture follows voice.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from theme import canvas  # noqa: F401

from components import (arrow_flow, brushed_plate, cooler_layer, cpu_layer, dust_specks,
                        fan_layer, flow_tube, heat_arrows, heat_plume, particle_field,
                        paste_disc, paste_dot, paste_smear)
from theme import (ACCENT, BG0, CYAN, GOOD, H, HOT, INK, INK_2, INK_3, MINT, SAFE_L,
                   SAFE_R, VIOLET, W, YELLOW, c, check_mark, clamp, dashed_line,
                   ease_in_cubic, ease_in_out, ease_out_back, ease_out_cubic,
                   ease_out_expo, ease_out_quint, font, glass, glow, lerp, mix, paste,
                   paste_c, pop, progress_ring, pulse, radial, scrim, shade, spring,
                   temp_color, text_layer, text_w, vgrad, wrap)  # noqa: F401

CX = W // 2
CONTENT_TOP = 168
CONTENT_BOT = 1032


def blend(img, painter, size=(W, H)):
    """Run draw calls on a scratch layer and composite them (keeps alpha blending san
    over already-painted content)."""
    lay = Image.new("RGBA", size, (0, 0, 0, 0))
    painter(canvas(lay))
    img.alpha_composite(lay)
    return img


def blend_layer(lay, painter):
    tmp = Image.new("RGBA", lay.size, (0, 0, 0, 0))
    painter(ImageDraw.Draw(tmp))
    lay.alpha_composite(tmp)
    return lay


# ------------------------------------------------------------------ primitives
def header(img, d, ctx, kicker, title, sub=None, t=None, y=118, size=92, accent=None):
    """Kicker + display title with staggered reveal."""
    t = ctx["t"] if t is None else t
    accent = accent or ctx["accent"]
    ka = ease_out_cubic((t - 0.05) / 0.45)
    if ka > 0:
        f = font("bold", 21)
        tw = text_w(kicker.upper(), f, 4.2)
        pill_w = tw + 42
        x0 = SAFE_L + (1 - ka) * -24
        d.rounded_rectangle([x0, y, x0 + pill_w, y + 38], radius=19, fill=c(accent, 26),
                            outline=c(accent, 150), width=2)
        d.text((x0 + 21, y + 8), kicker.upper(), font=f, fill=c(accent, 245), features=None)
        # tracking manually
        for ch in []:
            pass
    lines = title.split("\n") if isinstance(title, str) else title
    cy = y + 52
    for i, line in enumerate(lines):
        a = ease_out_cubic((t - 0.12 - i * 0.09) / 0.55)
        if a <= 0:
            cy += int(size * 0.84)
            continue
        lay = text_layer(line, "bebas", size, INK, spacing=0.94, shadow=5)
        paste(img, lay, (SAFE_L, cy + (1 - a) * 26), a)
        cy += int(size * 0.84)
    if sub:
        sa = ease_out_cubic((t - 0.5) / 0.5)
        if sa > 0:
            lay = text_layer(sub, "med", 23, INK_2, max_w=W - 2 * SAFE_L)
            paste(img, lay, (SAFE_L + 2, cy + 14 + (1 - sa) * 10), sa)
            cy += lay.height + 16
    return cy


def num_counter(v, places=0, suffix=""):
    s = f"{v:,.{places}f}".replace(",", ".")
    return s + suffix


def label_chip(img, d, xy, text, rgb, t=0.0, a=1.0, size=18, anchor="lt", fill=(10, 12, 18),
               border=True):
    f = font("semi", size)
    tw = text_w(text, f, 0.6)
    w, h = tw + 24, size + 16
    x, y = xy
    if anchor == "mt":
        x -= w / 2
    elif anchor == "rt":
        x -= w
    if a <= 0:
        return
    d.rounded_rectangle([x, y, x + w, y + h], radius=h / 2 - 2, fill=c(fill, int(215 * a)),
                        outline=c(rgb, int(190 * a)) if border else None, width=2)
    d.text((x + 12, y + (h - size) / 2 - 2), text, font=f, fill=c(rgb, int(250 * a)))


def icon_temp(d, cx, cy, s, rgb, a=1.0):
    w = max(3, int(s * 0.16))
    d.rounded_rectangle([cx - w, cy - s * 0.62, cx + w, cy + s * 0.18], radius=w, fill=c(rgb, 240 * a))
    d.ellipse([cx - s * 0.30, cy + s * 0.02, cx + s * 0.30, cy + s * 0.62], fill=c(rgb, 250 * a))
    d.ellipse([cx - s * 0.15, cy + s * 0.17, cx + s * 0.15, cy + s * 0.47], fill=c((20, 14, 14), 220 * a))
    for i in range(3):
        yy = cy - s * 0.45 + i * s * 0.20
        d.line([(cx + s * 0.42, yy), (cx + s * 0.66, yy)], fill=c(rgb, 170 * a), width=max(2, w // 2))


def icon_fan(d, cx, cy, s, rgb, a=1.0, ang=0.0):
    d.ellipse([cx - s * 0.62, cy - s * 0.62, cx + s * 0.62, cy + s * 0.62], outline=c(rgb, 200 * a),
              width=max(2, int(s * 0.07)))
    for i in range(3):
        th = math.radians(ang + i * 120)
        x1 = cx + math.cos(th) * s * 0.10
        y1 = cy + math.sin(th) * s * 0.10
        x2 = cx + math.cos(th) * s * 0.50
        y2 = cy + math.sin(th) * s * 0.50
        d.line([(x1, y1), (x2, y2)], fill=c(rgb, 230 * a), width=max(3, int(s * 0.16)))
    d.ellipse([cx - s * 0.11, cy - s * 0.11, cx + s * 0.11, cy + s * 0.11], fill=c(rgb, 240 * a))


def icon_perf(d, cx, cy, s, rgb, a=1.0):
    pts = [(cx - s * 0.62, cy - s * 0.42), (cx - s * 0.22, cy - s * 0.10),
           (cx + s * 0.06, cy - s * 0.30), (cx + s * 0.56, cy + s * 0.34)]
    d.line(pts, fill=c(rgb, 240 * a), width=max(3, int(s * 0.10)), joint="curve")
    d.line([(cx - s * 0.60, cy + s * 0.50), (cx + s * 0.62, cy + s * 0.50)], fill=c(rgb, 120 * a),
           width=max(2, int(s * 0.05)))
    ax, ay = pts[-1]
    d.polygon([(ax, ay), (ax - s * 0.26, ay - s * 0.04), (ax - s * 0.10, ay - s * 0.26)], fill=c(rgb, 240 * a))


def icon_clock(d, cx, cy, s, rgb, a=1.0):
    d.ellipse([cx - s * 0.60, cy - s * 0.60, cx + s * 0.60, cy + s * 0.60], outline=c(rgb, 220 * a),
              width=max(2, int(s * 0.08)))
    d.line([(cx, cy), (cx, cy - s * 0.36)], fill=c(rgb, 240 * a), width=max(2, int(s * 0.08)))
    d.line([(cx, cy), (cx + s * 0.26, cy + s * 0.16)], fill=c(rgb, 240 * a), width=max(2, int(s * 0.08)))


def icon_wrench(d, cx, cy, s, rgb, a=1.0):
    d.line([(cx - s * 0.45, cy + s * 0.45), (cx + s * 0.20, cy - s * 0.20)], fill=c(rgb, 240 * a),
           width=max(4, int(s * 0.16)))
    d.ellipse([cx + s * 0.10, cy - s * 0.52, cx + s * 0.58, cy - s * 0.04], outline=c(rgb, 240 * a),
              width=max(3, int(s * 0.12)))
    d.ellipse([cx - s * 0.58, cy + s * 0.20, cx - s * 0.20, cy + s * 0.58], fill=c(rgb, 240 * a))


# ================================================================== 1. HOOK
def scene_hook(ctx):
    t, img = ctx["t"], ctx["img"]
    d = canvas(img)
    s = ctx["s"]
    heat = clamp((t - s[2][0]) / 2.2) if len(s) > 2 else 0

    # backdrop: hot core bloom
    img.alpha_composite(radial((W, H), (CX, 760), 720, HOT, falloff=1.7, strength=0.06 + 0.30 * heat))
    img.alpha_composite(radial((W, H), (CX, 300), 620, YELLOW, falloff=2.2, strength=0.05))

    header(img, d, ctx, "episode 01  ·  thermal", "TANPA\nPASTA\nTERMAL?", size=94)

    # ---- stage
    st = ctx["stage"]
    cam = 1.0 + 0.035 * ease_out_cubic(t / 10)
    if cam != 1.0:
        pass  # push handled by stage scaling below
    cpu = cpu_layer(size=int(292 * cam), temp=lerp(0.12, 0.95, ease_in_out((t - s[2][0]) / 3.2)))
    paste_c(img, cpu, (CX, 806))

    # cooler drops on sentence 1
    drop = spring((t - s[1][0]) / 1.15, 3.0, 5.2) if len(s) > 1 else 1
    hover = 1 - clamp(drop)
    cool_y = lerp(556, 646, clamp(drop)) + math.sin(t * 2.4) * 9 * hover
    tilt = math.sin(t * 1.6) * 2.6 * hover
    cool = cooler_layer(width=int(330 * cam), height=int(286 * cam),
                        fan_angle=(t * (150 + 1100 * heat)) % 360, hot=lerp(0.1, 0.85, heat),
                        rpm=("MAX" if heat > 0.45 else None), fan_pct=0.35 + 0.65 * heat)
    paste_c(img, cool, (CX, cool_y), a=1.0, rot=tilt)
    d = canvas(img)

    # heat plume creeping out of the seam
    if heat > 0.05:
        pl = heat_plume(300, 210, t, temp=0.75, count=14, seed=3)
        paste(img, pl, (CX - 150, cool_y + 92), a=0.85 * heat)
        d = canvas(img)
        img.alpha_composite(heat_arrows(CX - 250, 676, 140, 150, t, count=3, rgb=HOT, alpha=190 * heat))
        img.alpha_composite(heat_arrows(CX + 110, 676, 140, 150, t, count=3, rgb=HOT, alpha=190 * heat))

    # critical badge
    ba = ease_out_back((t - s[2][0] - 0.9) / 0.5) if len(s) > 2 else 0
    if ba > 0:
        shake = math.sin(t * 30) * 2.5 * ba
        w, h = 236, 92
        x0, y0 = CX - w / 2 + shake, 1010 - h
        d.rounded_rectangle([x0, y0, x0 + w, y0 + h], radius=18, fill=c((176, 26, 22), int(240 * ba)),
                            outline=c((255, 196, 150), int(210 * ba)), width=2)
        d.text((x0 + 20, y0 + 10), "102°C", font=font("bebas", 56), fill=c((255, 244, 232), int(255 * ba)))
        d.text((x0 + 22, y0 + 66), "THERMAL TRIP", font=font("bold", 15), fill=c((255, 202, 178), int(240 * ba)))
        d.text((x0 + w - 20, y0 + 20), "!", font=font("bebas", 46), fill=c((255, 230, 210), int(220 * ba)), anchor="ra")
    return img


# ================================================================== 2. ANATOMY
def scene_anatomy(ctx):
    t, img = ctx["t"], ctx["img"]
    d = canvas(img)
    s = ctx["s"]

    header(img, d, ctx, "susunan", "3 LAPISAN", sub="Yang memisahkan chip CPU dari pendinginnya", size=78)

    # exploded assembly, centred, breathing room on both sides for labels
    sep = ease_out_cubic((t - s[1][0] + 0.15) / 1.1) if len(s) > 1 else 1
    y_cool = lerp(510, 470, sep)
    y_paste = lerp(600, 640, sep)
    y_cpu = 846

    cpu = cpu_layer(size=236, temp=0.22, label="CPU")
    paste_c(img, cpu, (CX - 44, y_cpu))
    pa = ease_out_cubic((t - s[1][0]) / 0.7) if len(s) > 1 else 1
    if pa > 0:
        paste_c(img, paste_disc(210, 44), (CX - 44, y_paste), a=pa, scale=0.96 + 0.04 * pa)
    cool = cooler_layer(width=252, height=218, fan_angle=(t * 120) % 360, hot=0.12, fan_pct=0.35)
    paste_c(img, cool, (CX - 44, y_cool))
    d = canvas(img)

    # leader lines to the right column
    lb = ease_out_cubic((t - s[1][0] - 0.3) / 0.5) if len(s) > 1 else 0
    if lb > 0:
        rows = [(y_cool + 20, "COOLER", "aluminium + heatpipe", CYAN, 0.0),
                (y_paste + 4, "PASTA", "±0,05 mm", MINT, 0.16),
                (y_cpu + 8, "CPU", "IHS + die", YELLOW, 0.32)]
        for i, (yy, name, note, rgb, delay) in enumerate(rows):
            a = ease_out_cubic((t - s[1][0] - 0.3 - delay) / 0.5)
            if a <= 0:
                continue
            x_start = CX + 96
            x_end = W - SAFE_L - 6
            dashed_line(d, (x_start, yy), (x_start + (x_end - x_start) * a, yy), rgb, width=2,
                        dash=6, gap=5, alpha=int(170 * a))
            d.ellipse([x_start + (x_end - x_start) * a - 3, yy - 3, x_start + (x_end - x_start) * a + 3, yy + 3],
                      fill=c(rgb, int(230 * a)))
            lab = text_layer(name, "bold", 17, rgb, alpha=int(250 * a))
            img.alpha_composite(lab, (int(x_end - lab.width - 2), int(yy - 30)))
            note_l = text_layer(note, "reg", 12, INK_3, max_w=140, alpha=int(220 * a))
            img.alpha_composite(note_l, (int(x_end - note_l.width - 2), int(yy + 6)))
            d = canvas(img)

    # note strip under the deck line
    ca = ease_out_cubic((t - s[2][0]) / 0.6) if len(s) > 2 else 0
    if ca > 0:
        card, pad = glass((W - 2 * SAFE_L, 78), radius=16, fill=(16, 20, 30), alpha=int(238 * ca),
                          border=MINT, border_a=int(110 * ca), glow_rgb=MINT, glow_a=int(70 * ca))
        img.alpha_composite(card, (int(SAFE_L - pad), int(286 - pad)))
        d = canvas(img)
        d.ellipse([SAFE_L + 16, 306, SAFE_L + 46, 336], fill=c(MINT, int(40 * ca)),
                  outline=c(MINT, int(190 * ca)), width=2)
        check_mark(d, (SAFE_L + 31, 321), 17, MINT, int(240 * ca), w=4)
        lay = text_layer("Bukan pendingin — tugasnya mengisi celah", "semi", 18, INK, alpha=int(250 * ca))
        img.alpha_composite(lay, (int(SAFE_L + 58), int(306 + (1 - ca) * 8)))
        d = canvas(img)
    return img


# ================================================================== 3. MICRO
def scene_micro(ctx):
    t, img = ctx["t"], ctx["img"]
    d = canvas(img)
    s = ctx["s"]

    header(img, d, ctx, "skala mikro", "CELAH UDARA", sub=None, size=76)

    px0, py0, px1, py1 = SAFE_L - 4, 300, W - SAFE_L + 4, 592
    a_in = ease_out_cubic((t - s[0][0] + 0.2) / 0.6)
    band = 58
    mid = py0 + 198
    top_face = mid - band / 2
    bot_face = mid + band / 2
    rng = np.random.default_rng(5)
    rough = ease_out_cubic((t - s[1][0]) / 1.3) if len(s) > 1 else 1

    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = canvas(lay)
    ld.rounded_rectangle([px0, py0, px1, py1], radius=20, fill=c((11, 13, 20), 255),
                         outline=c((72, 80, 98), 230), width=2)

    # --- cooler block with a machined, rough underside
    ld.rectangle([px0 + 3, py0 + 3, px1 - 3, top_face], fill=c((182, 134, 92)))
    ld.rectangle([px0 + 3, top_face - 46, px1 - 3, top_face], fill=c((206, 160, 112)))
    prof_t = []
    step = 8
    for x in range(int(px0 + 4), int(px1 - 4), step):
        f = (x - px0) / (px1 - px0)
        h = 4 + (0.55 + 0.45 * math.sin(f * 17.0)) * 15 * rough + 2.4 * math.sin(f * 57) * rough
        prof_t.append((x, top_face - h))
    ld.polygon([(px0 + 3, top_face)] + prof_t + [(px1 - 4, top_face)], fill=c((206, 160, 112)))
    ld.line(prof_t, fill=c((96, 62, 38), 250), width=4)
    ld.line([(x, y - 2) for x, y in prof_t], fill=c((246, 214, 178), 110), width=1)

    # --- CPU block with a rough top
    ld.rectangle([px0 + 3, bot_face, px1 - 3, py1 - 3], fill=c((96, 104, 122)))
    ld.rectangle([px0 + 3, bot_face, px1 - 3, bot_face + 46], fill=c((126, 136, 156)))
    prof_b = []
    for x in range(int(px0 + 4), int(px1 - 4), step):
        f = (x - px0) / (px1 - px0)
        h = 4 + (0.55 + 0.45 * math.cos(f * 15.0 + 1.1)) * 15 * rough + 2.4 * math.sin(f * 63) * rough
        prof_b.append((x, bot_face + h))
    ld.polygon([(px0 + 3, bot_face)] + prof_b + [(px1 - 4, bot_face)], fill=c((126, 136, 156)))
    ld.line(prof_b, fill=c((40, 48, 64), 250), width=4)
    ld.line([(x, y + 2) for x, y in prof_b], fill=c((214, 226, 244), 90), width=1)

    # brushed texture in both blocks
    tex = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    td = canvas(tex)
    for _ in range(60):
        x = rng.uniform(px0 + 14, px1 - 20)
        y = rng.uniform(py0 + 60, top_face - 24)
        td.line([(x, y), (x + rng.uniform(14, 70), y)], fill=c((244, 216, 182), rng.uniform(18, 54)), width=1)
        x2 = rng.uniform(px0 + 14, px1 - 20)
        y2 = rng.uniform(bot_face + 26, py1 - 12)
        td.line([(x2, y2), (x2 + rng.uniform(14, 70), y2)], fill=c((206, 220, 240), rng.uniform(14, 46)), width=1)
    lay.alpha_composite(tex)

    # gap: air pockets, then paste flood
    air_a = ease_out_cubic((t - s[3][0]) / 1.0) if len(s) > 3 else 0
    if air_a > 0:
        air = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ad = ImageDraw.Draw(air)
        ad.rectangle([px0 + 4, top_face, px1 - 4, bot_face], fill=c((150, 40, 26), int(48 * air_a)))
        for i in range(20):
            ax = px0 + 26 + i * (px1 - px0 - 52) / 19
            ay = mid + math.sin(i * 1.7 + t * 0.9) * (band * 0.16)
            r = 4.5 + 2.4 * math.sin(i * 2.3)
            ad.ellipse([ax - r, ay - r, ax + r, ay + r], fill=c((255, 120, 84), int(210 * air_a)))
        lay.alpha_composite(air.filter(ImageFilter.GaussianBlur(3)))

    fill_a = ease_in_out((t - s[3][0] - 2.0) / 1.6) if len(s) > 3 else 0
    if fill_a > 0:
        fl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        fd = ImageDraw.Draw(fl)
        h = band * fill_a
        fd.rectangle([px0 + 4, mid - h / 2, px1 - 4, mid + h / 2], fill=c((230, 236, 248), 242))
        fd.line([(px0 + 4, mid - h / 2), (px1 - 4, mid - h / 2)], fill=(255, 255, 255, 190), width=2)
        lay.alpha_composite(fl)

    # chrome: label pill, scale bar, scan line
    ld.rounded_rectangle([px0 + 12, py0 + 10, px0 + 266, py0 + 44], radius=8, fill=c((6, 8, 12), 225))
    ld.text((px0 + 24, py0 + 15), "POTONGAN MELINTANG  ·  ×1000", font=font("bold", 16),
            fill=c((186, 196, 214), 245))
    scan = int(px0 + ((t * 130) % (px1 - px0)))
    ld.line([(scan, py0 + 52), (scan, py1 - 12)], fill=c((150, 220, 255), 26), width=2)
    # scale bar, top-right of the frame
    sb = px1 - 118
    ld.line([(sb, py0 + 34), (sb + 74, py0 + 34)], fill=c((210, 220, 236), 190), width=2)
    ld.line([(sb, py0 + 28), (sb, py0 + 40)], fill=c((210, 220, 236), 190), width=2)
    ld.line([(sb + 74, py0 + 28), (sb + 74, py0 + 40)], fill=c((210, 220, 236), 190), width=2)
    ld.text((sb + 38, py0 + 12), "9 µm", font=font("med", 12), fill=c((196, 206, 222), 220), anchor="ma")
    ld.rounded_rectangle([px0, py0, px1, py1], radius=20, outline=c((80, 88, 106), 230), width=2)
    if a_in < 1:
        lay.putalpha(lay.getchannel("A").point(lambda v: int(v * a_in)))
    img.alpha_composite(lay)
    d = canvas(img)

    lb = ease_out_cubic((t - s[1][0] - 0.5) / 0.5) if len(s) > 1 else 0
    if lb > 0:
        for yy, txt, rgb in ((py0 + 52, "COOLER", (232, 190, 146)), (py1 - 58, "CPU", (214, 226, 244))):
            lay = text_layer(txt, "semi", 16, rgb, alpha=int(235 * lb))
            img.alpha_composite(lay, (int(px0 + 16), int(yy)))
            d = canvas(img)

    # ---- stat cards: 1% contact, 99% air
    c1 = ease_out_cubic((t - s[2][0]) / 0.8) if len(s) > 2 else 0
    c2 = ease_out_cubic((t - s[3][0]) / 0.8) if len(s) > 3 else 0
    y_stat, cw, chh = 612, (W - 2 * SAFE_L - 14) / 2, 128
    for i, (val, unit, note, rgb, a) in enumerate([("1", "%", "kontak logam", YELLOW, c1),
                                                   ("99", "%", "celah udara", HOT, c2)]):
        if a <= 0:
            continue
        x = SAFE_L + i * (cw + 14)
        card, pad = glass((int(cw), chh), radius=18, fill=(17, 20, 30), alpha=int(240 * a),
                          border=rgb, border_a=int(130 * a), glow_rgb=rgb, glow_a=int(70 * a))
        img.alpha_composite(card, (int(x - pad), int(y_stat - pad)))
        d = canvas(img)
        d.text((x + 18, y_stat + 8), val, font=font("bebas", 62), fill=c(rgb, int(255 * a)))
        vw = text_w(val, font("bebas", 62))
        d.text((x + 22 + vw, y_stat + 26), unit, font=font("bebas", 28), fill=c(rgb, int(230 * a)))
        d.text((x + 18, y_stat + 74), note, font=font("semi", 15), fill=c(INK_2, int(240 * a)))
        # fill bar
        frac = 0.02 if i == 0 else 0.98
        d.rounded_rectangle([x + 18, y_stat + 100, x + cw - 20, y_stat + 114], radius=7,
                            fill=c((44, 48, 60), int(230 * a)))
        d.rounded_rectangle([x + 18, y_stat + 100, x + 18 + max(6, (cw - 38) * frac * a), y_stat + 114],
                            radius=7, fill=c(rgb, int(240 * a)))

    # ---- air conductivity card
    ca = ease_out_cubic((t - s[4][0]) / 0.7) if len(s) > 4 else 0
    if ca > 0:
        y0 = 762
        card, pad = glass((W - 2 * SAFE_L, 172), radius=20, fill=(14, 17, 25), alpha=int(242 * ca),
                          border=HOT, border_a=int(110 * ca))
        img.alpha_composite(card, (int(SAFE_L - pad), int(y0 - pad)))
        d = canvas(img)
        d.text((SAFE_L + 20, y0 + 12), "DAYA HANTAR PANAS", font=font("bold", 12), fill=c(INK_3, int(220 * ca)))
        d.text((SAFE_L + 20, y0 + 30), "0,026", font=font("bebas", 46), fill=c(HOT, int(255 * ca)))
        d.text((SAFE_L + 116, y0 + 52), "W/m·K", font=font("semi", 15), fill=c(INK_2, int(230 * ca)))
        bars = [("tembaga", 400, CYAN, 0.0, "~400"), ("pasta", 8, MINT, 0.1, "~8"), ("udara", 0.026, HOT, 0.2, "0,026")]
        bx = SAFE_L + 214
        bmax = W - SAFE_L - 22 - bx
        for i, (name, val, rgb, delay, lab) in enumerate(bars):
            aa = ease_out_cubic((t - s[4][0] - delay - 0.2) / 0.7)
            if aa <= 0:
                continue
            by = y0 + 30 + i * 42
            d.text((bx, by - 15), name, font=font("med", 12), fill=c(INK_3, int(220 * aa)))
            frac = {400: 1.0, 8: 0.40, 0.026: 0.05}[val]
            d.rounded_rectangle([bx, by, bx + bmax, by + 11], radius=5, fill=c((255, 255, 255), int(14 * aa)))
            d.rounded_rectangle([bx, by, bx + max(7, bmax * frac * aa), by + 11], radius=5, fill=c(rgb, int(242 * aa)))
            d.text((bx + bmax, by - 14), lab, font=font("semi", 12), fill=c(rgb, int(238 * aa)), anchor="ra")
    if len(s) > 5:
        da2 = ease_out_cubic((t - s[5][0]) / 0.6)
        if da2 > 0:
            yy = 960
            d.rounded_rectangle([SAFE_L, yy, W - SAFE_L, yy + 56], radius=14, fill=c((34, 16, 13), int(240 * da2)),
                                outline=c(HOT, int(180 * da2)), width=2)
            d.text((SAFE_L + 18, yy + 14), "15.000× lebih rendah dari tembaga", font=font("semi", 19),
                   fill=c((255, 206, 190), int(252 * da2)))
    return img


# ================================================================== 4. SYMPTOMS
def scene_symptoms(ctx):
    t, img = ctx["t"], ctx["img"]
    d = canvas(img)
    s = ctx["s"]
    header(img, d, ctx, "gejala", "EFEKNYA", sub="Muncul berurutan saat celah dibiarkan", size=84)

    # ---- live graph: temperature climbing then throttling
    gx0, gy0, gx1, gy1 = SAFE_L, 322, W - SAFE_L, 560
    ga = ease_out_cubic((t - s[0][0] + 0.2) / 0.6)
    if ga > 0:
        card, pad = glass((gx1 - gx0, gy1 - gy0), radius=20, fill=(13, 16, 24), alpha=238,
                          border=(90, 100, 120), border_a=int(90 * ga))
        img.alpha_composite(card, (int(gx0 - pad), int(gy0 - pad)))
        d = canvas(img)
        d.text((gx0 + 18, gy0 + 14), "SUHU PAKET CPU", font=font("bold", 14), fill=c(INK_3, int(230 * ga)))
        for tv in (40, 70, 100):
            yy = gy1 - 18 - (tv - 30) / 80 * (gy1 - gy0 - 46)
            d.line([(gx0 + 14, yy), (gx1 - 14, yy)], fill=c((110, 120, 140), int(40 * ga)), width=1)
            d.text((gx0 + 18, yy - 15), f"{tv}°", font=font("med", 11), fill=c((130, 140, 158), int(200 * ga)))
        # curve
        prog = ease_in_out((t - s[0][0]) / 3.6) if len(s) > 1 else 0
        if prog > 0:
            n = 90
            pts = []
            for i in range(n):
                f = i / (n - 1)
                if f > prog:
                    break
                temp = lerp(38, 103, ease_out_cubic(f * 1.25))
                if f > 0.72:
                    temp = 101 + math.sin(f * 40) * 1.2
                x = gx0 + 16 + f * (gx1 - gx0 - 32)
                y = gy1 - 18 - (temp - 30) / 80 * (gy1 - gy0 - 46)
                pts.append((x, y))
            if len(pts) > 1:
                d.line(pts, fill=c(temp_color(clamp(prog)), int(255 * ga)), width=4, joint="curve")
                d.ellipse([pts[-1][0] - 5, pts[-1][1] - 5, pts[-1][0] + 5, pts[-1][1] + 5],
                          fill=c((255, 255, 255), int(240 * ga)))
        # throttle marker on sentence 2
        ta = ease_out_back((t - s[1][0] - 0.3) / 0.5) if len(s) > 1 else 0
        if ta > 0:
            yy = gy1 - 18 - (100 - 30) / 80 * (gy1 - gy0 - 46)
            d.line([(gx0 + 14, yy), (gx1 - 14, yy)], fill=c(HOT, int(190 * ta)), width=1)
            d.rounded_rectangle([gx1 - 126, yy - 34, gx1 - 14, yy - 6], radius=7, fill=c((150, 30, 24), int(235 * ta)))
            d.text((gx1 - 20, yy - 31), "THROTTLE", font=font("bold", 13), fill=c((255, 220, 205), int(245 * ta)), anchor="ra")

    # ---- symptom cards (sentences 2..4)
    cards = [
        (s[1][0] + 0.35, "100°C", "CPU menyentuh batas, clock diturunkan otomatis", HOT, icon_temp),
        (s[3][0], "KIPAS MAX", "Putaran naik penuh, suara jadi berisik", CYAN, icon_fan),
        (s[4][0], "PERFORMA −", "Render dan compile jauh lebih lambat", YELLOW, icon_perf),
    ]
    y = 584
    for i, (t0, head, desc, rgb, icon) in enumerate(cards):
        a = spring((t - t0) / 0.6, 2.6, 6.5)
        if a <= 0:
            continue
        h = 112
        x_off = (1 - clamp(a)) * 60
        card, pad = glass((W - 2 * SAFE_L, h), radius=18, fill=(17, 20, 30), alpha=int(235 * clamp(a)),
                          border=rgb, border_a=int(120 * clamp(a)), glow_rgb=rgb, glow_a=int(60 * clamp(a)))
        img.alpha_composite(card, (int(SAFE_L - pad + x_off), int(y - pad)))
        d = canvas(img)
        d.ellipse([SAFE_L + 18 + x_off, y + 26, SAFE_L + 84 + x_off, y + 92], fill=c(rgb, int(26 * a)),
                  outline=c(rgb, int(150 * a)), width=2)
        icon(d, SAFE_L + 51 + x_off, y + 59, 30, rgb, clamp(a))
        lay = text_layer(head, "bold", 23, INK, alpha=int(255 * clamp(a)))
        img.alpha_composite(lay, (int(SAFE_L + 102 + x_off), int(y + 22)))
        desc_l = text_layer(desc, "reg", 16, INK_2, max_w=W - SAFE_L - 122, alpha=int(235 * clamp(a)))
        img.alpha_composite(desc_l, (int(SAFE_L + 102 + x_off), int(y + 58)))
        d = canvas(img)
        d.line([(SAFE_L + 102 + x_off, y + h - 16), (SAFE_L + 142 + x_off, y + h - 16)], fill=c(rgb, int(120 * a)), width=2)
        y += h + 10
    return img


# ================================================================== 5. CAUSE
def scene_cause(ctx):
    t, img = ctx["t"], ctx["img"]
    d = canvas(img)
    s = ctx["s"]
    header(img, d, ctx, "penyebab", "PASTA TUA", sub="Bukan lupa pasang — tapi lapisan yang sudah rusak", size=84)

    px0, py0, px1, py1 = SAFE_L - 4, 330, W - SAFE_L + 4, 720
    a_in = ease_out_cubic((t - s[0][0] + 0.2) / 0.6)
    grow = ease_in_out((t - s[1][0]) / 5.2) if len(s) > 1 else 0
    gap = 8 + 34 * grow
    band_off = 6
    mid = (py0 + py1) / 2 - 10

    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = canvas(lay)
    ld.rounded_rectangle([px0, py0, px1, py1], radius=20, fill=c((12, 14, 21), 255), outline=c((82, 68, 62), 235), width=2)
    ld.rectangle([px0 + 3, py0 + 3, px1 - 3, mid - gap / 2], fill=c((182, 132, 92)))
    ld.rectangle([px0 + 3, mid - gap / 2 - 34, px1 - 3, mid - gap / 2], fill=c((214, 170, 122)))
    ld.rectangle([px0 + 3, mid + gap / 2, px1 - 3, py1 - 3], fill=c((96, 104, 122)))
    ld.rectangle([px0 + 3, mid + gap / 2, px1 - 3, mid + gap / 2 + 34], fill=c((134, 144, 164)))

    # dried paste crust with cracks
    rng = np.random.default_rng(11)
    crust = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cd = ImageDraw.Draw(crust)
    total_pieces = 9
    for side in (0, 1):
        for i in range(total_pieces):
            if i > total_pieces * (0.35 + 0.55 * grow):
                continue
            x = px0 + 46 + i * (px1 - px0 - 92) / (total_pieces - 1) + rng.uniform(-12, 12)
            base_y = mid - gap / 2 - 2 if side == 0 else mid + gap / 2 + 2
            w = rng.uniform(34, 62)
            h = rng.uniform(5, 9)
            y0 = base_y - h if side == 0 else base_y
            cd.rounded_rectangle([x - w / 2, y0, x + w / 2, y0 + h], radius=3, fill=c((186, 180, 170), 245))
            cd.line([(x - w / 2 + 4, y0 + 1), (x + w / 2 - 4, y0 + 1)], fill=c((236, 232, 224), 120), width=1)
            for _ in range(2):
                sx = x + rng.uniform(-14, 14)
                cd.line([(sx, y0), (sx + rng.uniform(-7, 7), y0 + h)], fill=c((70, 64, 58), 235), width=2)
    crust.putalpha(crust.getchannel("A").point(lambda v: int(v * clamp(t / 1.0))))
    lay.alpha_composite(crust)

    # heat trapped in the widening gap
    if grow > 0.02:
        heat = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        hd = ImageDraw.Draw(heat)
        hd.rectangle([px0 + 4, mid - gap / 2, px1 - 4, mid + gap / 2], fill=c((255, 92, 54), int(40 + 120 * grow)))
        for i in range(12):
            ax = px0 + 34 + i * (px1 - px0 - 68) / 11
            r = 5 + 3 * math.sin(t * 3 + i)
            hd.ellipse([ax - r, mid - r * 0.6, ax + r, mid + r * 0.6], fill=c((255, 204, 110), int(130 * grow)))
        lay.alpha_composite(heat.filter(ImageFilter.GaussianBlur(10)))

    ld.rounded_rectangle([px0, py0, px1, py1], radius=20, outline=c((88, 72, 66), 240), width=2)
    ld.rounded_rectangle([px0 + 12, py0 + 10, px0 + 268, py0 + 44], radius=8, fill=c((6, 5, 8), 220))
    ld.text((px0 + 24, py0 + 15), "PERBESAR  ·  CELAH MELEBAR", font=font("bold", 16), fill=c((208, 170, 148), 240))
    if a_in < 1:
        lay.putalpha(lay.getchannel("A").point(lambda v: int(v * a_in)))
    img.alpha_composite(lay)
    d = canvas(img)

    # heat chevrons rising inside the gap
    img.alpha_composite(heat_arrows(px0 + 40, mid + band_off - 34, px1 - px0 - 80, 96, t, count=4,
                                    rgb=HOT, alpha=170 * grow))
    d = canvas(img)

    # ---- timeline: 3-5 years (sentence 1)
    ta = ease_out_cubic((t - s[1][0] - 0.4) / 0.6) if len(s) > 1 else 0
    if ta > 0:
        yt = 776
        d.text((SAFE_L, yt - 30), "UMUR PASTA TERMAL", font=font("bold", 14), fill=c(INK_3, int(220 * ta)))
        d.rounded_rectangle([SAFE_L, yt, W - SAFE_L, yt + 6], radius=3, fill=c((46, 50, 62), int(220 * ta)))
        prog = ease_in_out((t - s[1][0] - 0.6) / 2.4)
        d.rounded_rectangle([SAFE_L, yt, SAFE_L + (W - 2 * SAFE_L) * prog, yt + 6], radius=3,
                            fill=c(mix(YELLOW, HOT, prog), int(240 * ta)))
        for i in range(6):
            x = SAFE_L + i * (W - 2 * SAFE_L) / 5
            d.line([(x, yt - 4), (x, yt + 10)], fill=c(INK_3, int(180 * ta)), width=2)
            d.text((x, yt + 16), f"{i}", font=font("med", 12), fill=c(INK_3, int(180 * ta)), anchor="ma")
        d.text((W - SAFE_L, yt + 16), "tahun", font=font("med", 12), fill=c(INK_3, int(180 * ta)), anchor="ra")
        # milestones: both get a dot, stickers live on two rows so they never collide
        for j, (yr, txt, rgb) in enumerate(((3, "mengeras", YELLOW), (5, "retak", HOT))):
            x = SAFE_L + (W - 2 * SAFE_L) * yr / 5
            aa = clamp(prog * 5 - yr + 0.4)
            if aa <= 0:
                continue
            d.ellipse([x - 7, yt - 3, x + 7, yt + 11], fill=c(rgb, int(250 * aa)))
            ly = yt + (36 if j == 0 else 74)
            label_chip(img, d, (x, ly), txt, rgb, a=aa, size=14, anchor="mt")
            d = canvas(img)

    # ---- outcome (sentence 2)
    oa = ease_out_cubic((t - s[2][0]) / 0.6) if len(s) > 2 else 0
    if oa > 0:
        card, pad = glass((W - 2 * SAFE_L, 96), radius=18, fill=(28, 15, 14), alpha=int(238 * oa),
                          border=HOT, border_a=int(140 * oa), glow_rgb=HOT, glow_a=int(90 * oa))
        img.alpha_composite(card, (int(SAFE_L - pad), int(872 - pad)))
        d = canvas(img)
        d.ellipse([SAFE_L + 18, 892, SAFE_L + 54, 928], fill=c(HOT, int(40 * oa)), outline=c(HOT, int(180 * oa)), width=2)
        d.text((SAFE_L + 36, 902), "!", font=font("bebas", 26), fill=c(HOT, int(250 * oa)), anchor="ma")
        lay = text_layer("Panas tertahan: kontak menyempit, celah udara melebar", "semi", 19, (255, 208, 190), alpha=int(250 * oa))
        img.alpha_composite(lay, (int(SAFE_L + 66), int(890 + (1 - oa) * 8)))
        d = canvas(img)
    return img


# ================================================================== 6. PROOF
def scene_proof(ctx):
    t, img = ctx["t"], ctx["img"]
    d = canvas(img)
    s = ctx["s"]
    header(img, d, ctx, "data uji", "SELISIH 16°C", sub="CPU sama, cooler sama, beban penuh", size=84)

    base_y = 916
    bx0, bw = 122, 178
    positions = [bx0, 386]

    # axis
    ax_a = ease_out_cubic((t - s[0][0] + 0.1) / 0.6)
    if ax_a > 0:
        d.text((SAFE_L, 292), "SUHU PAKET  ·  BEBAN PENUH 15 MENIT", font=font("bold", 12),
               fill=c(INK_3, int(220 * ax_a)))
        blend(img, lambda dd: dd.rounded_rectangle([SAFE_L, 316, SAFE_L + 132, 350], radius=10,
                                                   fill=(20, 34, 30, 210)))
        d.text((SAFE_L + 14, 322), "UJI LAB", font=font("bold", 13), fill=c(GOOD, int(240 * ax_a)))
        d.text((SAFE_L + 86, 322), "i3-10105F", font=font("med", 13), fill=c(INK_2, int(220 * ax_a)))
    if ax_a > 0:
        for tv in (40, 60, 80, 100):
            yy = base_y - (tv - 30) / 80 * 470
            d.line([(SAFE_L, yy), (W - SAFE_L, yy)], fill=c((110, 120, 140), int(46 * ax_a)), width=1)
            d.text((SAFE_L, yy - 16), f"{tv}°", font=font("med", 12), fill=c((118, 128, 146), int(190 * ax_a)))
        d.line([(SAFE_L, base_y), (W - SAFE_L, base_y)], fill=c((150, 160, 178), int(140 * ax_a)), width=2)

    bars = [(0, 77.5, "PAKAI PASTA", GOOD, s[1][0], True), (1, 93.6, "TANPA PASTA", HOT, s[2][0], False)]
    for idx, val, label, rgb, t0, good in bars:
        a = ease_out_expo((t - t0) / 0.9)
        if a <= 0:
            continue
        hh = (val - 30) / 80 * 470 * a
        x = positions[idx]
        grd = vgrad((bw, max(2, int(hh))), [(0.0, shade(rgb, 1.12)), (1.0, shade(rgb, 0.72))])
        m = Image.new("L", grd.size, 0)
        ImageDraw.Draw(m).rounded_rectangle([0, 0, bw - 1, grd.height - 1], radius=12, fill=255)
        grd.putalpha(m)
        img.alpha_composite(grd, (x, int(base_y - hh)))
        d = canvas(img)
        # gloss (composited so it lightens instead of punching through)
        blend(img, lambda dd, x=x, hh=hh: dd.rounded_rectangle(
            [x + 8, int(base_y - hh) + 6, x + 26, int(base_y - 6)], radius=8,
            fill=(255, 255, 255, 38)))
        if a > 0.98:
            d.text((x + bw / 2, base_y - hh - 44), f"{val:.1f}°C".replace(".", ","),
                   font=font("bebas", 42), fill=c(shade(rgb, 1.18)), anchor="ma")
        lay = text_layer(label, "bold", 17, INK_2, alpha=int(250 * a))
        img.alpha_composite(lay, (int(x + bw / 2 - lay.width / 2), int(base_y + 14)))
        d = canvas(img)

    # delta bracket on sentence 3
    da = ease_out_back((t - s[3][0] - 0.2) / 0.6) if len(s) > 3 else 0
    if da > 0:
        y1 = base_y - (77.5 - 30) / 80 * 470
        y2 = base_y - (93.6 - 30) / 80 * 470
        xb = 366
        d.line([(xb, y1), (xb + 12, y1), (xb + 12, y2), (xb, y2)], fill=c(YELLOW, int(230 * da)), width=2)
        mid = (y1 + y2) / 2
        lay = text_layer("+16°C", "bebas", 40, YELLOW, alpha=int(255 * da))
        d.rounded_rectangle([xb - lay.width / 2 - 14, mid - lay.height / 2 - 6, xb + lay.width / 2 + 14,
                             mid + lay.height / 2 + 6], radius=12, fill=c((40, 34, 12), int(240 * da)),
                            outline=c(YELLOW, int(190 * da)), width=2)
        img.alpha_composite(lay, (int(xb - lay.width / 2), int(mid - lay.height / 2)))
        d = canvas(img)

    # insight strip
    ia = ease_out_cubic((t - s[3][0] - 0.6) / 0.5) if len(s) > 3 else 0
    if ia > 0:
        d.rounded_rectangle([SAFE_L, 962, W - SAFE_L, 1012], radius=14, fill=c((16, 19, 28), int(238 * ia)),
                            outline=c((84, 94, 116), int(180 * ia)), width=2)
        d.text((SAFE_L + 18, 976), "Selisih 16°C hanya dari satu lapisan tipis",
               font=font("semi", 19), fill=c(INK, int(245 * ia)))
    return img


# ================================================================== 7. FIX
def scene_fix(ctx):
    t, img = ctx["t"], ctx["img"]
    d = canvas(img)
    s = ctx["s"]
    header(img, d, ctx, "solusi", "4 LANGKAH", sub="Bisa dikerjakan sendiri di rumah", size=80)

    steps = [
        ("01", "Bersihkan pasta lama", "alkohol 90%", icon_wrench, s[1][0]),
        ("02", "Sebutir jagung di tengah", "jangan penuhi IHS", icon_clock, s[2][0]),
        ("03", "Kencangkan menyilang", "tekanan rata", icon_fan, s[3][0]),
        ("04", "Cek suhu", "idle & beban", icon_temp, s[4][0]),
    ]
    cw = (W - 2 * SAFE_L - 14) / 2
    chh = 108
    for i, (num, head, note, icon, t0) in enumerate(steps):
        a = spring((t - t0) / 0.55, 2.8, 7.0)
        if a <= 0:
            continue
        col = i % 2
        row = i // 2
        x = SAFE_L + col * (cw + 14)
        y = 300 + row * (chh + 14)
        done = t > t0 + 1.4
        card, pad = glass((int(cw), chh), radius=16, fill=(15, 24, 22), alpha=int(232 * clamp(a)),
                          border=MINT, border_a=int(80 * clamp(a)))
        img.alpha_composite(card, (int(x - pad + (1 - clamp(a)) * 26), int(y - pad)))
        d = canvas(img)
        d.rounded_rectangle([x + 14, y + 14, x + 52, y + 52], radius=9,
                            fill=c(MINT, int(30 * a)), outline=c(MINT, int(150 * a)), width=2)
        d.text((x + 24, y + 18), num, font=font("bebas", 24), fill=c(MINT, int(245 * a)))
        lay = text_layer(head, "semi", 17, INK, max_w=int(cw - 34), alpha=int(255 * clamp(a)))
        img.alpha_composite(lay, (int(x + 14), int(y + 58)))
        note_l = text_layer(note, "reg", 13, INK_3, alpha=int(225 * clamp(a)))
        img.alpha_composite(note_l, (int(x + 14), int(y + 82)))
        d = canvas(img)
        icon(d, x + cw - 34, y + 34, 19, MINT, clamp(a))
        if done:
            d.ellipse([x + cw - 64, y + 62, x + cw - 38, y + 88], fill=c(MINT, int(235 * a)))
            check_mark(d, (x + cw - 51, y + 75), 13, (10, 30, 20), int(255 * a), w=3)

    # ---- demo stage: dot spreads, cooler seats, temperature collapses
    dy = 860
    dot_a = ease_out_cubic((t - s[2][0] + 0.1) / 0.6)
    press = ease_in_out((t - s[3][0]) / 1.2) if len(s) > 3 else 0
    cool_y = lerp(676, 838, press)
    temp = lerp(0.95, 0.14, ease_out_cubic((t - s[3][0] - 0.3) / 1.6))
    cpu = cpu_layer(size=196, temp=temp, label="CPU")
    paste_c(img, cpu, (CX, dy + 46))
    d = canvas(img)
    if dot_a > 0:
        spread = clamp((t - s[3][0] - 0.2) / 1.1) if len(s) > 3 else 0
        if spread < 0.25:
            paste_c(img, paste_dot(48 + 8 * dot_a), (CX, dy - 6 + 18 * (1 - dot_a)), a=dot_a)
        else:
            paste_c(img, paste_smear(176, 42, seed=6), (CX, dy + 4 - 4 * spread), a=dot_a)
        d = canvas(img)
    cool = cooler_layer(width=206, height=188, fan_angle=(t * (110 + 240 * (1 - press))) % 360,
                        hot=lerp(0.7, 0.10, press), fan_pct=0.45 + 0.55 * (1 - press))
    paste_c(img, cool, (CX, cool_y))
    d = canvas(img)

    # temperature readout strip
    ra = ease_out_cubic((t - s[3][0] - 0.5) / 0.5) if len(s) > 3 else 0
    if ra > 0:
        y0 = 950
        rgb = temp_color(temp)
        card, pad = glass((W - 2 * SAFE_L, 76), radius=16, fill=(13, 16, 24), alpha=int(238 * ra),
                          border=rgb, border_a=int(170 * ra), glow_rgb=rgb, glow_a=int(70 * ra))
        img.alpha_composite(card, (int(SAFE_L - pad), int(y0 - pad)))
        d = canvas(img)
        val = int(lerp(38, 98, temp))
        d.text((SAFE_L + 18, y0 + 8), f"{val}°C", font=font("bebas", 46), fill=c(rgb, int(252 * ra)))
        d.text((SAFE_L + 18, y0 + 56), "SUHU PAKET", font=font("bold", 11), fill=c(INK_3, int(220 * ra)))
        # mini sparkline
        bx0, bx1 = SAFE_L + 150, W - SAFE_L - 20
        pts = []
        for i in range(40):
            f = i / 39
            tt = c_lerp(0.98, temp, clamp(ra * 1.0)) if False else (0.98 - (0.98 - temp) * ease_out_cubic(f))
            yv = y0 + 20 + (y0 + 56 - (y0 + 20)) * tt
            pts.append((bx0 + f * (bx1 - bx0), yv))
        d.line(pts, fill=c(rgb, int(230 * ra)), width=3, joint="curve")
        d.text((bx1, y0 + 12), "stabil", font=font("semi", 12), fill=c(INK_2, int(220 * ra)), anchor="ra")
    return img


# ================================================================== 8. OUTRO
def scene_outro(ctx):
    t, img = ctx["t"], ctx["img"]
    d = canvas(img)
    s = ctx["s"]
    img.alpha_composite(radial((W, H), (CX, 470), 560, YELLOW, falloff=2.1, strength=0.10))

    # recap stat chips
    stats = [("1%", "kontak logam", YELLOW), ("99%", "celah udara", HOT), ("16°C", "selisih suhu", MINT)]
    x = SAFE_L
    w_card = (W - 2 * SAFE_L - 24) / 3
    for i, (big, small, rgb) in enumerate(stats):
        a = spring((t - 0.35 - i * 0.12) / 0.6, 2.8, 7)
        if a <= 0:
            continue
        card, pad = glass((int(w_card), 118), radius=16, fill=(17, 20, 30), alpha=int(238 * clamp(a)),
                          border=rgb, border_a=int(90 * clamp(a)))
        img.alpha_composite(card, (int(x - pad), int(168 - pad)))
        d = canvas(img)
        d.text((x + w_card / 2, 186), big, font=font("bebas", 46), fill=c(rgb, int(250 * a)), anchor="ma")
        d.text((x + w_card / 2, 240), small, font=font("med", 14), fill=c(INK_2, int(230 * a)), anchor="ma")
        x += w_card + 12

    # main statement
    l1a = ease_out_cubic((t - s[0][0]) / 0.6)
    lay = text_layer("SATU TETES", "bebas", 116, INK, spacing=0.94, shadow=6)
    paste(img, lay, (CX - lay.width / 2, 352 - 20 * (1 - l1a)), l1a)
    l2a = ease_out_cubic((t - s[0][0] - 0.25) / 0.6)
    lay2 = text_layer("BEDA 16°C", "bebas", 124, YELLOW, spacing=0.94, shadow=6)
    paste(img, lay2, (CX - lay2.width / 2, 470 - 20 * (1 - l2a)), l2a)
    d = canvas(img)

    # summary line
    la = ease_out_cubic((t - s[1][0]) / 0.6)
    if la > 0:
        lay = text_layer("Pasta termal bukan pendingin.\nDia yang membuat pendingin bisa bekerja.",
                         "med", 23, INK_2, max_w=560, spacing=1.4, alpha=int(250 * la))
        paste(img, lay, (CX - lay.width / 2, 622 + (1 - la) * 12), la)
        d = canvas(img)

    # CPU silhouette
    cpu = cpu_layer(size=248, temp=0.1, label="CPU", alpha=54)
    paste_c(img, cpu, (CX, 806))

    # subscribe CTA
    sa = ease_out_back((t - s[2][0] - 0.2) / 0.6)
    if sa > 0:
        p = 0.85 + 0.15 * pulse(t, 1.7)
        f = font("bold", 24)
        tw = text_w("SUBSCRIBE", f)
        w = int(tw) + 62
        d.rounded_rectangle([CX - w / 2, 892, CX + w / 2, 950], radius=29,
                            fill=c((228, 32, 38), int(246 * sa)), outline=c((255, 255, 255), int(70 * sa * p)), width=3)
        d.text((CX, 905), "SUBSCRIBE", font=f, fill=c((255, 255, 255), int(255 * sa)), anchor="ma")
        d.text((CX, 962), "JavaScript-28", font=font("semi", 21), fill=c(YELLOW, int(240 * sa)), anchor="ma")

    # next video teaser
    na = ease_out_cubic((t - s[3][0] - 0.1) / 0.6)
    if na > 0:
        card, pad = glass((W - 2 * SAFE_L, 76), radius=16, fill=(16, 19, 28), alpha=int(232 * na),
                          border=(84, 94, 116), border_a=int(160 * na))
        img.alpha_composite(card, (int(SAFE_L - pad), int(1000 - pad)))
        d = canvas(img)
        d.text((SAFE_L + 18, 1012), "VIDEO BERIKUTNYA", font=font("bold", 11), fill=c(INK_3, int(220 * na)))
        d.text((SAFE_L + 18, 1030), "Cara cek suhu CPU tanpa aplikasi berat",
               font=font("semi", 17), fill=c(INK, int(240 * na)))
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
