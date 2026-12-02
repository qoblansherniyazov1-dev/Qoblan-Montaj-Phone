# -*- coding: utf-8 -*-
"""Ulıwma: kadr ólshemi, qáwipsiz zona, ffmpeg/ffprobe, proekt papkaları hám JSON."""
import glob
import json
import os
import re
import subprocess
import sys

W, H, FPS = 1080, 1920, 30
# Instagram Reels qáwipsiz zonası: tekst hám grafika usı tórtmúyeshlik ishinde.
SAFE_L, SAFE_T, SAFE_R, SAFE_B = 80, 230, 1000, 1540
# y > BTN_Y bolǵanda oń tárepte layk/kommentariya túymeleri tur — tekst x <= BTN_R
BTN_Y, BTN_R = 1200, 880

SKILL = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CACHE = os.path.join(os.path.expanduser("~"), ".cache", "qoblan-montaj")

KIRISH, ESKIZ, TAYAR, WORK = "kirish", "eskiz", "tayar", ".qm"
VIDEO_EXT = (".mp4", ".mov", ".m4v", ".mkv", ".webm", ".avi", ".3gp")
IMAGE_EXT = (".jpg", ".jpeg", ".png", ".webp", ".bmp", ".heic")
AUDIO_EXT = (".mp3", ".m4a", ".wav", ".aac", ".ogg", ".opus", ".flac")
TYPES = ("talking", "voiceover", "motion", "podcast")


def say(msg):
    print(msg, flush=True)


def die(msg):
    print("QÁTE: " + msg, flush=True)
    sys.exit(1)


def run(cmd, capture=True, check=True):
    p = subprocess.run(cmd, stdout=subprocess.PIPE if capture else None,
                       stderr=subprocess.PIPE if capture else None, text=True,
                       encoding="utf-8", errors="replace")
    if check and p.returncode != 0:
        tail = (p.stderr or "")[-2000:] if capture else ""
        die("buyrıq orınlanbadı: %s\n%s" % (" ".join(str(c) for c in cmd[:8]), tail))
    return p


def root():
    return os.getcwd()


def path_in(*parts):
    return os.path.join(root(), *parts)


def ensure_dirs():
    for d in (KIRISH, ESKIZ, TAYAR, WORK):
        os.makedirs(path_in(d), exist_ok=True)


def kind_of(path):
    ext = os.path.splitext(path)[1].lower()
    if ext in IMAGE_EXT:
        return "image"
    if ext in AUDIO_EXT:
        return "audio"
    return "video"


def probe(path):
    """uzınlıq, ólshem (burılıstı esapqa alıp), fps, dawıs bar-joqlıǵı"""
    if not os.path.isfile(path):
        die("fayl joq: %s" % path)
    if kind_of(path) == "image":
        from PIL import Image
        with Image.open(path) as im:
            w, h = im.size
        return dict(path=path, kind="image", duration=0.0, width=w, height=h, fps=FPS, has_audio=False)
    out = run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path]).stdout
    d = json.loads(out or "{}")
    streams = d.get("streams", [])
    v = next((s for s in streams if s.get("codec_type") == "video"
              and not s.get("disposition", {}).get("attached_pic")), None)
    a = next((s for s in streams if s.get("codec_type") == "audio"), None)
    dur = 0.0
    for src in (d.get("format", {}), v or {}, a or {}):
        try:
            dur = float(src.get("duration"))
            break
        except (TypeError, ValueError):
            continue
    info = dict(path=path, kind="video" if v else "audio", duration=dur, has_audio=a is not None)
    if v:
        w, h = int(v["width"]), int(v["height"])
        rot = 0
        for sd in v.get("side_data_list") or []:
            if "rotation" in sd:
                rot = int(float(sd["rotation"]))
        if (v.get("tags") or {}).get("rotate"):
            rot = int(v["tags"]["rotate"])
        if abs(rot) % 180 == 90:
            w, h = h, w
        try:
            num, den = (v.get("avg_frame_rate") or "30/1").split("/")
            fps = float(num) / float(den) if float(den) else FPS
        except ValueError:
            fps = FPS
        info.update(width=w, height=h, fps=fps or FPS)
    return info


def jload(path, default=None):
    if not os.path.isfile(path):
        if default is not None:
            return default
        die("fayl joq: %s — aldınǵı qádemdi orınlań" % path)
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def jsave(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def work(name, *parts):
    return path_in(WORK, name, *parts)


def project(name):
    p = jload(work(name, "project.json"))
    p.setdefault("name", name)
    return p


def save_project(p):
    jsave(work(p["name"], "project.json"), p)


def slug(text):
    s = re.sub(r"[^\w\-]+", "_", os.path.splitext(os.path.basename(text))[0], flags=re.U).strip("_")
    return s or "video"


def next_version(folder, stem, ext):
    n = 0
    for p in glob.glob(os.path.join(folder, glob.escape(stem) + "_v*" + ext)):
        m = re.search(r"_v(\d+)" + re.escape(ext) + "$", p)
        if m:
            n = max(n, int(m.group(1)))
    return os.path.join(folder, "%s_v%d%s" % (stem, n + 1, ext))


def hex_rgb(h):
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def luminance(rgb):
    def ch(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = rgb
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def clamp(x, a, b):
    return a if x < a else b if x > b else x


def ease_out(k):
    k = clamp(k, 0.0, 1.0)
    return 1 - (1 - k) ** 3


def ease_in_out(k):
    k = clamp(k, 0.0, 1.0)
    return k * k * (3 - 2 * k)


def back_out(k, s=1.7):
    k = clamp(k, 0.0, 1.0) - 1
    return k * k * ((s + 1) * k + s) + 1
