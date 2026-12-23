"""Effects that draw a card or a small graphic on top of the video."""
import math

from PIL import Image, ImageDraw

from core import (effect, clamp, lerp, out_cubic, in_out, out_back, hexcol, text, text_w, fit_size, wrap,
                  put_card, card, circle, blit, blit_c, line_sprite, shade, fmt_num, SS)

INK = (24, 27, 34, 255)
MUTE = (112, 118, 130, 255)
WHITE = (255, 255, 255, 255)


def _items(raw):
    return [(it if isinstance(it, dict) else {"text": str(it)}) for it in raw]


def _times(c, items, lo=0.2, hi=0.85):
    n = len(items)
    out = []
    for i, it in enumerate(items):
        if "at" in it:
            out.append(float(it["at"]))
        else:
            out.append(c.start + c.dur * (lo + (hi - lo) * i / max(1, n - 1)))
    return out


# ------------------------------------------------------------------ tick-list
def _check(c, size, p, color=WHITE, width=7):
    """Check mark sprite drawn up to progress p (0..1)."""
    pts = [(0.22 * size, 0.52 * size), (0.43 * size, 0.72 * size), (0.78 * size, 0.30 * size)]
    l1 = math.dist(pts[0], pts[1])
    l2 = math.dist(pts[1], pts[2])
    d = p * (l1 + l2)
    if d <= l1:
        f = d / l1
        use = [pts[0], (lerp(pts[0][0], pts[1][0], f), lerp(pts[0][1], pts[1][1], f))]
    else:
        f = (d - l1) / l2
        use = [pts[0], pts[1], (lerp(pts[1][0], pts[2][0], f), lerp(pts[1][1], pts[2][1], f))]
    return line_sprite(use, c.px(width), color)


@effect("tick-list", "A card with a checklist. Each item ticks at the moment you say it.",
        "The items, and when to tick each", "items (text or {text, at}), title, pos top|bottom, color")
def tick_list(c, img):
    items = _items(c.o["items"])
    ticks = _times(c, items)
    title = c.opt("title", "")
    pin, aout = c.io()
    cw, rowh, pad = c.px(860), c.px(104), c.px(36)
    th = c.px(100) if title else 0
    ch = pad * 2 + th + len(items) * rowh
    top = c.opt("pos", "bottom") == "top"
    y = c.H * 0.115 if top else c.H * 0.80 - ch
    y += (1 - pin) * c.px(70) * (-1 if top else 1)
    x = (c.W - cw) / 2
    a = pin * aout
    put_card(img, x, y, cw, ch, c.px(44), (255, 255, 255, 240), shadow=c.px(28), alpha=a)
    accent = c.col("color", "#34C759")
    yy = y + pad
    if title:
        text(img, title, "bold", c.px(46), INK, x + pad, yy + th / 2 - c.px(8), "l", alpha=a)
        yy += th
    bs = int(c.px(58))
    for it, tk in zip(items, ticks):
        yc = yy + rowh / 2
        p = out_cubic((c.t - tk) / 0.22)
        put_card(img, x + pad, yc - bs / 2, bs, bs, c.px(17), (255, 255, 255, 0), alpha=a,
                 border=(190, 196, 206, 255), bw=c.px(4))
        if p > 0:
            put_card(img, x + pad, yc - bs / 2, bs, bs, c.px(17), accent, alpha=a * p)
            sp, ox, oy = _check(c, bs, clamp((c.t - tk - 0.06) / 0.22))
            blit(img, sp, x + pad + ox, yc - bs / 2 + oy, a)
        text(img, it["text"], "semi", c.px(46), INK if p < 0.5 else MUTE, x + pad + bs + c.px(28), yc, "l", alpha=a)
        yy += rowh
    return img


# ------------------------------------------------------------------ comment-pop
@effect("comment-pop", "A comment types itself into a comment box, posts, and lands as a comment with a heart.",
        "The comment and your handle", "text, handle, reply_to, y, color")
def comment_pop(c, img):
    msg = c.opt("text", "Great video!")
    handle = c.opt("handle", "yourhandle")
    accent = c.col("color", "#0095F6")
    pin, aout = c.io()
    a = pin * aout
    cw = c.px(900)
    x = (c.W - cw) / 2
    ybar = c.H * float(c.opt("y", 0.72))
    cps = 15.0
    t_type = 0.5
    n = len(msg)
    t_post = t_type + n / cps + 0.55
    lt = c.lt
    shown = msg[: int(clamp((lt - t_type) * cps, 0, n))] if lt < t_post else ""
    # input bar
    bh = c.px(112)
    put_card(img, x, ybar, cw, bh, bh / 2, (255, 255, 255, 245), shadow=c.px(22), alpha=a)
    av = int(c.px(70))
    blit(img, circle(av, accent[:3] + (255,)), x + c.px(22), ybar + (bh - av) / 2, a)
    text(img, handle[:1].upper(), "bold", c.px(36), WHITE, x + c.px(22) + av / 2, ybar + bh / 2, "m", alpha=a)
    tx = x + c.px(22) + av + c.px(24)
    if shown:
        w = text(img, shown, "sans", c.px(40), INK, tx, ybar + bh / 2, "l", alpha=a)
        if int(lt * 2.4) % 2 == 0 and lt < t_post:
            put_card(img, tx + w + c.px(4), ybar + bh / 2 - c.px(24), c.px(3), c.px(48), 1, INK, alpha=a)
        text(img, "Post", "bold", c.px(40), accent, x + cw - c.px(36), ybar + bh / 2, "r", alpha=a)
    else:
        text(img, "Add a comment...", "sans", c.px(40), (150, 155, 165, 255), tx, ybar + bh / 2, "l", alpha=a)
    # the posted comment
    if lt >= t_post:
        p = out_back((lt - t_post) / 0.35)
        lines = wrap(msg, "sans", c.px(40), cw - c.px(260))
        ch = c.px(150) + len(lines) * c.px(50)
        ycard = ybar - ch - c.px(26)
        yoff = (1 - clamp(p)) * c.px(40)
        al = a * clamp((lt - t_post) / 0.2)
        put_card(img, x, ycard + yoff, cw, ch, c.px(40), (255, 255, 255, 245), shadow=c.px(22), alpha=al)
        blit(img, circle(av, accent[:3] + (255,)), x + c.px(26), ycard + yoff + c.px(26), al)
        text(img, handle[:1].upper(), "bold", c.px(36), WHITE, x + c.px(26) + av / 2, ycard + yoff + c.px(26) + av / 2,
             "m", alpha=al)
        hx = x + c.px(26) + av + c.px(24)
        text(img, handle, "bold", c.px(38), INK, hx, ycard + yoff + c.px(48), "l", alpha=al)
        for i, ln in enumerate(lines):
            text(img, ln, "sans", c.px(40), INK, hx, ycard + yoff + c.px(108) + i * c.px(50), "l", alpha=al)
        text(img, "now   Reply", "semi", c.px(30), MUTE, hx, ycard + yoff + ch - c.px(40), "l", alpha=al)
        # heart pops
        hp = out_back((lt - t_post - 0.5) / 0.3)
        hx2, hy2 = x + cw - c.px(70), ycard + yoff + c.px(66)
        sz = c.px(46) * max(0.001, hp if hp > 0 else 0)
        col = (255, 59, 92, 255) if hp > 0 else (190, 196, 206, 255)
        _heart(img, hx2, hy2, sz if hp > 0 else c.px(46), col, al)
    return img


def _heart(img, cx, cy, size, fill, alpha=1.0):
    n = 60
    pts = []
    for i in range(n + 1):
        t = i / n * 2 * math.pi
        x = 16 * math.sin(t) ** 3
        y = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
        pts.append((x, y))
    k = size / 34.0
    w = int(size + 4)
    big = Image.new("RGBA", (w * SS, w * SS), (0, 0, 0, 0))
    ImageDraw.Draw(big).polygon([(w * SS / 2 + x * k * SS, w * SS / 2 + y * k * SS) for x, y in pts], fill=fill)
    sp = big.resize((w, w), Image.LANCZOS)
    blit(img, sp, cx - w / 2, cy - w / 2, alpha)


# ------------------------------------------------------------------ follow-flip
@effect("follow-flip", "A Follow button gets tapped and flips to Following.", "Nothing (optional: when to tap)",
        "at (seconds), x, y, color")
def follow_flip(c, img):
    pin, aout = c.io(0.3, 0.3)
    a = pin * aout
    at = c.abs_time("at", c.start + c.dur * 0.5)
    bw_, bh = c.px(480), c.px(136)
    cx = c.W * float(c.opt("x", 0.5))
    cy = c.H * float(c.opt("y", 0.70))
    tap = clamp((c.t - (at - 0.12)) / 0.12)
    done = c.t >= at
    pop = out_back((c.t - at) / 0.3) if done else 0
    scale = 1.0 - 0.07 * tap * (0 if done and c.t - at > 0.1 else 1)
    if done:
        scale = 1.0 + 0.08 * math.sin(clamp((c.t - at) / 0.3) * math.pi)
    blue = c.col("color", "#0095F6")
    if done:
        sp = card(int(bw_), int(bh), int(c.px(30)), (239, 239, 239, 255), int(c.px(24)))
        lab, colr = "Following", INK
    else:
        sp = card(int(bw_), int(bh), int(c.px(30)), blue, int(c.px(24)))
        lab, colr = "Follow", WHITE
    blit_c(img, sp, cx, cy, a, scale)
    text(img, lab, "bold", c.px(52), colr, cx, cy, "m", alpha=a, scale=scale)
    # tap ripple
    rp = clamp((c.t - (at - 0.1)) / 0.5)
    if 0 < rp < 1:
        d = int(c.px(70 + 210 * out_cubic(rp)))
        ring = Image.new("RGBA", (d * SS, d * SS), (0, 0, 0, 0))
        ImageDraw.Draw(ring).ellipse((0, 0, d * SS - 1, d * SS - 1), outline=(255, 255, 255, int(200 * (1 - rp))),
                                     width=int(c.px(7) * SS))
        blit_c(img, ring.resize((d, d), Image.LANCZOS), cx + c.px(60), cy + c.px(30), a)
    return img


# ------------------------------------------------------------------ count-up
@effect("count-up", "A big number counts up to your figure.", "The number and a short label",
        "to, from, label, prefix, suffix, decimals, format west|indian, y")
def count_up(c, img):
    to = float(c.o["to"])
    fr = float(c.opt("from", 0))
    dec = int(c.opt("decimals", 0))
    pin, aout = c.io()
    a = pin * aout
    prog = out_cubic((c.lt - 0.2) / clamp(c.dur * 0.55, 0.7, 1.8))
    v = lerp(fr, to, prog)
    s = c.opt("prefix", "") + fmt_num(v, dec, c.opt("format", "west")) + c.opt("suffix", "")
    final = c.opt("prefix", "") + fmt_num(to, dec, c.opt("format", "west")) + c.opt("suffix", "")
    size = fit_size(final, "black", c.px(300), c.px(940))
    y = c.H * float(c.opt("y", 0.30))
    img = shade(img, 0.28 * a)
    sc = 0.92 + 0.08 * pin
    text(img, s, "black", size, WHITE, c.W / 2, y, "m", alpha=a, shadow=True, scale=sc)
    lab = c.opt("label", "")
    if lab:
        text(img, lab, "semi", c.px(54), (255, 255, 255, 235), c.W / 2, y + size * 0.68, "m", alpha=a, shadow=True)
    return img


# ------------------------------------------------------------------ bar-climb
@effect("bar-climb", "A card where bars climb one by one and a big number counts up.",
        "Real numbers and labels", "values, labels, title, number, suffix, color, pos top|bottom")
def bar_climb(c, img):
    vals = [float(v) for v in c.o["values"]]
    n = len(vals)
    labels = c.opt("labels", [str(i + 1) for i in range(n)])
    title = c.opt("title", "")
    big = float(c.opt("number", vals[-1]))
    suffix = c.opt("suffix", "")
    accent = c.col("color", "#7B3FF2")
    pin, aout = c.io()
    a = pin * aout
    cw, chh = c.px(880), c.px(640)
    x = (c.W - cw) / 2
    top = c.opt("pos", "bottom") == "top"
    y = c.H * 0.115 if top else c.H * 0.80 - chh
    y += (1 - pin) * c.px(70) * (-1 if top else 1)
    put_card(img, x, y, cw, chh, c.px(46), (20, 23, 30, 232), shadow=c.px(30), alpha=a)
    if title:
        text(img, title, "semi", c.px(40), (205, 210, 220, 255), x + c.px(40), y + c.px(62), "l", alpha=a)
    prog = out_cubic((c.lt - 0.3) / clamp(c.dur * 0.6, 0.8, 2.0))
    text(img, fmt_num(big * prog, 0) + suffix, "black", c.px(84), WHITE, x + cw - c.px(40), y + c.px(70), "r", alpha=a)
    area_l, area_r = x + c.px(50), x + cw - c.px(50)
    base = y + chh - c.px(86)
    maxh = c.px(330)
    slot = (area_r - area_l) / n
    bw_ = slot * 0.62
    mx = max(vals) or 1
    for i, v in enumerate(vals):
        g = out_back((c.lt - 0.3 - i * 0.14) / 0.6)
        h = max(0.0, maxh * (v / mx) * g)
        bx = area_l + slot * i + (slot - bw_) / 2
        last = i == n - 1
        col = accent if last else (accent[0], accent[1], accent[2], 110)
        if h > 2:
            put_card(img, bx, base - h, bw_, h, min(c.px(14), bw_ / 2), col, alpha=a)
        text(img, str(labels[i]), "semi", c.px(32), (185, 190, 200, 255), bx + bw_ / 2, base + c.px(40), "m", alpha=a)
        if g > 0.9:
            text(img, fmt_num(v, 0), "bold", c.px(30), WHITE, bx + bw_ / 2, base - h - c.px(26), "m", alpha=a)
    return img


# ------------------------------------------------------------------ name-tag
@effect("name-tag", "A lower-third name tag slides in from the side.", "Name and role",
        "name, role, color, y")
def name_tag(c, img):
    name, role = c.o["name"], c.opt("role", "")
    accent = c.col("color", "#FFC83D")
    pin, aout = c.io(0.45, 0.35)
    a = aout
    nw = text_w(name, "bold", c.px(64))
    rw = text_w(role, "semi", c.px(38)) if role else 0
    w = max(nw, rw) + c.px(120)
    h = c.px(150 if role else 110)
    x = c.px(60) - (1 - pin) * (w + c.px(100))
    y = c.H * float(c.opt("y", 0.70)) - h / 2
    put_card(img, x, y, w, h, c.px(30), (18, 20, 27, 220), shadow=c.px(22), alpha=a)
    put_card(img, x + c.px(24), y + c.px(24), c.px(10), h - c.px(48), c.px(5), accent, alpha=a)
    text(img, name, "bold", c.px(64), WHITE, x + c.px(58), y + (c.px(56) if role else h / 2), "l", alpha=a)
    if role:
        text(img, role, "semi", c.px(38), (200, 205, 215, 255), x + c.px(58), y + c.px(112), "l", alpha=a)
    return img


# ------------------------------------------------------------------ headline-card
@effect("headline-card", "A headline card drops in at the top with one phrase highlighted.", "Your headline",
        "text (use | for a new line), highlight, color, y")
def headline_card(c, img):
    lines = str(c.o["text"]).split("|")
    hl = [w.lower().strip(".,!?") for w in str(c.opt("highlight", "")).split()]
    accent = c.col("color", "#FFC83D")
    pin, aout = c.io(0.45, 0.3)
    a = aout
    size = c.px(88)
    for ln in lines:
        size = min(size, fit_size(ln.strip(), "black", size, c.px(900)))
    lh = size * 1.22
    pad = c.px(46)
    w = max(text_w(l.strip(), "black", size) for l in lines) + pad * 2
    h = lh * len(lines) + pad * 1.6
    x = (c.W - w) / 2
    y = c.H * float(c.opt("y", 0.115)) - (1 - out_back(pin)) * (h + c.px(260))
    put_card(img, x, y, w, h, c.px(40), (255, 255, 255, 245), shadow=c.px(28), alpha=a)
    yy = y + pad * 0.8 + lh / 2
    for ln in lines:
        ln = ln.strip()
        lw = text_w(ln, "black", size)
        xx = x + (w - lw) / 2
        for word in ln.split(" "):
            ww = text_w(word, "black", size)
            sp = text_w(" ", "black", size)
            if word.lower().strip(".,!?") in hl and hl:
                put_card(img, xx - c.px(10), yy - lh * 0.40, ww + c.px(20), lh * 0.80, c.px(16), accent, alpha=a)
            text(img, word, "black", size, INK, xx, yy, "l", alpha=a)
            xx += ww + sp
        yy += lh
    return img


# ------------------------------------------------------------------ message-stack
@effect("message-stack", "Message notifications slide in from the top and stack up.", "The messages (and a sender name)",
        "messages, sender, gap (seconds between), y")
def message_stack(c, img):
    msgs = [str(m) for m in c.o["messages"]]
    sender = c.opt("sender", "Messages")
    gap = float(c.opt("gap", 0.9))
    pin, aout = c.io(0.1, 0.35)
    cw, chh = c.px(920), c.px(140)
    x = (c.W - cw) / 2
    y0 = c.H * float(c.opt("y", 0.115))
    n_vis = 0
    for i in range(len(msgs)):
        if c.lt >= 0.3 + i * gap:
            n_vis = i + 1
    for i in range(n_vis):
        born = 0.3 + i * gap
        p = out_back((c.lt - born) / 0.4)
        age_slots = n_vis - 1 - i                   # newest on top, older pushed down
        shift = 0.0
        if i < len(msgs) - 1 and c.lt >= 0.3 + (i + 1) * gap:
            shift = out_cubic((c.lt - (0.3 + (i + 1) * gap)) / 0.35)
        slot = (n_vis - 1 - i) - (1 - shift) * 0  # final slot index
        pos_slot = age_slots - (1 - 1) * 0
        # animate: slot changes as new messages arrive
        extra = 0.0
        for j in range(i + 1, n_vis):
            extra += out_cubic((c.lt - (0.3 + j * gap)) / 0.35)
        y = y0 + extra * (chh + c.px(18)) + (1 - clamp(p)) * -c.px(220)
        al = clamp((c.lt - born) / 0.15) * aout * (1.0 if extra < 3.1 else 0.0)
        al *= (1.0 - 0.18 * min(extra, 3))
        put_card(img, x, y, cw, chh, c.px(40), (250, 250, 252, 238), shadow=c.px(22), alpha=al)
        ic = int(c.px(84))
        blit(img, circle(ic, (52, 199, 89, 255)), x + c.px(26), y + (chh - ic) / 2, al)
        put_card(img, x + c.px(26) + ic * 0.22, y + (chh - ic) / 2 + ic * 0.26, ic * 0.56, ic * 0.40, ic * 0.2, WHITE,
                 alpha=al)
        text(img, sender, "bold", c.px(36), INK, x + c.px(136), y + c.px(46), "l", alpha=al)
        txt = msgs[i]
        sz = c.px(34)
        while text_w(txt, "sans", sz) > cw - c.px(250) and len(txt) > 3:
            txt = txt[:-2]
        if txt != msgs[i]:
            txt = txt.rstrip() + "…"
        text(img, txt, "sans", sz, (70, 74, 84, 255), x + c.px(136), y + c.px(96), "l", alpha=al)
        text(img, "now", "sans", c.px(28), MUTE, x + cw - c.px(28), y + c.px(42), "r", alpha=al)
    return img


# ------------------------------------------------------------------ pull-quote
@effect("pull-quote", "A quote card with a big quotation mark.", "The quote (and who said it)",
        "text, by, color, y")
def pull_quote(c, img):
    q = str(c.o["text"])
    by = c.opt("by", "")
    accent = c.col("color", "#FFC83D")
    pin, aout = c.io()
    a = pin * aout
    cw = c.px(900)
    size = c.px(60)
    lines = wrap(q, "serif", size, cw - c.px(120))
    while len(lines) > 5 and size > c.px(36):
        size *= 0.9
        lines = wrap(q, "serif", size, cw - c.px(120))
    lh = size * 1.28
    chh = c.px(190) + lh * len(lines) + (c.px(100) if by else c.px(30))
    x = (c.W - cw) / 2
    y = c.H * float(c.opt("y", 0.30)) - chh / 2 + (1 - pin) * c.px(50)
    put_card(img, x, y, cw, chh, c.px(46), (16, 19, 26, 228), shadow=c.px(30), alpha=a)
    text(img, "\u201c", "serif", c.px(230), accent, x + c.px(54), y + c.px(120), "l", alpha=a)
    yy = y + c.px(190) + lh / 2
    for ln in lines:
        text(img, ln, "serif", size, WHITE, x + c.px(60), yy, "l", alpha=a)
        yy += lh
    if by:
        text(img, by, "bold", c.px(38), accent, x + c.px(60), yy + c.px(18), "l", alpha=a)
    return img


# ------------------------------------------------------------------ step-badges
@effect("step-badges", "Numbered badges pop in one by one down the side, each with a short label.",
        "The steps, and when each appears", "items (text or {text, at}), color, y")
def step_badges(c, img):
    items = _items(c.o["items"])
    times = _times(c, items, 0.1, 0.75)
    accent = c.col("color", "#FFC83D")
    _, aout = c.io(0.01, 0.3)
    y0 = c.H * float(c.opt("y", 0.30))
    for i, (it, tm) in enumerate(zip(items, times)):
        p = out_back((c.t - tm) / 0.4)
        if p <= 0:
            continue
        al = clamp((c.t - tm) / 0.15) * aout
        yc = y0 + i * c.px(150)
        d = int(c.px(104))
        blit_c(img, circle(d, accent), c.px(80) + d / 2, yc, al, clamp(p, 0, 1.15))
        text(img, str(i + 1), "black", c.px(62), INK, c.px(80) + d / 2, yc, "m", alpha=al, scale=clamp(p, 0, 1.15))
        lw = text_w(it["text"], "bold", c.px(46)) + c.px(70)
        lx = c.px(80) + d + c.px(20)
        put_card(img, lx - (1 - clamp(p)) * c.px(40), yc - c.px(48), lw, c.px(96), c.px(48), (255, 255, 255, 242),
                 shadow=c.px(18), alpha=al)
        text(img, it["text"], "bold", c.px(46), INK, lx + c.px(35) - (1 - clamp(p)) * c.px(40), yc, "l", alpha=al)
    return img


# ------------------------------------------------------------------ price-tag
@effect("price-tag", "A price tag swings in on a string.", "The price (and a short label)",
        "price, label, color, x, y")
def price_tag(c, img):
    price = str(c.o["price"])
    label = c.opt("label", "")
    accent = c.col("color", "#FFC83D")
    pin, aout = c.io(0.4, 0.3)
    pf = fit_size(price, "black", c.px(100), c.px(520))
    w = int(max(c.px(420), text_w(price, "black", pf) + c.px(80)))
    h = int(c.px(240))
    str_len = int(c.px(130))
    pad = int(c.px(30))
    sp = Image.new("RGBA", (w + 2 * pad, str_len + h + 2 * pad), (0, 0, 0, 0))
    d = ImageDraw.Draw(sp)
    d.line((sp.width // 2, 0, sp.width // 2, str_len + pad), fill=(235, 235, 235, 255), width=max(2, int(c.px(5))))
    sp.alpha_composite(card(w, h, int(c.px(34)), accent), (pad, str_len + pad))
    hole = int(c.px(26))
    d.ellipse((sp.width // 2 - hole // 2, str_len + pad + int(c.px(22)), sp.width // 2 + hole // 2,
               str_len + pad + int(c.px(22)) + hole), fill=(0, 0, 0, 90))
    from core import _text_sprite
    ps, ppad, pw, ph = _text_sprite(price, "black", int(pf), INK, False)
    sp.alpha_composite(ps, (int(sp.width / 2 - ppad - pw / 2), int(str_len + pad + h * 0.60 - ppad - ph / 2)))
    if label:
        ls, lpad, lw, lh = _text_sprite(label, "semi", int(c.px(36)), (70, 56, 10, 255), False)
        sp.alpha_composite(ls, (int(sp.width / 2 - lpad - lw / 2), int(str_len + pad + h * 0.32 - lpad - lh / 2)))
    swing = math.sin(c.lt * 7.0) * math.exp(-c.lt * 1.6) * 20
    drop = (1 - out_cubic(c.lt / 0.45)) * -c.px(700)
    cx = c.W * float(c.opt("x", 0.72))
    top = c.H * float(c.opt("y", 0.08))
    # rotate around the string's top end
    big = Image.new("RGBA", (sp.width, sp.height * 2), (0, 0, 0, 0))
    big.alpha_composite(sp, (0, sp.height))
    rot = big.rotate(swing, resample=Image.BICUBIC, center=(sp.width // 2, sp.height))
    blit(img, rot, cx - sp.width / 2, top + drop - sp.height, aout * pin)
    return img


# ------------------------------------------------------------------ star-rating
def _star(size, fill):
    pts = []
    for i in range(10):
        r = size / 2 * (1 if i % 2 == 0 else 0.42)
        ang = -math.pi / 2 + i * math.pi / 5
        pts.append((size / 2 + r * math.cos(ang), size / 2 + r * math.sin(ang)))
    big = Image.new("RGBA", (int(size) * SS, int(size) * SS), (0, 0, 0, 0))
    ImageDraw.Draw(big).polygon([(x * SS, y * SS) for x, y in pts], fill=fill)
    return big.resize((int(size), int(size)), Image.LANCZOS)


@effect("star-rating", "Five stars fill up to your rating.", "The rating and a label",
        "rating, label, color, y")
def star_rating(c, img):
    rating = float(c.opt("rating", 5))
    label = c.opt("label", "")
    gold = c.col("color", "#FFC83D")
    pin, aout = c.io()
    a = pin * aout
    size = c.px(120)
    gap = c.px(16)
    total = 5 * size + 4 * gap
    x0 = (c.W - total) / 2
    y = c.H * float(c.opt("y", 0.30))
    put_card(img, x0 - c.px(50), y - size / 2 - c.px(50), total + c.px(100), size + c.px(100) + (c.px(80) if label else 0),
             c.px(50), (16, 19, 26, 215), shadow=c.px(24), alpha=a)
    for i in range(5):
        base = _star(size, (255, 255, 255, 60))
        blit(img, base, x0 + i * (size + gap), y - size / 2, a)
        need = clamp(rating - i)
        g = clamp((c.lt - 0.25 - i * 0.16) / 0.3)
        f = need * g
        if f > 0:
            full = _star(size, gold)
            if f < 1:
                full = full.crop((0, 0, max(1, int(size * f)), int(size)))
            blit(img, full, x0 + i * (size + gap), y - size / 2, a)
    if label:
        text(img, label, "bold", c.px(46), WHITE, c.W / 2, y + size / 2 + c.px(56), "m", alpha=a)
    return img


# ------------------------------------------------------------------ pill-tags
@effect("pill-tags", "Rounded tags pop in one after another.", "A few short words",
        "items, color, y, style light|accent")
def pill_tags(c, img):
    items = [str(i) for i in c.o["items"]]
    accent = c.col("color", "#FFC83D")
    style = c.opt("style", "light")
    _, aout = c.io(0.01, 0.3)
    size = c.px(46)
    padx, h = c.px(40), c.px(98)
    widths = [text_w(t, "bold", size) + padx * 2 for t in items]
    rows, cur, cw_ = [], [], 0
    maxw = c.px(940)
    for i, w in enumerate(widths):
        if cur and cw_ + w + c.px(20) > maxw:
            rows.append(cur)
            cur, cw_ = [], 0
        cur.append(i)
        cw_ += w + (c.px(20) if cur[:-1] else 0)
    if cur:
        rows.append(cur)
    y0 = c.H * float(c.opt("y", 0.22))
    for r, row in enumerate(rows):
        rw = sum(widths[i] for i in row) + c.px(20) * (len(row) - 1)
        x = (c.W - rw) / 2
        for i in row:
            tm = 0.15 + i * 0.22
            p = out_back((c.lt - tm) / 0.4)
            if p > 0:
                al = clamp((c.lt - tm) / 0.12) * aout
                cx, cy = x + widths[i] / 2, y0 + r * (h + c.px(20))
                fill = accent if style == "accent" else (255, 255, 255, 242)
                sp = card(int(widths[i]), int(h), int(h / 2), fill, int(c.px(16)))
                blit_c(img, sp, cx, cy, al, clamp(p, 0.01, 1.12))
                text(img, items[i], "bold", size, INK, cx, cy, "m", alpha=al, scale=clamp(p, 0.01, 1.12))
            x += widths[i] + c.px(20)
    return img


# ------------------------------------------------------------------ sticky-note
@effect("sticky-note", "A yellow sticky note drops onto the screen with your words on it.", "A short note",
        "text, color, x, y, tilt")
def sticky_note(c, img):
    msg = str(c.o["text"])
    col = c.col("color", "#FFE066")
    pin, aout = c.io(0.35, 0.3)
    s = int(c.px(520))
    size = c.px(54)
    lines = wrap(msg, "pop", size, s - c.px(90))
    while len(lines) * size * 1.3 > s - c.px(150) and size > c.px(28):
        size *= 0.92
        lines = wrap(msg, "pop", size, s - c.px(90))
    pad = int(c.px(40))
    sp = Image.new("RGBA", (s + 2 * pad, s + 2 * pad), (0, 0, 0, 0))
    sp.alpha_composite(card(s, s, int(c.px(14)), col, int(c.px(22))), (pad - int(c.px(22) * 2.2), pad - int(c.px(22) * 2.2)))
    tape = card(int(c.px(190)), int(c.px(54)), int(c.px(6)), (255, 255, 255, 150))
    sp.alpha_composite(tape, (pad + s // 2 - tape.width // 2, pad - tape.height // 2))
    from core import _text_sprite
    yy = pad + c.px(90)
    for ln in lines:
        ts, tpad, tw, th = _text_sprite(ln, "pop", int(size), (60, 48, 6, 255), False)
        sp.alpha_composite(ts, (int(pad + s / 2 - tw / 2 - tpad), int(yy - tpad)))
        yy += size * 1.3
    tilt = float(c.opt("tilt", -4))
    sc = 1.0 + 0.35 * (1 - out_cubic(c.lt / 0.3))
    blit_c(img, sp, c.W * float(c.opt("x", 0.70)), c.H * float(c.opt("y", 0.27)), aout * clamp(c.lt / 0.12), sc, tilt)
    return img


# ------------------------------------------------------------------ ring-percent
@effect("ring-percent", "A ring fills up to a percentage while the number counts.", "The percentage and a label",
        "percent, label, color, y")
def ring_percent(c, img):
    pct = float(c.o["percent"])
    label = c.opt("label", "")
    col = c.col("color", "#FFC83D")
    pin, aout = c.io()
    a = pin * aout
    size = int(c.px(420))
    prog = out_cubic((c.lt - 0.2) / clamp(c.dur * 0.6, 0.8, 2.0))
    big = Image.new("RGBA", (size * SS, size * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    wd = int(c.px(46) * SS)
    box = (wd // 2 + 4, wd // 2 + 4, size * SS - wd // 2 - 4, size * SS - wd // 2 - 4)
    d.ellipse((box[0] - wd // 2, box[1] - wd // 2, box[2] + wd // 2, box[3] + wd // 2), fill=(16, 19, 26, 215))
    d.arc(box, 0, 360, fill=(255, 255, 255, 60), width=wd)
    if prog > 0.003:
        d.arc(box, -90, -90 + 360 * (pct / 100.0) * prog, fill=col, width=wd)
    ring = big.resize((size, size), Image.LANCZOS)
    cy = c.H * float(c.opt("y", 0.30))
    blit_c(img, ring, c.W / 2, cy, a, 0.9 + 0.1 * pin)
    text(img, f"{pct * prog:.0f}%", "black", c.px(120), WHITE, c.W / 2, cy - (c.px(14) if label else 0), "m", alpha=a)
    if label:
        text(img, label, "semi", c.px(40), (215, 220, 228, 255), c.W / 2, cy + c.px(84), "m", alpha=a)
    return img
