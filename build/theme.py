"""Design system: palette, typography, easing, gradients, grain, glass surfaces.

Everything visual pulls from here so every scene shares one look.
"""
from __future__ import annotations

import math
import os
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 720, 1280
FPS = 30
FONT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")

# ------------------------------------------------------------------ palette
BG0 = (8, 9, 15)
BG1 = (12, 14, 23)
BG2 = (6, 7, 11)
INK = (238, 242, 250)
INK_2 = (176, 186, 204)
INK_3 = (118, 128, 148)
YELLOW = (247, 216, 74)
CYAN = (86, 214, 255)
CORAL = (255, 122, 96)
MINT = (148, 246, 190)
VIOLET = (168, 148, 255)
RED = (232, 62, 48)

# semantic
ACCENT = YELLOW
HOT = CORAL
COOL = CYAN
GOOD = MINT

FONT_FILES = {
    "black": "Poppins-Black.ttf",
    "xbold": "Poppins-ExtraBold.ttf",
    "bold": "Poppins-Bold.ttf",
    "semi": "Poppins-SemiBold.ttf",
    "med": "Poppins-Medium.ttf",
    "reg": "Poppins-Regular.ttf",
    "bebas": "BebasNeue-Regular.ttf",
}

# safe areas (px)
SAFE_L, SAFE_R = 44, 676
TOP_HUD = 96          # watermark band
CAP_BOTTOM = 1216     # caption pill baseline
CAP_H = 150


@lru_cache(maxsize=1024)
def font(weight: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(os.path.join(FONT_DIR, FONT_FILES[weight]), size)


# ------------------------------------------------------------------ math
def clamp(x, a=0.0, b=1.0):
    return a if x < a else (b if x > b else x)


def lerp(a, b, t):
    return a + (b - a) * t


def ease_out_cubic(t):
    t = clamp(t)
    return 1 - (1 - t) ** 3


def ease_in_cubic(t):
    return clamp(t) ** 3


def ease_in_out(t):
    t = clamp(t)
    return 3 * t * t - 2 * t * t * t


def ease_out_quint(t):
    t = clamp(t)
    return 1 - (1 - t) ** 5


def ease_out_expo(t):
    t = clamp(t)
    return 1.0 if t >= 1 else 1 - 2 ** (-10 * t)


def ease_out_back(t, s=1.7):
    t = clamp(t) - 1
    return t * t * ((s + 1) * t + s) + 1


def ease_out_elastic(t):
    t = clamp(t)
    if t in (0.0, 1.0):
        return t
    return 2 ** (-9 * t) * math.sin((t * 10 - 0.75) * (2 * math.pi / 3)) + 1


def spring(t, freq=3.2, damp=6.0):
    """Damped spring 0..1 with a light overshoot — used for cards and badges."""
    t = clamp(t, 0, 3)
    if t <= 0:
        return 0.0
    return 1 - math.exp(-damp * t) * math.cos(freq * 2 * math.pi * t)


def pulse(t, period=1.0, phase=0.0):
    return 0.5 + 0.5 * math.sin((t / period + phase) * 2 * math.pi)


def seg(t, start, dur, ease=ease_out_cubic):
    if dur <= 0:
        return 1.0 if t >= start else 0.0
    return ease((t - start) / dur)


def pop(t, start, dur=0.5):
    """0..1 with overshoot, clamps at 1 afterwards."""
    return clamp(ease_out_back((t - start) / dur))


# ------------------------------------------------------------------ colour
def c(rgb, a=255):
    return (int(rgb[0]), int(rgb[1]), int(rgb[2]), int(clamp(a, 0, 255)))


def mix(c1, c2, t):
    t = clamp(t)
    return tuple(int(round(c1[i] + (c2[i] - c1[i]) * t)) for i in range(3))


def shade(rgb, f):
    """f<1 darker, f>1 lighter."""
    if f <= 1:
        return mix(rgb, (0, 0, 0), 1 - f)
    return mix(rgb, (255, 255, 255), min(1.0, f - 1))


def temp_color(t):
    stops = [(0.00, (74, 168, 255)), (0.28, (86, 232, 214)), (0.48, (247, 216, 74)),
             (0.70, (255, 152, 66)), (1.00, (255, 66, 58))]
    t = clamp(t)
    for i in range(len(stops) - 1):
        t0, c0 = stops[i]
        t1, c1 = stops[i + 1]
        if t <= t1:
            return mix(c0, c1, (t - t0) / (t1 - t0))
    return stops[-1][1]


# ------------------------------------------------------------------ textures
@lru_cache(maxsize=1)
def grain_a():
    rng = np.random.default_rng(28)
    return (rng.normal(0, 4.6, (H, W, 1))).repeat(3, axis=2).astype(np.int16)


@lru_cache(maxsize=1)
def grain_b():
    rng = np.random.default_rng(2807)
    return (rng.normal(0, 4.6, (H, W, 1))).repeat(3, axis=2).astype(np.int16)


@lru_cache(maxsize=1)
def paper_tex():
    """Very low frequency blotches to keep flat areas from looking synthetic."""
    rng = np.random.default_rng(7)
    small = rng.normal(0, 1, (36, 20)).astype(np.float32)
    img = Image.fromarray(((small - small.min()) / (np.ptp(small) + 1e-6) * 255).astype(np.uint8), "L")
    img = img.resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(9))
    a = (np.asarray(img, dtype=np.float32) - 128) / 128.0
    return np.clip(a * 5.0, -6, 6)[..., None].repeat(3, axis=2).astype(np.int16)


@lru_cache(maxsize=1)
def base_plate():
    """Background: vertical gradient + top light + vignette + paper grain."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    ty = (yy / H)[..., None]
    base = (np.array([11, 12, 19], np.float32) * (1 - ty) +
            np.array([7, 8, 13], np.float32) * ty)
    d = np.sqrt((xx - W * 0.5) ** 2 + (yy - H * 0.16) ** 2) / 640.0
    base = base + (np.clip(1 - d, 0, 1) ** 2.4)[..., None] * np.array([26, 27, 42], np.float32)
    dv = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2)
    base = base * (0.62 + 0.38 * np.clip(1 - dv, 0, 1)[..., None])
    base = base + paper_tex()
    return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB").convert("RGBA")


def grain(arr, t):
    g = grain_a() if int(t * 15) % 2 == 0 else grain_b()
    return np.clip(arr.astype(np.int16) + g, 0, 255).astype(np.uint8)


# ------------------------------------------------------------------ layers
def vgrad(size, stops):
    """stops: [(pos, rgb), ...] vertical."""
    w, h = size
    ys = np.linspace(0, 1, h)
    arr = np.zeros((h, w, 3), np.float32)
    for i in range(len(stops) - 1):
        p0, c0 = stops[i]
        p1, c1 = stops[i + 1]
        m = (ys >= p0) & (ys <= p1)
        f = ((ys[m] - p0) / max(p1 - p0, 1e-6))[:, None]
        for ch in range(3):
            arr[m, :, ch] = c0[ch] + (c1[ch] - c0[ch]) * f
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB").convert("RGBA")


def scrim(w, h, max_alpha=150, power=1.9, rgb=(4, 5, 9), top=False):
    x = np.linspace(0, 1, h)
    a = max_alpha * ((1 - x) ** power if not top else x ** power)
    arr = np.zeros((h, w, 4), np.uint8)
    arr[..., 0], arr[..., 1], arr[..., 2] = rgb
    arr[..., 3] = np.clip(a, 0, 255).astype(np.uint8)[:, None]
    return Image.fromarray(arr, "RGBA")


def radial(size, center, radius, rgb, falloff=2.0, strength=1.0):
    w, h = size
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt((xx - center[0]) ** 2 + (yy - center[1]) ** 2) / max(radius, 1)
    a = np.clip(1 - d, 0, 1) ** falloff * strength
    arr = np.zeros((h, w, 4), np.uint8)
    arr[..., 0], arr[..., 1], arr[..., 2] = rgb
    arr[..., 3] = (a * 255).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def glow(layer, radius=14, strength=1.0):
    g = layer.filter(ImageFilter.GaussianBlur(radius))
    if strength != 1.0:
        g = g.copy()
        g.putalpha(g.getchannel("A").point(lambda v: int(clamp(v * strength, 0, 255))))
    return g


def bloom(img, layer, radius=18, strength=0.9):
    """Additive-ish halo under a bright element."""
    img.alpha_composite(glow(layer, radius, strength))
    img.alpha_composite(layer)


def screen(base, layer):
    b = np.asarray(base.convert("RGB"), np.int16)
    l = np.asarray(layer.convert("RGB"), np.int16)
    a = np.asarray(layer.getchannel("A"), np.float32)[..., None] / 255.0
    return Image.fromarray(np.clip(b + (l - b) * a, 0, 255).astype(np.uint8), "RGB")


# ------------------------------------------------------------------ type
def text_w(text, fnt, tracking=0.0):
    d = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    if tracking == 0:
        return d.textlength(text, font=fnt)
    return sum(d.textlength(ch, font=fnt) + tracking for ch in text) - tracking


def wrap(text, fnt, max_w):
    d = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    out, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if d.textlength(trial, font=fnt) <= max_w or not cur:
            cur = trial
        else:
            out.append(cur)
            cur = word
    if cur:
        out.append(cur)
    return "\n".join(out)


def text_layer(text, weight, size, rgb, max_w=None, spacing=1.0, tracking=0.0,
               stroke=0, stroke_rgb=(0, 0, 0), shadow=0, align="left", alpha=255):
    fnt = font(weight, size)
    if max_w:
        text = wrap(text, fnt, max_w)
    sp = int(size * (spacing - 1))
    d0 = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    box = d0.multiline_textbbox((0, 0), text, font=fnt, spacing=sp, align=align)
    pad = int(max(shadow, stroke) * 2) + 6
    w = int(box[2] - box[0]) + pad * 2
    h = int(box[3] - box[1]) + pad * 2
    img = Image.new("RGBA", (max(2, w), max(2, h)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    ox, oy = pad - box[0], pad - box[1]
    if shadow:
        d.multiline_text((ox + shadow, oy + shadow), text, font=fnt, spacing=sp, align=align,
                         fill=(0, 0, 0, 170))
    if tracking:
        for i, line in enumerate(text.split("\n")):
            x = ox
            y = oy + i * (size + sp)
            for ch in line:
                if stroke:
                    d.text((x, y), ch, font=fnt, fill=c(stroke_rgb, alpha), stroke_width=stroke,
                           stroke_fill=c(stroke_rgb, alpha))
                d.text((x, y), ch, font=fnt, fill=c(rgb, alpha))
                x += d.textlength(ch, font=fnt) + tracking
    else:
        if stroke:
            d.multiline_text((ox, oy), text, font=fnt, spacing=sp, align=align,
                             fill=c(rgb, alpha), stroke_width=stroke, stroke_fill=c(stroke_rgb, alpha))
        else:
            d.multiline_text((ox, oy), text, font=fnt, spacing=sp, align=align, fill=c(rgb, alpha))
    return img


def paste(img, layer, xy, a=1.0, scale=1.0, anchor="lt"):
    if layer is None or a <= 0.004:
        return
    lay = layer
    if scale != 1.0:
        lay = lay.resize((max(1, int(lay.width * scale)), max(1, int(lay.height * scale))), Image.LANCZOS)
    x, y = xy
    if anchor == "mt":
        x -= lay.width / 2
    elif anchor == "rt":
        x -= lay.width
    elif anchor == "mm":
        x -= lay.width / 2
        y -= lay.height / 2
    if a < 0.999:
        lay = lay.copy()
        lay.putalpha(lay.getchannel("A").point(lambda v: int(v * a)))
    img.alpha_composite(lay, (int(x), int(y)))


def paste_c(img, layer, center, a=1.0, scale=1.0, rot=0.0):
    if layer is None or a <= 0.004:
        return
    lay = layer
    if scale != 1.0:
        lay = lay.resize((max(1, int(lay.width * scale)), max(1, int(lay.height * scale))), Image.LANCZOS)
    if rot:
        lay = lay.rotate(rot, resample=Image.BICUBIC, expand=True)
    if a < 0.999:
        lay = lay.copy()
        lay.putalpha(lay.getchannel("A").point(lambda v: int(v * a)))
    img.alpha_composite(lay, (int(center[0] - lay.width / 2), int(center[1] - lay.height / 2)))


# ------------------------------------------------------------------ surfaces
def glass(size, radius=20, fill=(18, 21, 31), alpha=225, border=(255, 255, 255), border_a=34,
          border_w=2, sheen=True, glow_rgb=None, glow_a=0, pad=None):
    """Frosted card with a top sheen line and optional outer glow."""
    w, h = size
    pad = int(pad if pad is not None else (glow_a and 26 or 2))
    img = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if glow_rgb and glow_a:
        for i in range(3):
            d.rounded_rectangle([pad - 3 - i * 2, pad - 3 - i * 2, pad + w + 3 + i * 2, pad + h + 3 + i * 2],
                                radius=radius + 3 + i * 2, outline=c(glow_rgb, glow_a * (1 - i / 3) * 0.5),
                                width=3)
    # drop shadow
    d.rounded_rectangle([pad, pad + 5, pad + w, pad + h + 5], radius=radius, fill=(0, 0, 0, 90))
    d.rounded_rectangle([pad, pad, pad + w, pad + h], radius=radius, fill=c(fill, alpha),
                        outline=c(border, border_a), width=border_w)
    if sheen:
        d.line([(pad + radius, pad + 1), (pad + w - radius, pad + 1)], fill=(255, 255, 255, 26), width=1)
        d.line([(pad + radius, pad + h - 1), (pad + w - radius, pad + h - 1)], fill=(0, 0, 0, 70), width=1)
    return img, pad


def dashed_line(d, p0, p1, rgb, width=2, dash=9, gap=7, alpha=255):
    x0, y0 = p0
    x1, y1 = p1
    dist = math.hypot(x1 - x0, y1 - y0)
    if dist < 1:
        return
    ux, uy = (x1 - x0) / dist, (y1 - y0) / dist
    t = 0.0
    while t < dist:
        e = min(t + dash, dist)
        d.line([(x0 + ux * t, y0 + uy * t), (x0 + ux * e, y0 + uy * e)],
               fill=c(rgb, alpha), width=width)
        t = e + gap


def progress_ring(img, center, r, p, rgb, width=6, alpha=255, start=-90):
    lay = Image.new("RGBA", (int(r * 2 + width * 2 + 4), int(r * 2 + width * 2 + 4)), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    cx = cy = lay.width / 2
    d.arc([cx - r, cy - r, cx + r, cy + r], start, start + 360 * clamp(p),
          fill=c(rgb, alpha), width=width)
    paste_c(img, lay, center)


def check_mark(d, center, size, rgb, a=255, w=5):
    x, y = center
    s = size
    d.line([(x - s * 0.5, y + s * 0.05), (x - s * 0.1, y + s * 0.45), (x + s * 0.55, y - s * 0.42)],
           fill=c(rgb, a), width=w, joint="curve")


# ------------------------------------------------------------------ canvas
class Canvas:
    """Drop-in ImageDraw wrapper with correct alpha semantics.

    PIL replaces pixels (including their alpha) on translucent draws, which
    punches holes in already painted art. Canvas renders translucent calls onto a
    bbox-sized scratch layer and composites them instead.
    """

    def __init__(self, img):
        self.img = img
        self.d = ImageDraw.Draw(img)
        self.rgba = img.mode == "RGBA"

    # -- helpers
    @staticmethod
    def _alpha(color):
        if color is None:
            return 255
        if isinstance(color, tuple):
            return color[3] if len(color) > 3 else 255
        if isinstance(color, int):
            return 255
        return 255  # named colour strings

    def _needs_layer(self, *colors):
        return self.rgba and any(self._alpha(cl) < 255 for cl in colors)

    def _proxy(self, bbox, fn, *args, **kw):
        x0, y0, x1, y1 = [int(v) for v in bbox]
        pad = 3
        x0, y0 = x0 - pad, y0 - pad
        x1, y1 = x1 + pad, y1 + pad
        x0, y0 = max(0, x0), max(0, y0)
        x1 = min(self.img.width, max(x1, x0 + 1))
        y1 = min(self.img.height, max(y1, y0 + 1))
        if x1 <= x0 or y1 <= y0:
            return
        layer = Image.new("RGBA", (x1 - x0, y1 - y0), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        shifted = [v for v in args]
        fn(ld, (x0, y0), *shifted, **kw)
        self.img.alpha_composite(layer, (x0, y0))
        self.d = ImageDraw.Draw(self.img)

    # -- primitives
    def line(self, xy, fill=None, width=1, **kw):
        if not self._needs_layer(fill):
            return self.d.line(xy, fill=fill, width=width, **kw)
        xs = [p[0] for p in xy]
        ys = [p[1] for p in xy]
        h = max(1, width // 2) + 1
        bbox = (min(xs) - h, min(ys) - h, max(xs) + h, max(ys) + h)

        def fn(ld, off, pts, **k):
            ld.line([(p[0] - off[0], p[1] - off[1]) for p in pts], fill=fill, width=width, **k)

        self._proxy(bbox, fn, xy, **kw)

    def polygon(self, xy, fill=None, outline=None, width=1, **kw):
        if not self._needs_layer(fill, outline):
            return self.d.polygon(xy, fill=fill, outline=outline, width=width, **kw)
        xs = [p[0] for p in xy]
        ys = [p[1] for p in xy]
        bbox = (min(xs), min(ys), max(xs), max(ys))

        def fn(ld, off, pts, **k):
            ld.polygon([(p[0] - off[0], p[1] - off[1]) for p in pts], fill=fill,
                       outline=outline, width=width, **k)

        self._proxy(bbox, fn, xy, **kw)

    def rectangle(self, xy, fill=None, outline=None, width=1, **kw):
        if not self._needs_layer(fill, outline):
            return self.d.rectangle(xy, fill=fill, outline=outline, width=width, **kw)

        def fn(ld, off, box, **k):
            ld.rectangle([box[0] - off[0], box[1] - off[1], box[2] - off[0], box[3] - off[1]],
                         fill=fill, outline=outline, width=width, **k)

        self._proxy((xy[0], xy[1], xy[2], xy[3]), fn, xy, **kw)

    def rounded_rectangle(self, xy, radius=0, fill=None, outline=None, width=1, **kw):
        if not self._needs_layer(fill, outline):
            return self.d.rounded_rectangle(xy, radius=radius, fill=fill, outline=outline,
                                            width=width, **kw)

        def fn(ld, off, box, **k):
            ld.rounded_rectangle([box[0] - off[0], box[1] - off[1], box[2] - off[0], box[3] - off[1]],
                                 radius=radius, fill=fill, outline=outline, width=width, **k)

        self._proxy((xy[0], xy[1], xy[2], xy[3]), fn, xy, **kw)

    def ellipse(self, xy, fill=None, outline=None, width=1, **kw):
        if not self._needs_layer(fill, outline):
            return self.d.ellipse(xy, fill=fill, outline=outline, width=width, **kw)

        def fn(ld, off, box, **k):
            ld.ellipse([box[0] - off[0], box[1] - off[1], box[2] - off[0], box[3] - off[1]],
                       fill=fill, outline=outline, width=width, **k)

        self._proxy((xy[0], xy[1], xy[2], xy[3]), fn, xy, **kw)

    def arc(self, xy, start, end, fill=None, width=1, **kw):
        if not self._needs_layer(fill):
            return self.d.arc(xy, start, end, fill=fill, width=width, **kw)

        def fn(ld, off, box, **k):
            ld.arc([box[0] - off[0], box[1] - off[1], box[2] - off[0], box[3] - off[1]],
                   start, end, fill=fill, width=width, **k)

        self._proxy((xy[0], xy[1], xy[2], xy[3]), fn, xy, **kw)

    def textlength(self, *a, **kw):
        return self.d.textlength(*a, **kw)

    def textbbox(self, *a, **kw):
        return self.d.textbbox(*a, **kw)

    def multiline_textbbox(self, *a, **kw):
        return self.d.multiline_textbbox(*a, **kw)

    def text(self, xy, text, font=None, fill=None, anchor=None, stroke_width=0,
             stroke_fill=None, **kw):
        if not self._needs_layer(fill, stroke_fill) or not text:
            return self.d.text(xy, text, font=font, fill=fill, anchor=anchor,
                               stroke_width=stroke_width, stroke_fill=stroke_fill, **kw)
        try:
            box = self.d.textbbox(xy, text, font=font, anchor=anchor, stroke_width=stroke_width)
        except Exception:
            box = (xy[0], xy[1], xy[0] + 200, xy[1] + 60)

        def fn(ld, off, pos, **k):
            ld.text((pos[0] - off[0], pos[1] - off[1]), text, font=font, fill=fill, anchor=anchor,
                    stroke_width=stroke_width, stroke_fill=stroke_fill, **k)

        self._proxy(box, fn, xy, **kw)

    def multiline_text(self, xy, text, font=None, fill=None, anchor=None, spacing=4,
                       align="left", **kw):
        if not self._needs_layer(fill):
            return self.d.multiline_text(xy, text, font=font, fill=fill, anchor=anchor,
                                         spacing=spacing, align=align, **kw)
        try:
            box = self.d.multiline_textbbox(xy, text, font=font, anchor=anchor, spacing=spacing)
        except Exception:
            box = (xy[0], xy[1], xy[0] + 260, xy[1] + 120)

        def fn(ld, off, pos, **k):
            ld.multiline_text((pos[0] - off[0], pos[1] - off[1]), text, font=font, fill=fill,
                              anchor=anchor, spacing=spacing, align=align, **k)

        self._proxy(box, fn, xy, **kw)


def canvas(img):
    return Canvas(img) if img.mode == "RGBA" else ImageDraw.Draw(img)
