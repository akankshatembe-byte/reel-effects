#!/usr/bin/env python3
"""reel-effects: add animated effects to a vertical video.

  fx.py list                              all effects, one line each
  fx.py describe NAME                     what an effect needs and its options
  fx.py still PLAN VIDEO OUT.png --at 3   check what an effect looks like at a time
  fx.py render PLAN VIDEO OUT.mp4         make the finished video (keeps the audio)
  fx.py one NAME VIDEO OUT.mp4 --start 2 --end 6 --opt text="Hello"

A plan is a JSON file: a list of {"fx": "tick-list", "start": 3.0, "end": 9.0, ...options}.
"""
import argparse
import json
import os
import subprocess
import sys
import shutil

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core  # noqa: E402
from core import EFFECTS, Ctx  # noqa: E402
import effects_cards  # noqa: E402,F401
import effects_frame  # noqa: E402,F401
import effects_extra  # noqa: E402,F401
import effects_timeline  # noqa: E402,F401

FPS = 30


class Say(Exception):
    """An error with a plain-words message."""


def run(cmd, **kw):
    return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, **kw)


def need_ffmpeg():
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        raise Say("FFmpeg is not installed or not on the path.")


def probe(path):
    need_ffmpeg()
    r = run(["ffprobe", "-v", "error", "-select_streams", "v:0",
             "-show_entries", "stream=width,height:stream_side_data=rotation:format=duration",
             "-of", "json", path])
    if r.returncode != 0:
        raise Say("Could not read the video: " + r.stderr.decode(errors="ignore")[:200])
    j = json.loads(r.stdout)
    st = j["streams"][0]
    w, h = int(st["width"]), int(st["height"])
    rot = 0
    for sd in st.get("side_data_list", []) or []:
        if "rotation" in sd:
            rot = int(sd["rotation"])
    if abs(rot) in (90, 270):
        w, h = h, w
    dur = float(j["format"]["duration"])
    return w, h, dur


class Shared:
    """Video facts plus slow-to-make helpers (thumbnails, sound shape), made only when asked."""

    def __init__(self, path, W, H, dur):
        self.path, self.W, self.H, self.duration = path, W, H, dur
        self._thumbs = None
        self._env = None

    def thumbs(self, step=0.2, height=140):
        """Small frames of the video every `step` seconds."""
        if self._thumbs is None:
            tw = max(2, int(round(height * self.W / self.H / 2)) * 2)
            r = run(["ffmpeg", "-v", "error", "-i", self.path, "-vf",
                     f"fps={1/step},scale={tw}:{height}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"])
            raw = r.stdout
            n = len(raw) // (tw * height * 3)
            self._thumbs = [Image.frombytes("RGB", (tw, height), raw[i * tw * height * 3:(i + 1) * tw * height * 3])
                            for i in range(n)]
            self.thumb_step = step
        return self._thumbs

    def envelope(self, rate=50):
        """Loudness of the voice, `rate` values per second, scaled 0 to 1."""
        if self._env is None:
            r = run(["ffmpeg", "-v", "error", "-i", self.path, "-vn", "-ac", "1", "-ar", "8000",
                     "-f", "s16le", "-"])
            a = np.frombuffer(r.stdout, dtype=np.int16).astype(np.float32)
            if a.size == 0:
                self._env = np.zeros(int(self.duration * rate) + 2, dtype=np.float32)
            else:
                k = 8000 // rate
                n = a.size // k
                env = np.abs(a[: n * k]).reshape(n, k).max(axis=1)
                top = np.percentile(env, 98) or 1.0
                self._env = np.clip(env / top, 0, 1).astype(np.float32)
            self.env_rate = rate
        return self._env


def load_plan(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    items = data["effects"] if isinstance(data, dict) else data
    plan = []
    for i, e in enumerate(items):
        e = dict(e)
        name = e.pop("fx", None) or e.pop("effect", None)
        if name not in EFFECTS:
            raise Say(f"Effect number {i + 1} is called '{name}', which does not exist. "
                      f"Run `fx.py list` to see the names.")
        start, end = float(e.pop("start", 0)), e.pop("end", None)
        if end is None:
            raise Say(f"The '{name}' effect needs an end time.")
        end = float(end)
        if end <= start:
            raise Say(f"The '{name}' effect ends before it starts.")
        e.update(e.pop("options", {}) or {})
        plan.append({"fx": name, "start": start, "end": end, "o": e})
    return plan


def apply(plan, img, t, shared):
    W, H = img.size
    for e in plan:
        if e["start"] <= t < e["end"]:
            c = Ctx(W, H, t, e["start"], e["end"], e["o"], shared)
            try:
                out = EFFECTS[e["fx"]]["fn"](c, img)
            except KeyError as k:
                raise Say(f"The '{e['fx']}' effect is missing '{k.args[0]}'. "
                          f"Run `fx.py describe {e['fx']}` to see what it needs.")
            img = out if out is not None else img
    return img


def out_size(src_w, src_h, width):
    w = min(src_w, width) if width else src_w
    w -= w % 2
    h = int(round(w * src_h / src_w))
    h -= h % 2
    return w, h


def decode(path, w, h, t0=None, frames=None):
    cmd = ["ffmpeg", "-v", "error"]
    if t0 is not None:
        cmd += ["-ss", f"{t0:.3f}"]
    cmd += ["-i", path, "-vf", f"fps={FPS},scale={w}:{h}"]
    if frames:
        cmd += ["-frames:v", str(frames)]
    cmd += ["-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    return cmd


def cmd_still(a):
    sw, sh, dur = probe(a.video)
    W, H = out_size(sw, sh, a.width)
    plan = load_plan(a.plan)
    shared = Shared(a.video, W, H, dur)
    base, ext = os.path.splitext(a.out)
    for k, t in enumerate(a.at):
        r = run(decode(a.video, W, H, t0=t, frames=1))
        if len(r.stdout) < W * H * 3:
            raise Say(f"There is no frame at {t} seconds. The video is {dur:.1f} seconds long.")
        img = Image.frombytes("RGB", (W, H), r.stdout[: W * H * 3])
        img = apply(plan, img, t, shared)
        path = a.out if len(a.at) == 1 else f"{base}_{t:g}{ext}"
        img.save(path)
        print(path)


def cmd_render(a):
    sw, sh, dur = probe(a.video)
    W, H = out_size(sw, sh, 540 if a.preview else a.width)
    plan = load_plan(a.plan)
    shared = Shared(a.video, W, H, dur)
    total = int(dur * FPS)
    reader = subprocess.Popen(decode(a.video, W, H), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    writer = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
         "-i", "-", "-i", a.video, "-map", "0:v", "-map", "1:a?", "-c:v", "libx264", "-preset",
         "veryfast" if a.preview else "medium", "-crf", "24" if a.preview else "17", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", a.out],
        stdin=subprocess.PIPE)
    n = 0
    fsize = W * H * 3
    try:
        while True:
            raw = reader.stdout.read(fsize)
            if len(raw) < fsize:
                break
            img = Image.frombytes("RGB", (W, H), raw)
            img = apply(plan, img, n / FPS, shared)
            writer.stdin.write(img.tobytes())
            n += 1
            if n % 60 == 0:
                print(f"  {n}/{total} frames", file=sys.stderr, flush=True)
    finally:
        writer.stdin.close()
        writer.wait()
        reader.stdout.close()
        reader.wait()
    if writer.returncode != 0:
        raise Say("FFmpeg could not write the video.")
    print(a.out)


def parse_opts(pairs):
    o = {}
    for p in pairs or []:
        k, _, v = p.partition("=")
        try:
            o[k] = json.loads(v)
        except Exception:
            o[k] = v
    return o


def cmd_one(a):
    plan_path = a.out + ".plan.json"
    e = {"fx": a.name, "start": a.start, "end": a.end}
    e.update(parse_opts(a.opt))
    with open(plan_path, "w", encoding="utf-8") as f:
        json.dump([e], f)
    a.plan = plan_path
    a.width, a.preview = a.width, False
    cmd_render(a)
    os.remove(plan_path)


def cmd_list(a):
    if a.json:
        print(json.dumps({k: {"summary": v["summary"], "needs": v["needs"]} for k, v in EFFECTS.items()}, indent=1))
        return
    for k, v in EFFECTS.items():
        print(f"{k:16} {v['summary']}  [needs: {v['needs']}]")


def cmd_describe(a):
    if a.name not in EFFECTS:
        raise Say("No effect called that. Run `fx.py list`.")
    v = EFFECTS[a.name]
    print(f"{a.name}: {v['summary']}\nNeeds: {v['needs']}\nOptions: {v['opts']}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("list")
    s.add_argument("--json", action="store_true")
    s.set_defaults(f=cmd_list)
    s = sub.add_parser("describe")
    s.add_argument("name")
    s.set_defaults(f=cmd_describe)
    s = sub.add_parser("still")
    s.add_argument("plan")
    s.add_argument("video")
    s.add_argument("out")
    s.add_argument("--at", type=float, action="append", required=True)
    s.add_argument("--width", type=int, default=1080)
    s.set_defaults(f=cmd_still)
    s = sub.add_parser("render")
    s.add_argument("plan")
    s.add_argument("video")
    s.add_argument("out")
    s.add_argument("--width", type=int, default=1080)
    s.add_argument("--preview", action="store_true", help="small and quick, for checking")
    s.set_defaults(f=cmd_render)
    s = sub.add_parser("one")
    s.add_argument("name")
    s.add_argument("video")
    s.add_argument("out")
    s.add_argument("--start", type=float, required=True)
    s.add_argument("--end", type=float, required=True)
    s.add_argument("--opt", action="append")
    s.add_argument("--width", type=int, default=1080)
    s.set_defaults(f=cmd_one)
    a = ap.parse_args()
    try:
        a.f(a)
    except Say as e:
        print("Problem: " + str(e), file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
