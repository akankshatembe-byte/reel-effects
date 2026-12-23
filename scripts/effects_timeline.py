"""The timeline effect: the shot shrinks to the top and a video-editor timeline scrolls underneath."""
from PIL import Image, ImageDraw

from core import (effect, clamp, lerp, out_cubic, in_out, hexcol, text, text_w, put_card, blit, SS)


def _mmss(t):
    t = max(0, int(round(t)))
    return f"{t // 60:02d}:{t % 60:02d}"


def _words(c):
    ws = c.opt("words")
    if ws:
        out = []
        for w in ws:
            out.append((str(w["text"]), float(w["start"]), float(w["end"])) if isinstance(w, dict) else None)
        return [w for w in out if w]
    txt = str(c.opt("text", "")).split()
    if not txt:
        return []
    step = c.dur / len(txt)
    return [(w, c.start + i * step, c.start + (i + 1) * step) for i, w in enumerate(txt)]


@effect("timeline", "The shot shrinks to the top and a video-editor timeline scrolls underneath: words, sound wave, frames.",
        "The words said in these seconds, with their times (Claude gets these from the transcript)",
        "words [{text,start,end}] or text, label, color_text, color_audio")
def timeline(c, img):
    W, H = img.size
    s = c.s
    bg = (11, 15, 23)
    p = out_cubic(c.lt / 0.45)
    q = 1 - out_cubic((c.dur - c.lt) / 0.4)          # 0 while showing, 1 at the very end
    k = p * (1 - q)
    # ---- background and the shrinking shot
    base = Image.new("RGB", (W, H), bg)
    base = Image.blend(img, base, k)
    shot_h = 1060 * s
    shot_w = shot_h * W / H
    tx0, ty0 = (W - shot_w) / 2, 120 * s
    x0, y0 = lerp(0, tx0, k), lerp(0, ty0, k)
    bw_, bh = lerp(W, shot_w, k), lerp(H, shot_h, k)
    if k > 0.001 and bw_ > 4:
        shot = img.resize((max(2, int(bw_)), max(2, int(bh))), Image.BICUBIC)
        r = int(lerp(0, 36 * s, k))
        m = Image.new("L", shot.size, 0)
        ImageDraw.Draw(m).rounded_rectangle((0, 0, shot.width - 1, shot.height - 1), r, fill=255)
        base.paste(shot, (int(x0), int(y0)), m)
    img = base
    if k <= 0.02:
        return img
    off = (1 - k) * 420 * s
    a = k
    # ---- readout
    total = c.shared.duration
    ro = f"{_mmss(c.t)} / {_mmss(total)}"
    text(img, ro, "semi", 34 * s, (214, 219, 230, 255), W / 2, 1236 * s + off, "m", alpha=a)
    # ---- ruler
    pps = 200 * s
    cx = W / 2
    ry = 1330 * s + off
    d = ImageDraw.Draw(img)
    t_left, t_right = c.t - cx / pps - 0.5, c.t + (W - cx) / pps + 0.5
    n0 = int(max(0, t_left * 5))
    n1 = int(t_right * 5) + 1
    for n in range(n0, n1):
        T = n / 5.0
        x = cx + (T - c.t) * pps
        major = n % 5 == 0
        hh = (22 if major else 11) * s
        col = tuple(int(v * a + bg[i] * (1 - a)) for i, v in enumerate((120, 128, 143)))
        d.line((x, ry - hh, x, ry), fill=col, width=max(1, int(2 * s)))
        if major:
            text(img, _mmss(T) if False else f"{int(T)}s", "sans", 26 * s, (140, 148, 163, 255), x, ry - 44 * s, "m",
                 alpha=a)
    # ---- tracks
    tcol = c.col("color_text", "#7B3FF2")
    acol = c.col("color_audio", "#D61FC8")
    y_text, y_audio, y_film = 1405 * s + off, 1503 * s + off, 1601 * s + off
    h_text, h_audio, h_film = 84 * s, 84 * s, 70 * s
    for T0, T1, y, hgt, colr in ((None, None, y_text, h_text, tcol),):
        pass
    for (word, ws, we) in _words(c):
        xa = cx + (ws - c.t) * pps
        xb = cx + (we - c.t) * pps
        if xb < -10 or xa > W + 10:
            continue
        wd = max(8 * s, xb - xa - 4 * s)
        put_card(img, xa, y_text, wd, h_text, 14 * s, tcol, alpha=a)
        label = word
        while len(label) > 1 and text_w(label, "bold", 36 * s) > wd - 22 * s:
            label = label[:-1]
        if text_w(label, "bold", 36 * s) <= wd - 10 * s:
            text(img, label, "bold", 36 * s, (255, 255, 255, 255), xa + 14 * s, y_text + h_text / 2, "l", alpha=a)
    # audio block (whole clip)
    xa = cx + (0 - c.t) * pps
    xb = cx + (total - c.t) * pps
    xa_v, xb_v = max(xa, -4), min(xb, W + 4)
    if xb_v > xa_v:
        put_card(img, xa_v, y_audio, xb_v - xa_v, h_audio, 14 * s, tuple(int(v * 0.55) for v in acol[:3]) + (255,), alpha=a)
        env = c.shared.envelope()
        rate = c.shared.env_rate
        d = ImageDraw.Draw(img)
        wc = tuple(int(v * a + bg[i] * (1 - a)) for i, v in enumerate((255, 190, 245)))
        x = max(xa_v + 3 * s, 0)
        step = max(3, int(5 * s))
        xi = int(x)
        while xi < min(xb_v - 3 * s, W):
            T = c.t + (xi - cx) / pps
            i = int(T * rate)
            if 0 <= i < len(env):
                lvl = max(float(env[i]), float(env[min(i + 1, len(env) - 1)]))
                hh = (6 + lvl * (h_audio - 22 * s)) / 2
                mid = y_audio + h_audio / 2
                d.line((xi, mid - hh, xi, mid + hh), fill=wc, width=max(2, int(3 * s)))
            xi += step
        text(img, c.opt("label", "Original audio"), "semi", 26 * s, (255, 255, 255, 235), max(xa_v, 0) + 16 * s,
             y_audio + 20 * s, "l", alpha=a)
    # filmstrip
    thumbs = c.shared.thumbs(0.2, max(8, int(70 * s)))
    stp = c.shared.thumb_step
    if thumbs:
        tw = thumbs[0].width
        tile = stp * pps
        first = int(max(0, (t_left) // stp))
        for i in range(first, min(len(thumbs), int(t_right // stp) + 2)):
            x = cx + (i * stp - c.t) * pps
            if x + tile < 0 or x > W:
                continue
            tn = thumbs[i]
            if a < 0.999:
                tn = Image.blend(Image.new("RGB", tn.size, bg), tn, a)
            img.paste(tn, (int(x), int(y_film)))
    # ---- playhead
    d = ImageDraw.Draw(img)
    pw = max(3, int(4 * s))
    ph_col = tuple(int(v * a + bg[i] * (1 - a)) for i, v in enumerate((255, 255, 255)))
    d.rounded_rectangle((cx - pw / 2, ry - 46 * s, cx + pw / 2, y_film + h_film + 26 * s), pw // 2, fill=ph_col)
    d.ellipse((cx - 11 * s, ry - 58 * s, cx + 11 * s, ry - 36 * s), fill=ph_col)
    return img
