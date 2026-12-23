"""Effects that change the video frame itself: zoom, shake, colour, grain, bars, flash."""
import math
import random

import numpy as np
from PIL import Image, ImageFilter, ImageDraw

from core import (effect, clamp, lerp, out_cubic, in_out, out_back, hexcol, text, text_w, put_card, shade, SS)


def _zoom(img, z, cx=0.5, cy=0.5, dx=0.0, dy=0.0):
    """Zoom into the frame by z (1.0 = none) around (cx, cy), then shift by dx, dy pixels."""
    if abs(z - 1.0) < 1e-4 and not dx and not dy:
        return img
    W, H = img.size
    cw, ch = W / z, H / z
    x0 = clamp(cx * W - cw / 2 - dx, 0, W - cw)
    y0 = clamp(cy * H - ch / 2 - dy, 0, H - ch)
    return img.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch))


@effect("punch-in", "A smooth zoom into the shot that holds, then eases back out.", "Nothing",
        "amount (1.15 = 15% closer), x, y (focus point 0 to 1), ease_out (seconds)")
def punch_in(c, img):
    amt = float(c.opt("amount", 1.18))
    ease = float(c.opt("ease_out", 0.5))
    pin = in_out(c.lt / 0.45)
    pout = in_out((c.dur - c.lt) / ease)
    k = min(pin, pout)
    return _zoom(img, lerp(1.0, amt, k), float(c.opt("x", 0.5)), float(c.opt("y", 0.42)))


@effect("pulse-zoom", "A quick zoom pulse that lands on a beat. Good on a key word.", "When the beat or word lands",
        "at, amount, hold")
def pulse_zoom(c, img):
    at = c.abs_time("at", c.start)
    amt = float(c.opt("amount", 1.10))
    dt = c.t - at
    if dt < -0.001:
        return img
    k = out_cubic(dt / 0.09) * (1 - in_out((dt - 0.09) / 0.45))
    return _zoom(img, lerp(1.0, amt, k), 0.5, 0.42)


@effect("shake", "A short camera shake for impact.", "When it should hit", "at, strength, length")
def shake(c, img):
    at = c.abs_time("at", c.start)
    length = float(c.opt("length", 0.4))
    dt = c.t - at
    if dt < 0 or dt > length:
        return img
    k = (1 - dt / length) ** 2 * float(c.opt("strength", 1.0))
    r = random.Random(int(c.t * 1000) // 33)
    dx = r.uniform(-1, 1) * c.px(26) * k
    dy = r.uniform(-1, 1) * c.px(26) * k
    return _zoom(img, 1.0 + 0.04 * k, 0.5, 0.5, dx, dy)


_GRADES = {
    # name: (contrast, saturation, warmth, tint rgb, brightness)
    "warm": (1.06, 1.10, 14, (255, 210, 160), 1.02),
    "cool": (1.06, 1.00, -14, (150, 190, 255), 1.00),
    "film": (1.14, 0.88, 6, (255, 225, 190), 0.98),
    "punchy": (1.18, 1.28, 0, (255, 255, 255), 1.02),
    "mono": (1.14, 0.0, 0, (255, 255, 255), 1.0),
    "faded": (0.90, 0.80, 4, (255, 240, 225), 1.08),
    "night": (1.10, 0.85, -18, (110, 140, 220), 0.82),
}


def _grade(img, name, strength=1.0):
    con, sat, warm, tint, bri = _GRADES.get(name, _GRADES["warm"])
    a = np.asarray(img).astype(np.float32)
    orig = a.copy()
    a = (a - 128.0) * con + 128.0
    g = a.mean(axis=2, keepdims=True)
    a = g + (a - g) * sat
    a *= bri
    tint_v = np.array(tint, np.float32) / 255.0
    a = a * (1 - 0.10) + a * tint_v * 0.10 + warm * np.array([1.0, 0.1, -1.0], np.float32)
    a = orig + (a - orig) * strength
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


@effect("colour-grade", "Changes the colour mood of the shot: warm, cool, film, punchy, mono, faded or night.",
        "The mood you want", "look (warm|cool|film|punchy|mono|faded|night), strength 0 to 1")
def colour_grade(c, img):
    pin, aout = c.io(0.4, 0.4)
    return _grade(img, c.opt("look", "warm"), float(c.opt("strength", 1.0)) * pin * aout)


@effect("before-after", "A divider sweeps across the shot: left shows the original, right shows a colour look.",
        "The look for the 'after' side", "look, label_before, label_after")
def before_after(c, img):
    look = c.opt("look", "punchy")
    W, H = img.size
    pin = in_out(c.lt / 0.5)
    pout = in_out((c.dur - c.lt) / 0.5)
    sweep = in_out(c.lt / max(0.6, c.dur - 0.5))
    x = int(W * (1.0 - 0.0) * (1.0 - sweep * 0.0))
    x = int(W * lerp(0.08, 0.92, sweep))
    after = _grade(img, look)
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).rectangle((x, 0, W, H), fill=255)
    out = Image.composite(after, img, mask)
    d = ImageDraw.Draw(out)
    lw = int(max(3, c.px(5)))
    d.rectangle((x - lw // 2, 0, x + lw // 2, H), fill=(255, 255, 255))
    kb = int(c.px(76))
    ring = Image.new("RGBA", (kb * SS, kb * SS), (0, 0, 0, 0))
    ImageDraw.Draw(ring).ellipse((0, 0, kb * SS - 1, kb * SS - 1), fill=(255, 255, 255, 255))
    out.paste(ring.resize((kb, kb), Image.LANCZOS).convert("RGB"), (x - kb // 2, int(H * 0.5 - kb / 2)),
              ring.resize((kb, kb), Image.LANCZOS).getchannel("A"))
    text(out, "\u2039  \u203a", "bold", c.px(40), (30, 30, 30, 255), x, H * 0.5, "m")
    a = min(pin, pout)
    lb, la = c.opt("label_before", "Before"), c.opt("label_after", "After")
    text(out, lb, "bold", c.px(44), (255, 255, 255, 255), c.px(60), H * 0.16, "l", alpha=a, shadow=True)
    text(out, la, "bold", c.px(44), (255, 255, 255, 255), W - c.px(60), H * 0.16, "r", alpha=a, shadow=True)
    if a < 1:
        return Image.blend(img, out, a)
    return out


@effect("film-grain", "Soft film grain and a gentle vignette over the whole shot.", "Nothing",
        "amount 0 to 1, vignette 0 to 1")
def film_grain(c, img):
    W, H = img.size
    amt = float(c.opt("amount", 0.5))
    vig = float(c.opt("vignette", 0.35))
    pin, aout = c.io(0.4, 0.4)
    k = pin * aout
    a = np.asarray(img).astype(np.float32)
    rng = np.random.default_rng(int(c.t * 30))
    n = rng.normal(0, 1, (H // 2 + 1, W // 2 + 1)).astype(np.float32)
    n = np.kron(n, np.ones((2, 2), np.float32))[:H, :W, None]
    a = a + n * 16 * amt * k
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / 1.41
    a = a * (1 - vig * k * np.clip(r, 0, 1)[..., None] ** 2)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


@effect("letterbox", "Cinematic black bars slide in at the top and bottom.", "Nothing", "size 0 to 0.3 (height share)")
def letterbox(c, img):
    pin, aout = c.io(0.5, 0.5)
    h = int(c.H * float(c.opt("size", 0.12)) * pin * aout)
    if h <= 0:
        return img
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, c.W, h), fill=(0, 0, 0))
    d.rectangle((0, c.H - h, c.W, c.H), fill=(0, 0, 0))
    return img


@effect("flash-cut", "A quick white flash, like a camera, to mark a change of moment.", "When the change happens",
        "at, color")
def flash_cut(c, img):
    at = c.abs_time("at", c.start)
    dt = c.t - at
    if dt < 0 or dt > 0.35:
        return img
    k = (1 - out_cubic(dt / 0.35)) * 0.95
    return shade(img, k, hexcol(c.opt("color", "#FFFFFF"))[:3])


@effect("spotlight", "Dims the shot except a soft circle that glides to where you want attention.",
        "Where to look (x, y from 0 to 1)", "x, y, to_x, to_y, radius, dim")
def spotlight(c, img):
    W, H = img.size
    pin, aout = c.io(0.4, 0.4)
    x0, y0 = float(c.opt("x", 0.5)), float(c.opt("y", 0.45))
    x1, y1 = float(c.opt("to_x", x0)), float(c.opt("to_y", y0))
    p = in_out(c.lt / max(0.5, c.dur))
    cx, cy = lerp(x0, x1, p) * W, lerp(y0, y1, p) * H
    rad = float(c.opt("radius", 0.28)) * W
    dim = float(c.opt("dim", 0.62)) * pin * aout
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    m = np.clip((d - rad) / (rad * 0.45), 0, 1)
    m = m * m * (3 - 2 * m) * dim
    a = np.asarray(img).astype(np.float32)
    a = a * (1 - m[..., None])
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
