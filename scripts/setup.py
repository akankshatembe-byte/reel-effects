#!/usr/bin/env python3
"""Checks everything reel-effects needs."""
import shutil, subprocess, sys
ok = True
for mod in ("PIL", "numpy"):
    try:
        __import__(mod)
        print("ok  ", mod)
    except ImportError:
        ok = False
        print("MISSING", mod, "-> run: pip install pillow numpy")
for tool in ("ffmpeg", "ffprobe"):
    if shutil.which(tool):
        print("ok  ", tool)
    else:
        ok = False
        print("MISSING", tool, "-> install FFmpeg (Windows: winget install ffmpeg | Mac: brew install ffmpeg)")
print("READY" if ok else "NOT READY: fix the lines marked MISSING, then run this again")
sys.exit(0 if ok else 1)
