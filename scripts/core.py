"""Shared helpers for the reel-effects pack: timing, fonts, text, cards, registry."""
import math
import os
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.path.join(HERE, "..", "fonts")

# ---------------------------------------------------------------- registry
EFFECTS = {}


def effect(name, summary, needs, opts):
    """Register an effect. needs = what the creator must give Claude (plain words)."""
    def deco(fn):
        EFFECTS[name] = {"fn": fn, "summary": summary, "needs": needs, "opts": opts}
        return fn
    return deco


# ---------------------------------------------------------------- maths
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def lerp(a, b, t):
    return a + (b - a) * t


def out_cubic(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def in_cubic(x):
    x = clamp(x)
    return x ** 3


def in_out(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def out_back(x):
    x = clamp(x)
    c1 = 1.70158
    c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


def hexcol(s, a=255):
    if isinstance(s, (tuple, list)):
        return tuple(s)
    s = str(s).lstrip("#")
    if len(s) == 3:
        s = "".join(ch * 2 for ch in s)
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), a)


# ---------------------------------------------------------------- context
class Ctx:
    """What an effect sees for one frame."""

    def __init__(self, W, H, t, start, end, o, shared):
        self.W, self.H = W, H
        self.s = W / 1080.0
        self.t = t                      # absolute time in the video (seconds)
        self.start, self.end = start, end
        self.lt = t - start             # time since the effect began
        self.dur = end - start
        self.o = o                      # options for this effect
        self.shared = shared            # video info and caches

    def px(self, v):
        return v * self.s

    def opt(self, key, default=None):
        v = self.o.get(key, default)
        return default if v is None else v

    def col(self, key, default, a=255):
        return hexcol(self.opt(key, default), a)

    def abs_time(self, key, default):
        """A time option given in absolute video seconds."""
        v = self.o.get(key)
        return float(v) if v is not None else default

    def io(self, fin=0.35, fout=0.3):
        """Entrance progress (eased) and exit alpha."""
        pin = out_cubic(self.lt / fin) if fin > 0 else 1.0
        aout = clamp((self.dur - self.lt) / fout) if fout > 0 else 1.0
        return pin, aout


# ---------------------------------------------------------------- fonts and text
_FONTS = {
    "sans": "Inter-Regular.otf",
    "semi": "Inter-SemiBold.otf",
    "bold": "Inter-Bold.otf",
    "black": "InterDisplay-Black.otf",
    "pop": "Poppins-Bold.ttf",
    "serif": "Lora-Italic-Variable.ttf",
}


@lru_cache(maxsize=256)
def font(kind, size):
    f = ImageFont.truetype(os.path.join(FONT_DIR, _FONTS[kind]), max(8, int(size)))
    if kind == "serif":
        try:
            f.set_variation_by_axes([600])
        except Exception:
            pass
    return f


def text_w(txt, kind, size):
    return font(kind, size).getlength(txt)


@lru_cache(maxsize=512)
def _text_sprite(txt, kind, size, fill, shadow):
    f = font(kind, size)
    asc, desc = f.getmetrics()
    w = int(f.getlength(txt)) + 2
    h = asc + desc
    pad = int(size * 0.5) if shadow else 2
    img = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    if shadow:
        sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((pad, pad + int(size * 0.06)), txt, font=f, fill=(0, 0, 0, 120))
        sh = sh.filter(ImageFilter.GaussianBlur(max(1, size * 0.08)))
        img = Image.alpha_composite(img, sh)
    ImageDraw.Draw(img).text((pad, pad), txt, font=f, fill=fill)
    return img, pad, w, h


def blit(img, sp, x, y, alpha=1.0):
    """Paste an RGBA sprite so its top-left lands at (x, y). img is RGB."""
    if alpha <= 0:
        return
    x, y = int(round(x)), int(round(y))
    mask = sp.getchannel("A")
    if alpha < 0.999:
        mask = mask.point(lambda v: int(v * alpha))
    img.paste(sp.convert("RGB"), (x, y), mask)


def blit_c(img, sp, cx, cy, alpha=1.0, scale=1.0, angle=0.0):
    if scale != 1.0:
        w = max(1, int(sp.width * scale))
        h = max(1, int(sp.height * scale))
        sp = sp.resize((w, h), Image.BICUBIC)
    if angle:
        sp = sp.rotate(angle, resample=Image.BICUBIC, expand=True)
    blit(img, sp, cx - sp.width / 2, cy - sp.height / 2, alpha)


def text(img, txt, kind, size, fill, x, y, anchor="l", alpha=1.0, shadow=False, scale=1.0, angle=0.0):
    """Draw text. (x, y) is the left / centre / right edge and the vertical centre."""
    sp, pad, w, h = _text_sprite(txt, kind, int(size), tuple(fill), bool(shadow))
    if scale != 1.0 or angle:
        cx = x if anchor == "m" else x + w / 2 if anchor == "l" else x - w / 2
        blit_c(img, sp, cx, y, alpha, scale, angle)
        return w
    if anchor == "l":
        left = x - pad
    elif anchor == "m":
        left = x - pad - w / 2
    else:
        left = x - pad - w
    blit(img, sp, left, y - pad - h / 2, alpha)
    return w


def fit_size(txt, kind, size, max_w):
    while size > 14 and text_w(txt, kind, size) > max_w:
        size *= 0.92
    return size


def wrap(txt, kind, size, max_w):
    words, lines, cur = txt.split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if text_w(trial, kind, size) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------- shapes
SS = 3


@lru_cache(maxsize=256)
def card(w, h, r, fill, shadow=0, border=None, bw=0):
    """Anti-aliased rounded rectangle sprite, optional soft shadow."""
    w, h, r = int(w), int(h), int(r)
    pad = int(shadow * 2.2) if shadow else 0
    big = Image.new("RGBA", ((w + 2 * pad) * SS, (h + 2 * pad) * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    box = (pad * SS, pad * SS, (pad + w) * SS - 1, (pad + h) * SS - 1)
    if shadow:
        sh = Image.new("RGBA", big.size, (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        off = int(shadow * 0.4) * SS
        sd.rounded_rectangle((box[0], box[1] + off, box[2], box[3] + off), r * SS, fill=(0, 0, 0, 95))
        sh = sh.filter(ImageFilter.GaussianBlur(shadow * SS * 0.7))
        big = Image.alpha_composite(big, sh)
        d = ImageDraw.Draw(big)
    d.rounded_rectangle(box, r * SS, fill=fill, outline=border, width=int(bw * SS))
    return big.resize((w + 2 * pad, h + 2 * pad), Image.LANCZOS)


def put_card(img, x, y, w, h, r, fill, shadow=0, alpha=1.0, border=None, bw=0):
    """Draw a card whose box top-left is (x, y)."""
    sp = card(int(w), int(h), int(r), tuple(fill), int(shadow), border, bw)
    pad = int(shadow * 2.2) if shadow else 0
    blit(img, sp, x - pad, y - pad, alpha)


@lru_cache(maxsize=128)
def circle(d, fill):
    d = int(d)
    big = Image.new("RGBA", (d * SS, d * SS), (0, 0, 0, 0))
    ImageDraw.Draw(big).ellipse((0, 0, d * SS - 1, d * SS - 1), fill=fill)
    return big.resize((d, d), Image.LANCZOS)


def line_sprite(points, width, fill, pad=None):
    """Anti-aliased polyline. Returns (sprite, ox, oy) with ox, oy the top-left offset."""
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    pad = pad if pad is not None else width
    ox, oy = min(xs) - pad, min(ys) - pad
    w, h = int(max(xs) - min(xs) + 2 * pad) + 1, int(max(ys) - min(ys) + 2 * pad) + 1
    big = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    pts = [((x - ox) * SS, (y - oy) * SS) for x, y in points]
    d.line(pts, fill=fill, width=int(width * SS), joint="curve")
    r = width * SS / 2
    for px_, py_ in (pts[0], pts[-1]):
        d.ellipse((px_ - r, py_ - r, px_ + r, py_ + r), fill=fill)
    return big.resize((w, h), Image.LANCZOS), ox, oy


def shade(img, a, color=(0, 0, 0)):
    """Darken (or tint) the whole frame by amount a."""
    if a <= 0:
        return img
    return Image.blend(img, Image.new("RGB", img.size, color[:3]), clamp(a))


def fmt_num(v, decimals=0, style="west"):
    s = f"{abs(v):.{decimals}f}"
    whole, _, frac = s.partition(".")
    if style == "indian" and len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        whole = ",".join(parts + [tail])
    else:
        whole = f"{int(whole):,}"
    out = whole + ("." + frac if frac else "")
    return ("-" if v < 0 else "") + out
