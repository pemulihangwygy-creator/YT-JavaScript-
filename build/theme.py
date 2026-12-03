"""Visual language for JavaScript-28 explainer videos."""
from __future__ import annotations

import math
import os
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 720, 1280          # vertical 9:16
FPS = 30
FONT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")

# ---------------------------------------------------------------- palette
BG_TOP = (9, 10, 16)
BG_MID = (12, 14, 24)
BG_BOT = (6, 7, 12)
INK = (233, 238, 246)
INK_DIM = (150, 160, 180)
INK_FAINT = (96, 106, 126)
ACCENT = (247, 216, 74)     # JS yellow
ACCENT_2 = (86, 214, 255)   # cyan
ACCENT_3 = (255, 120, 96)   # hot coral
ACCENT_4 = (150, 255, 190)  # mint
PANEL = (20, 23, 34)
PANEL_HI = (28, 32, 46)
METAL_DARK = (58, 63, 76)
METAL = (86, 93, 108)
METAL_HI = (140, 149, 166)

FONT_FILES = {
    "black": "Poppins-Black.ttf",
    "xbold": "Poppins-ExtraBold.ttf",
    "bold": "Poppins-Bold.ttf",
    "semi": "Poppins-SemiBold.ttf",
    "med": "Poppins-Medium.ttf",
    "reg": "Poppins-Regular.ttf",
    "bebas": "BebasNeue-Regular.ttf",
}


@lru_cache(maxsize=512)
def font(weight: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(os.path.join(FONT_DIR, FONT_FILES[weight]), size)


# ---------------------------------------------------------------- math
def clamp(x, a=0.0, b=1.0):
    return a if x < a else (b if x > b else x)


def lerp(a, b, t):
    return a + (b - a) * t


def ease_out_cubic(t):
    t = clamp(t)
    return 1 - (1 - t) ** 3


def ease_in_cubic(t):
    t = clamp(t)
    return t ** 3


def ease_in_out(t):
    t = clamp(t)
    return 3 * t * t - 2 * t * t * t


def ease_out_back(t, s=1.9):
    t = clamp(t) - 1
    return t * t * ((s + 1) * t + s) + 1


def ease_out_elastic(t):
    t = clamp(t)
    if t in (0.0, 1.0):
        return t
    return 2 ** (-9 * t) * math.sin((t * 10 - 0.75) * (2 * math.pi / 3)) + 1


def pulse(t, period=1.0, phase=0.0):
    return 0.5 + 0.5 * math.sin((t / period + phase) * 2 * math.pi)


def seg(t, start, dur, ease=ease_out_cubic):
    """Normalised 0..1 progress of a timed animation segment."""
    return ease((t - start) / dur) if dur > 0 else (1.0 if t >= start else 0.0)


# ---------------------------------------------------------------- colours
def c(tup, a=255):
    return (int(tup[0]), int(tup[1]), int(tup[2]), int(clamp(a, 0, 255)))


def mix(c1, c2, t):
    t = clamp(t)
    return tuple(int(round(c1[i] + (c2[i] - c1[i]) * t)) for i in range(3))


def temp_color(t):
    """Cold blue -> warm yellow -> orange -> red for a 0..1 heat value."""
    stops = [
        (0.00, (78, 176, 255)),
        (0.30, (86, 232, 210)),
        (0.50, (247, 216, 74)),
        (0.72, (255, 150, 60)),
        (1.00, (255, 70, 62)),
    ]
    t = clamp(t)
    for i in range(len(stops) - 1):
        t0, c0 = stops[i]
        t1, c1 = stops[i + 1]
        if t <= t1:
            return mix(c0, c1, (t - t0) / (t1 - t0))
    return stops[-1][1]


# ---------------------------------------------------------------- images
def canvas(color=(0, 0, 0, 0)):
    return Image.new("RGBA", (W, H), color)


def vgradient(colors, stops=None, size=(W, H)):
    """Vertical gradient image from a list of colours."""
    w, h = size
    if stops is None:
        stops = np.linspace(0, 1, len(colors))
    ys = np.linspace(0, 1, h)
    arr = np.zeros((h, w, 3), dtype=np.float32)
    for i in range(len(colors) - 1):
        m = (ys >= stops[i]) & (ys <= stops[i + 1])
        span = max(stops[i + 1] - stops[i], 1e-6)
        f = (ys[m] - stops[i]) / span
        for ch in range(3):
            arr[m, :, ch] = colors[i][ch] + (colors[i + 1][ch] - colors[i][ch]) * f[:, None]
    arr = np.clip(arr, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, "RGB").convert("RGBA")


def radial(size, center, radius, color, falloff=2.0):
    w, h = size
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt((xx - center[0]) ** 2 + (yy - center[1]) ** 2) / max(radius, 1e-6)
    a = np.clip(1 - d, 0, 1) ** falloff
    img = Image.new("RGBA", size, c(color, 0))
    img.putalpha(Image.fromarray((a * color[3] if len(color) > 3 else a * 255).astype(np.uint8), "L"))
    rgb = Image.new("RGBA", size, c(color, 255))
    rgb.putalpha(img.getchannel("A"))
    return rgb


def radial_rgb(size, center, radius, color, falloff=2.0, strength=1.0):
    w, h = size
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt((xx - center[0]) ** 2 + (yy - center[1]) ** 2) / max(radius, 1e-6)
    a = np.clip(1 - d, 0, 1) ** falloff * strength
    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    rgba[..., 0] = color[0]
    rgba[..., 1] = color[1]
    rgba[..., 2] = color[2]
    rgba[..., 3] = (a * 255).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")


def vgrad_alpha(width, height, top=255, bottom=0, color=(0, 0, 0)):
    a = np.linspace(top, bottom, height).astype(np.uint8)
    arr = np.zeros((height, width, 4), dtype=np.uint8)
    arr[..., 0], arr[..., 1], arr[..., 2] = color
    arr[..., 3] = a[:, None]
    return Image.fromarray(arr, "RGBA")


def glow(img: Image.Image, radius: float, strength: float = 1.0) -> Image.Image:
    """Blurred, brightened copy used as an additive halo."""
    g = img.filter(ImageFilter.GaussianBlur(radius))
    if strength != 1.0:
        a = g.getchannel("A").point(lambda v: int(clamp(v * strength, 0, 255)))
        g.putalpha(a)
    return g


def add(base: Image.Image, layer: Image.Image) -> Image.Image:
    """Screen-ish additive blend of an RGBA layer onto an RGB base."""
    if layer is None:
        return base
    b = base.convert("RGBA")
    la = layer.getchannel("A")
    b.paste(Image.composite(layer, b, la), (0, 0), la)
    return b


def screen(base: Image.Image, layer: Image.Image) -> Image.Image:
    b = np.asarray(base.convert("RGB"), dtype=np.int16)
    l = np.asarray(layer.convert("RGB"), dtype=np.int16)
    a = np.asarray(layer.getchannel("A"), dtype=np.float32)[..., None] / 255.0
    out = b + (l - b) * a
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB")


# ---------------------------------------------------------------- shapes
def rounded_mask(size, radius, feather=0):
    m = Image.new("L", size, 0)
    d = ImageDraw.Draw(m)
    d.rounded_rectangle([0, 0, size[0] - 1, size[1] - 1], radius=radius, fill=255)
    if feather:
        m = m.filter(ImageFilter.GaussianBlur(feather))
    return m


def panel(size, radius=18, fill=PANEL, border=None, border_w=2, alpha=255, glow_col=None, glow_r=0):
    w, h = size
    pad = int(glow_r * 2) + 4
    img = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if glow_col:
        for i in range(3):
            a = int(70 * (1 - i / 3) * (alpha / 255))
            d.rounded_rectangle([pad - i * 2, pad - i * 2, pad + w + i * 2, pad + h + i * 2],
                                radius=radius + i * 2, outline=c(glow_col, a), width=2)
    d.rounded_rectangle([pad, pad, pad + w - 1, pad + h - 1], radius=radius,
                        fill=c(fill, alpha), outline=c(border, alpha) if border else None, width=border_w)
    return img, (pad, pad)


def draw_text(d, xy, text, fnt, color, anchor="la", shadow=0, shadow_col=(0, 0, 0, 200), spacing=0):
    x, y = xy
    if shadow:
        for dx, dy in ((shadow, shadow), (-shadow // 2, shadow), (shadow, 0), (0, shadow)):
            d.text((x + dx, y + dy), text, font=fnt, fill=shadow_col, anchor=anchor, spacing=spacing)
    d.text((x, y), text, font=fnt, fill=color, anchor=anchor, spacing=spacing)


def text_size(text, fnt, spacing=4):
    d = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    box = d.multiline_textbbox((0, 0), text, font=fnt, spacing=spacing)
    return box[2] - box[0], box[3] - box[1]


def wrap(text, fnt, max_w, spacing=4):
    words = text.split()
    lines, cur = [], ""
    d = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    for wd in words:
        trial = (cur + " " + wd).strip()
        if d.textlength(trial, font=fnt) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return "\n".join(lines)


def text_layer(text, weight, size, color, max_w=None, spacing=1.12, shadow=0, align="left"):
    fnt = font(weight, size)
    if max_w:
        text = wrap(text, fnt, max_w)
    d0 = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    box = d0.multiline_textbbox((0, 0), text, font=fnt, spacing=int(size * (spacing - 1)))
    w, h = box[2] - box[0] + shadow * 2 + 4, box[3] - box[1] + shadow * 2 + 4
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if shadow:
        d.multiline_text((shadow - box[0] + 2, shadow - box[1] + 2), text, font=fnt,
                         fill=c((0, 0, 0), 180), spacing=int(size * (spacing - 1)), align=align)
    d.multiline_text((shadow - box[0] + 2, shadow - box[1] + 2), text, font=fnt, fill=c(color),
                     spacing=int(size * (spacing - 1)), align=align)
    return img


def paste_center(base, layer, center, alpha=1.0, scale=1.0):
    if alpha <= 0.002:
        return base
    lay = layer
    if scale != 1.0:
        nw, nh = max(1, int(lay.width * scale)), max(1, int(lay.height * scale))
        lay = lay.resize((nw, nh), Image.LANCZOS)
    if alpha < 0.999:
        lay = lay.copy()
        lay.putalpha(lay.getchannel("A").point(lambda v: int(v * alpha)))
    base.alpha_composite(lay, (int(center[0] - lay.width / 2), int(center[1] - lay.height / 2)))
    return base


def arrow_head(d, tip, angle, size, color):
    ax, ay = tip
    left = (ax - size * math.cos(angle - 0.45), ay - size * math.sin(angle - 0.45))
    right = (ax - size * math.cos(angle + 0.45), ay - size * math.sin(angle + 0.45))
    d.polygon([tip, left, right], fill=color)


def chevron(d, center, size, direction, color, width=8):
    x, y = center
    s = size
    if direction == "up":
        d.line([(x - s, y + s * 0.6), (x, y - s * 0.4), (x + s, y + s * 0.6)], fill=color, width=width, joint="curve")
    elif direction == "down":
        d.line([(x - s, y - s * 0.6), (x, y + s * 0.4), (x + s, y - s * 0.6)], fill=color, width=width, joint="curve")
    elif direction == "left":
        d.line([(x + s * 0.4, y - s), (x - s * 0.4, y), (x + s * 0.4, y + s)], fill=color, width=width, joint="curve")
    else:
        d.line([(x - s * 0.4, y - s), (x + s * 0.4, y), (x - s * 0.4, y + s)], fill=color, width=width, joint="curve")


def heat_color_alpha(value, base_col=None):
    return temp_color(value)


def scrim(width, height, max_alpha=110, power=2.0, color=(5, 6, 10), from_top=True):
    """Soft gradient veil with a power falloff (avoids hard banding at the edge)."""
    x = np.linspace(0, 1, height)
    a = (max_alpha * (1 - x) ** power) if from_top else (max_alpha * x ** power)
    arr = np.zeros((height, width, 4), dtype=np.uint8)
    arr[..., 0], arr[..., 1], arr[..., 2] = color
    arr[..., 3] = np.clip(a, 0, 255).astype(np.uint8)[:, None]
    return Image.fromarray(arr, "RGBA")
