"""Effects built from words and shapes: cross-out, stamp, countdown, big words, arrows and more."""
import math
import random

import numpy as np
from PIL import Image, ImageDraw

from core import (effect, clamp, lerp, out_cubic, in_out, out_back, hexcol, text, text_w, fit_size, wrap,
                  put_card, card, circle, blit, blit_c, line_sprite, shade, SS, _text_sprite)
from effects_frame import _zoom

INK = (24, 27, 34, 255)


@effect("cross-out", "A big word on a dimmed shot gets a red line drawn through it. Great for 'stop doing this'.",
        "The word or phrase, and when to cross it", "text, at, color, y")
def cross_out(c, img):
    word = str(c.o["text"])
    at = c.abs_time("at", c.start + c.dur * 0.45)
    red = c.col("color", "#FF3B30")
    pin, aout = c.io(0.3, 0.3)
    img = shade(img, 0.42 * pin * aout)
    size = fit_size(word, "serif", c.px(190), c.px(900))
    y = c.H * float(c.opt("y", 0.40))
    w = text_w(word, "serif", size)
    sc = 0.9 + 0.1 * out_back(c.lt / 0.4)
    text(img, word, "serif", size, (255, 255, 255, 255), c.W / 2, y, "m", alpha=pin * aout, shadow=True, scale=sc)
    p = out_cubic((c.t - at) / 0.28)
    if p > 0:
        x0, x1 = c.W / 2 - w / 2 - c.px(30), c.W / 2 + w / 2 + c.px(30)
        xe = lerp(x0, x1, p)
        sp, ox, oy = line_sprite([(x0, y + size * 0.1), (xe, y - size * 0.1)], c.px(18), red)
        blit(img, sp, ox, oy, aout)
    return img


@effect("stamp", "A word slams onto the screen like a stamp, with a small shake.", "The word",
        "text, at, color, angle, y")
def stamp(c, img):
    word = str(c.o["text"]).upper()
    at = c.abs_time("at", c.start + 0.2)
    col = c.col("color", "#FF3B30")
    dt = c.t - at
    aout = clamp((c.end - c.t) / 0.3)
    if dt < 0:
        return img
    k = clamp(dt / 0.14)
    scale = lerp(2.4, 1.0, out_cubic(k))
    if dt < 0.14:
        al = k
    else:
        al = 1.0
    if 0.14 <= dt < 0.5:
        r = random.Random(int(c.t * 30))
        sh = (1 - (dt - 0.14) / 0.36) * c.px(14)
        img = _zoom(img, 1.0, 0.5, 0.5, r.uniform(-1, 1) * sh, r.uniform(-1, 1) * sh)
    size = fit_size(word, "black", c.px(170), c.px(780))
    w = text_w(word, "black", size)
    bw_, bh = int(w + c.px(110)), int(size * 1.5)
    sp = card(bw_, bh, int(c.px(24)), (0, 0, 0, 0), 0, col, c.px(14))
    ts, tpad, tw, th = _text_sprite(word, "black", int(size), col, False)
    sp.alpha_composite(ts, (int(bw_ / 2 - tw / 2 - tpad), int(bh / 2 - th / 2 - tpad)))
    blit_c(img, sp, c.W / 2, c.H * float(c.opt("y", 0.40)), al * aout, scale, float(c.opt("angle", -8)))
    return img


@effect("countdown", "Numbers pop one by one inside a ring: 3, 2, 1.", "How many to count down from",
        "from, color, y, last_word")
def countdown(c, img):
    n = int(c.opt("from", 3))
    last = c.opt("last_word", "")
    col = c.col("color", "#FFC83D")
    step = c.dur / (n + (1 if last else 0))
    idx = int(clamp(c.lt // step, 0, n - (0 if last else 1)))
    local = (c.lt - idx * step) / step
    label = str(n - idx) if idx < n else last
    size = int(c.px(360))
    cy = c.H * float(c.opt("y", 0.38))
    img = shade(img, 0.30)
    p = out_back(local / 0.35)
    fade = 1 - clamp((local - 0.8) / 0.2)
    ring = Image.new("RGBA", (size * SS, size * SS), (0, 0, 0, 0))
    wd = int(c.px(26) * SS)
    d = ImageDraw.Draw(ring)
    d.arc((wd, wd, size * SS - wd, size * SS - wd), -90, -90 + 360 * (1 - local), fill=col, width=wd)
    d.ellipse((wd * 2, wd * 2, size * SS - wd * 2, size * SS - wd * 2), fill=(0, 0, 0, 80))
    blit_c(img, ring.resize((size, size), Image.LANCZOS), c.W / 2, cy, fade, clamp(p, 0.01, 1.1))
    text(img, label, "black", c.px(250) if len(label) < 3 else c.px(110), (255, 255, 255, 255), c.W / 2, cy, "m",
         alpha=fade, scale=clamp(p, 0.01, 1.1), shadow=True)
    return img


@effect("big-word", "One huge word fills the screen on a dimmed shot. Use it on the single word that matters.",
        "The word", "text, color, y")
def big_word(c, img):
    word = str(c.o["text"])
    col = c.col("color", "#FFFFFF")
    pin, aout = c.io(0.25, 0.25)
    img = shade(img, 0.38 * pin * aout)
    size = fit_size(word, "black", c.px(330), c.px(960))
    sc = lerp(1.35, 1.0, out_cubic(c.lt / 0.3))
    text(img, word, "black", size, col, c.W / 2, c.H * float(c.opt("y", 0.40)), "m", alpha=pin * aout, scale=sc,
         shadow=True)
    return img


@effect("highlight-swipe", "A marker swipe highlights a phrase of text, then the text settles.",
        "The phrase", "text, color, y, at")
def highlight_swipe(c, img):
    msg = str(c.o["text"])
    col = c.col("color", "#FFC83D")
    pin, aout = c.io(0.3, 0.3)
    size = fit_size(msg, "black", c.px(90), c.px(880))
    w = text_w(msg, "black", size)
    y = c.H * float(c.opt("y", 0.42))
    at = c.abs_time("at", c.start + 0.35)
    p = out_cubic((c.t - at) / 0.45)
    x = (c.W - w) / 2
    bh = size * 1.1
    if p > 0:
        put_card(img, x - c.px(18), y - bh / 2 + c.px(6), (w + c.px(36)) * p, bh, c.px(10), col, alpha=aout)
    text(img, msg, "black", size, INK if p > 0.4 else (255, 255, 255, 255), c.W / 2, y, "m", alpha=pin * aout,
         shadow=p < 0.4)
    return img


@effect("arrow-point", "A hand-drawn style arrow draws itself and points at something.",
        "Where it points (x, y from 0 to 1)", "to_x, to_y, from_x, from_y, color, label")
def arrow_point(c, img):
    tx, ty = float(c.opt("to_x", 0.7)) * c.W, float(c.opt("to_y", 0.5)) * c.H
    fx, fy = float(c.opt("from_x", 0.35)) * c.W, float(c.opt("from_y", 0.3)) * c.H
    col = c.col("color", "#FFC83D")
    aout = clamp((c.end - c.t) / 0.3)
    p = out_cubic(c.lt / 0.6)
    mx, my = (fx + tx) / 2 - (ty - fy) * 0.25, (fy + ty) / 2 + (tx - fx) * 0.25
    pts = []
    n = 28
    for i in range(int(n * p) + 1):
        u = i / n
        pts.append(((1 - u) ** 2 * fx + 2 * (1 - u) * u * mx + u * u * tx,
                    (1 - u) ** 2 * fy + 2 * (1 - u) * u * my + u * u * ty))
    if len(pts) >= 2:
        sp, ox, oy = line_sprite(pts, c.px(14), col)
        blit(img, sp, ox, oy, aout)
        if p > 0.9:
            ex, ey = pts[-1]
            px_, py_ = pts[-3] if len(pts) > 3 else pts[0]
            ang = math.atan2(ey - py_, ex - px_)
            hl = c.px(54)
            a1 = (ex - hl * math.cos(ang - 0.5), ey - hl * math.sin(ang - 0.5))
            a2 = (ex - hl * math.cos(ang + 0.5), ey - hl * math.sin(ang + 0.5))
            sp2, ox2, oy2 = line_sprite([a1, (ex, ey), a2], c.px(14), col)
            blit(img, sp2, ox2, oy2, aout * clamp((p - 0.9) / 0.1))
    lab = c.opt("label", "")
    if lab:
        text(img, lab, "pop", c.px(46), (255, 255, 255, 255), fx, fy - c.px(40), "m", alpha=aout * clamp(c.lt / 0.3),
             shadow=True)
    return img


@effect("confetti", "A burst of confetti for a win, a launch or a good number.", "When to celebrate",
        "at, count, colors")
def confetti(c, img):
    at = c.abs_time("at", c.start)
    dt = c.t - at
    if dt < 0 or dt > 2.4:
        return img
    cols = c.opt("colors", ["#FFC83D", "#FF3B30", "#34C759", "#0095F6", "#7B3FF2", "#FF6AC1"])
    n = int(c.opt("count", 90))
    r = random.Random(7)
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for i in range(n):
        side = i % 2
        x0 = c.W * (0.05 if side == 0 else 0.95)
        y0 = c.H * 0.72
        ang = math.radians(r.uniform(-80, -50) if side == 0 else r.uniform(-130, -100))
        v = r.uniform(900, 1700) * c.s
        x = x0 + math.cos(ang) * v * dt
        y = y0 + math.sin(ang) * v * dt + 0.5 * 2600 * c.s * dt * dt
        w_, h_ = r.uniform(12, 26) * c.s, r.uniform(8, 16) * c.s
        rot = r.uniform(0, 6.28) + dt * r.uniform(-9, 9)
        al = int(255 * clamp((2.4 - dt) / 0.8))
        cc = hexcol(cols[i % len(cols)])[:3] + (al,)
        sq = abs(math.cos(rot))
        d.polygon([(x - w_, y - h_ * sq), (x + w_, y - h_ * sq), (x + w_, y + h_ * sq), (x - w_, y + h_ * sq)], fill=cc)
    img.paste(layer.convert("RGB"), (0, 0), layer.getchannel("A"))
    return img


@effect("wipe-title", "A title wipes in from the left over a colour bar, then wipes out.", "The title (and a small line)",
        "text, sub, color, y")
def wipe_title(c, img):
    msg = str(c.o["text"])
    sub = c.opt("sub", "")
    col = c.col("color", "#FFC83D")
    pin = in_out(c.lt / 0.45)
    pout = in_out((c.dur - c.lt) / 0.4)
    size = fit_size(msg, "black", c.px(96), c.px(860))
    h = size * 1.5 + (c.px(50) if sub else 0)
    y = c.H * float(c.opt("y", 0.62))
    W = c.W
    # bar grows from the left while entering, and shrinks toward the right while leaving
    left = 0 if pout >= 1 else W * (1 - pout)
    right = W * pin if pout >= 1 else W
    if right - left > 2:
        put_card(img, left, y - h / 2, right - left, h, 0, col)
    if min(pin, pout) > 0.5:
        text(img, msg, "black", size, INK, c.px(70), y - (c.px(24) if sub else 0), "l")
        if sub:
            text(img, sub, "semi", c.px(40), (60, 50, 20, 255), c.px(70), y + size * 0.62, "l")
    return img


@effect("progress-bar", "A progress bar fills across the bottom for the length of the effect.", "Nothing",
        "color, label, y")
def progress_bar(c, img):
    col = c.col("color", "#FFC83D")
    pin, aout = c.io(0.3, 0.3)
    p = clamp(c.lt / c.dur)
    y = c.H * float(c.opt("y", 0.89))
    x0, w = c.px(70), c.W - c.px(140)
    put_card(img, x0, y, w, c.px(20), c.px(10), (255, 255, 255, 90), alpha=pin * aout)
    if p > 0.005:
        put_card(img, x0, y, w * p, c.px(20), c.px(10), col, alpha=pin * aout)
    lab = c.opt("label", "")
    if lab:
        text(img, lab, "bold", c.px(36), (255, 255, 255, 255), x0, y - c.px(34), "l", alpha=pin * aout, shadow=True)
    return img


@effect("voice-bars", "Little sound bars that bounce with your voice.", "Nothing (uses the audio)",
        "color, y, x")
def voice_bars(c, img):
    col = c.col("color", "#FFFFFF")
    pin, aout = c.io(0.3, 0.3)
    env = c.shared.envelope()
    rate = c.shared.env_rate
    n = 15
    bw_, gap = c.px(16), c.px(12)
    total = n * bw_ + (n - 1) * gap
    x0 = c.W * float(c.opt("x", 0.5)) - total / 2
    y = c.H * float(c.opt("y", 0.80))
    for i in range(n):
        idx = int((c.t - (n // 2 - abs(i - n // 2)) * 0.02) * rate)
        lvl = float(env[idx]) if 0 <= idx < len(env) else 0.0
        lvl = clamp(lvl * (0.6 + 0.4 * math.sin(i * 1.7 + c.t * 9) ** 2), 0, 1)
        h = c.px(18) + lvl * c.px(150) * (0.55 + 0.45 * (1 - abs(i - n // 2) / (n / 2)))
        put_card(img, x0 + i * (bw_ + gap), y - h / 2, bw_, h, bw_ / 2, col, alpha=pin * aout)
    return img
