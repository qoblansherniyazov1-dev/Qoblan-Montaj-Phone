# -*- coding: utf-8 -*-
"""Kadr-kadr jıynaw: kamera, elementler, subtitrler, ótiwler → video; eskiz, tekseriw, oblojka."""
import os
import subprocess

import numpy as np
from PIL import Image, ImageDraw

from . import elements as E
from . import looks, sfx, vision
from . import text as T
from .core import (BTN_R, BTN_Y, ESKIZ, FPS, H, SAFE_B, SAFE_L, SAFE_R, SAFE_T, TAYAR, W, clamp, die,
                   ease_in_out, ease_out, jload, next_version, path_in, run, say, work)


# ---------------------------------------------------------------- kamera
class Camera:
    def __init__(self, zooms, track):
        self.zooms = sorted(zooms, key=lambda z: z["s"])
        self.track = track

    def at(self, t):
        z = 1.0
        for e in self.zooms:
            if e["s"] <= t <= e["e"]:
                to = float(e.get("to", 1.1))
                mode = e.get("mode", "punch")
                if mode == "push":
                    z = 1 + (to - 1) * ease_in_out((t - e["s"]) / max(0.1, e["e"] - e["s"]))
                elif mode == "pull":
                    z = to - (to - 1) * ease_in_out((t - e["s"]) / max(0.1, e["e"] - e["s"]))
                else:
                    z = 1 + (to - 1) * ease_out((t - e["s"]) / 0.2)
        f = self.track.at(t, 0.6) if self.track else None
        cx, cy = (f["cx"], f["cy"]) if f else (W / 2.0, H * 0.45)
        return max(1.0, z), cx, cy

    @staticmethod
    def apply(frame, z, cx, cy):
        if z < 1.002:
            return frame
        import cv2
        M = np.array([[z, 0, cx - cx * z], [0, z, cy - cy * z]], np.float32)
        return cv2.warpAffine(frame, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

    @staticmethod
    def face(f, z, cx, cy):
        if not f:
            return None
        g = {}
        for k in ("x0", "x1", "cx"):
            g[k] = cx + (f[k] - cx) * z
        for k in ("y0", "y1", "cy", "top", "chin"):
            g[k] = cy + (f[k] - cy) * z
        g["w"], g["h"] = f["w"] * z, f["h"] * z
        return g


# ---------------------------------------------------------------- kontekst
class Ctx:
    def __init__(self, look, track, caps, video, cam):
        self.look, self.track, self.caps, self.video, self.cam = look, track, caps, video, cam
        self.cache, self._media, self._bd, self.seg = {}, {}, {}, None
        self._face_global = bool(track and track.s and any(s["f"] for s in track.s))
        self.t, self.clean, self._mask = 0.0, None, None
        self.covered = self.cover_light = False
        self.boxes = []

    @property
    def has_face(self):
        return self._face_global and not self.covered

    def begin(self, t, clean):
        self.t, self.clean, self._mask = t, clean, None
        self.covered = self.cover_light = False
        self.boxes = []

    def face_span(self, s, e):
        if self.covered:
            return None
        key = ("span", round(s, 2), round(e, 2))
        if key not in self.cache:
            res = None
            if self.track:
                fs = []
                for k in range(6):
                    t = s + (e - s) * k / 5.0
                    f = self.track.at(t)
                    if f:
                        z, cx, cy = self.cam.at(t)
                        fs.append(Camera.face(f, z, cx, cy))
                if fs:
                    res = dict(top=min(f["top"] for f in fs), chin=max(f["chin"] for f in fs),
                               x0=min(f["x0"] for f in fs), x1=max(f["x1"] for f in fs),
                               y0=min(f["y0"] for f in fs), cx=float(np.mean([f["cx"] for f in fs])),
                               h=float(np.mean([f["h"] for f in fs])))
            self.cache[key] = res
        return self.cache[key]

    def caption_top(self, s, e):
        return self.caps.top_at(s, e, self) if self.caps and self.caps.chunks else 1300.0

    def person_mask(self):
        if self._mask is None:
            if self.seg is None:
                if not vision.models_ok():
                    return None
                self.seg = vision.Seg()
            self._mask = self.seg.mask(self.clean)
        return self._mask

    def media(self, path):
        if path not in self._media:
            if not os.path.isfile(path):
                die("media fayl joq: %s" % path)
            self._media[path] = E.Media(path)
        return self._media[path]

    def backdrop(self, kind):
        if kind not in self._bd:
            self._bd[kind] = E.Backdrop(self.look, kind)
        return self._bd[kind]


# ---------------------------------------------------------------- ótiwler
def _flash(out, t, t0, color):
    k = 1 - abs(t - t0) / (0.12 if t < t0 else 0.26)
    if k <= 0:
        return out
    a = 0.85 * k ** 1.5
    return (out.astype(np.float32) * (1 - a) + np.array(color, np.float32) * a).astype(np.uint8)


def _blur(out, t, t0):
    import cv2
    k = 1 - abs(t - t0) / (0.12 if t < t0 else 0.2)
    if k <= 0:
        return out
    z = 1 + 0.16 * k
    M = np.array([[z, 0, W / 2 - W / 2 * z], [0, z, H / 2 - H / 2 * z]], np.float32)
    o = cv2.warpAffine(out, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    return cv2.GaussianBlur(o, (0, 0), 1 + 13 * k)


def _blinds(out, old, p, n=16):
    if old is None:
        return out
    res = old.copy()
    sw = W / float(n)
    for i in range(n):
        q = clamp((p - i / float(n) * 0.55) / 0.45, 0, 1)
        if q <= 0:
            continue
        x0 = int(i * sw)
        x1 = int(x0 + sw * ease_out(q) + 1)
        res[:, x0:min(W, x1)] = out[:, x0:min(W, x1)]
    return res


def _whip(out, old, p):
    import cv2
    if old is None:
        return out
    e = ease_in_out(p)
    dx = int(e * W)
    res = np.empty_like(out)
    res[:, :W - dx] = old[:, dx:]
    res[:, W - dx:] = out[:, :dx]
    k = int(60 * (1 - abs(2 * p - 1))) + 1
    return cv2.blur(res, (k, 1)) if k > 2 else res


TRANS_NEED_OLD = ("blinds", "whip")


def transitions(out, t, trs, frozen, L):
    for i, tr in enumerate(trs):
        t0, st = tr["t"], tr.get("style", "flash")
        if st == "flash" and t0 - 0.12 <= t <= t0 + 0.26:
            c = (255, 255, 255) if tr.get("color", "white") == "white" else E.col(L, tr["color"])
            out = _flash(out, t, t0, c)
        elif st == "blur" and t0 - 0.12 <= t <= t0 + 0.2:
            out = _blur(out, t, t0)
        elif st in TRANS_NEED_OLD:
            d = tr.get("d", 0.32)
            if t0 <= t < t0 + d:
                p = (t - t0) / d
                out = _blinds(out, frozen.get(i), p) if st == "blinds" else _whip(out, frozen.get(i), p)
    return out


# ---------------------------------------------------------------- bir kadr
class Composer:
    def __init__(self, p, M):
        self.p, self.M = p, M
        name = p["name"]
        self.L = looks.get(M.get("look") or p.get("look") or "navy", M.get("accent"))
        self.video = p["type"] != "motion"
        fpath = work(name, "faces.json")
        self.track = vision.FaceTrack(fpath) if (self.video and os.path.isfile(fpath)) else None
        els = M.get("elements", [])
        self.zooms = [e for e in els if e.get("kind") == "zoom"]
        self.trs = sorted([e for e in els if e.get("kind") == "transition"], key=lambda e: e["t"])
        self.els = [e for e in els if e.get("kind") in E.DRAW]
        for e in els:
            if e.get("kind") not in E.DRAW and e.get("kind") not in ("zoom", "transition"):
                say("DIQQAT: belgisiz element túri '%s' — ótkerildi" % e.get("kind"))
        self.cam = Camera(self.zooms, self.track)
        self.caps = E.Captions(M.get("captions"), self.L) if M.get("captions", {}).get("chunks") else None
        self.ctx = Ctx(self.L, self.track, self.caps, self.video, self.cam)
        y0 = 1020
        x = np.clip((np.arange(H - y0) / float(H - y0)), 0, 1)
        self.shade = (1.0 - 0.5 * x * x * (3 - 2 * x)).astype(np.float32)[:, None, None]
        self.shade_y = y0
        self.bd = E.Backdrop(self.L, "look") if not self.video else None
        self.D = float(M["duration"])

    def compose(self, raw, t):
        ctx = self.ctx
        if self.video:
            z, cx, cy = self.cam.at(t)
            frame = Camera.apply(raw, z, cx, cy).copy()
        else:
            frame = self.bd.frame(t)
        ctx.begin(t, frame.copy() if self.video else frame)
        if not self.video:
            ctx.covered, ctx.cover_light = True, self.bd.light
        for i, el in enumerate(self.els):
            if el["kind"] in E.FIRST:
                b = E.DRAW[el["kind"]](frame, el, ctx)
                if b:
                    ctx.boxes.append((i, b))
                    ctx.clean = frame.copy()
        if self.video and not ctx.covered:
            for i, el in enumerate(self.els):
                if el["kind"] == "behind":
                    b = E.draw_behind(frame, el, ctx)
                    if b:
                        ctx.boxes.append((i, b))
            sy = self.shade_y
            frame[sy:] = (frame[sy:].astype(np.float32) * self.shade).astype(np.uint8)
        for i, el in enumerate(self.els):
            if el["kind"] in E.FIRST or el["kind"] == "behind":
                continue
            b = E.DRAW[el["kind"]](frame, el, ctx)
            if b:
                ctx.boxes.append((i, b))
        if self.caps:
            b = self.caps.draw(frame, ctx)
            if b:
                ctx.boxes.append(("cap", b))
        if self.M.get("progress", True) and self.D > 0:
            y = SAFE_T - 18
            k = clamp(t / self.D, 0, 1)
            frame[y:y + 6, SAFE_L:SAFE_R] = (frame[y:y + 6, SAFE_L:SAFE_R] * 0.6 + 255 * 0.4 * 0.45).astype(np.uint8)
            frame[y:y + 6, SAFE_L:int(SAFE_L + (SAFE_R - SAFE_L) * k)] = self.L["rgb"]["accent"]
        return frame


def base_frame_at(p, t):
    path = work(p["name"], "base.mp4")
    cmd = ["ffmpeg", "-v", "error", "-ss", "%.3f" % t, "-i", path, "-frames:v", "1",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout
    if len(raw) < W * H * 3:
        return np.zeros((H, W, 3), np.uint8)
    return np.frombuffer(raw[:W * H * 3], np.uint8).reshape(H, W, 3).copy()


# ---------------------------------------------------------------- tolıq render
def render(p, M, max_mb=None):
    name = p["name"]
    C = Composer(p, M)
    D = C.D
    n = int(round(D * FPS))
    tmp = work(name, "video_noaudio.mp4")
    rate = ["-crf", "18"]
    if max_mb:
        kbps = int(max_mb * 8 * 1024 / max(1.0, D) * 0.9) - 200
        rate = ["-crf", "19", "-maxrate", "%dk" % kbps, "-bufsize", "%dk" % (2 * kbps)]
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                            "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-",
                            "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
                            "-c:v", "libx264", "-preset", "medium"] + rate +
                           ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                            "-color_range", "tv", "-r", str(FPS), tmp], stdin=subprocess.PIPE)
    reader = vision.read_frames(work(name, "base.mp4"), W, H) if C.video else None
    frozen, last = {}, None
    need = [(i, tr) for i, tr in enumerate(C.trs) if tr.get("style") in TRANS_NEED_OLD]
    events = []
    say("render: %d kadr (%.1f s)…" % (n, D))
    for f in range(n):
        t = f / float(FPS)
        raw = None
        if reader is not None:
            raw = next(reader, None)
            if raw is None:
                raw = last if last is not None else np.zeros((H, W, 3), np.uint8)
            last = raw
        out = C.compose(raw, t)
        for i, tr in need:
            if tr["t"] - 1.0 / FPS <= t < tr["t"]:
                frozen[i] = out.copy()
        out = transitions(out, t, C.trs, frozen, C.L)
        enc.stdin.write(np.ascontiguousarray(out).tobytes())
        if f and f % (FPS * 5) == 0:
            say("  %d/%d" % (f, n))
    enc.stdin.close()
    enc.wait()
    if enc.returncode != 0:
        die("video kodlanbadı")
    # SFX: hár element kiriwinde, ótiwlerde
    if M.get("sfx", True):
        for e in C.els:
            k = e.get("sfx", E.SFX_OF.get(e["kind"]))
            if k and k != "none":
                events.append((e["s"], k))
                if e["kind"] in ("notif", "list"):
                    items = e.get("items") or [0]
                    for j in range(1, len(items)):
                        events.append((e["s"] + j * e.get("stagger", 0.35 if e["kind"] == "notif" else 0.32), "pop"))
        for tr in C.trs:
            events.append((tr["t"], "whoosh"))
        for z in C.zooms:
            if z.get("mode", "punch") == "punch" and z.get("to", 1.1) >= 1.1:
                events.append((z["s"], "tick"))
    sfx_path = work(name, "sfx.wav")
    sfx.build(events, D, sfx_path)
    out = next_version(path_in(TAYAR), name, ".mp4")
    voice = work(name, "voice.wav") if p["type"] != "motion" else None
    mus = M.get("music") or p.get("music")
    mdb = M.get("music_db", -20 if voice else -12)
    sfx.mix(tmp, out, D, voice=voice, music=mus, sfx=sfx_path if events else None, music_db=mdb,
            duck=M.get("duck", True))
    os.remove(tmp)
    mb = os.path.getsize(out) / 1048576.0
    say("TAYAR: %s (%.1f s, %.1f MB)" % (out, D, mb))
    return out


# ---------------------------------------------------------------- eskiz hám tekseriw
def check(C, p):
    issues = []
    for i, el in enumerate(C.els):
        if el["kind"] in E.FIRST:
            continue
        tm = min(el["s"] + 0.7, (el["s"] + el["e"]) / 2.0)
        raw = base_frame_at(p, tm) if C.video else None
        C.compose(raw, tm)
        box = next((b for j, b in C.ctx.boxes if j == i), None)
        if not box:
            continue
        x0, y0, x1, y1 = box
        lab = "%s «%s» %.1f s" % (el["kind"], (el.get("text") or el.get("word") or el.get("label") or "")[:18], el["s"])
        if not T.frame_box_ok(x0, y0, x1, y1):
            issues.append("%s: qáwipsiz zonadan shıǵıp tur (%d,%d–%d,%d)" % (lab, x0, y0, x1, y1))
        f = C.ctx.face_span(el["s"], el["e"]) if C.video and not C.ctx.covered else None
        if f and el["kind"] != "behind":
            ix = max(0, min(x1, f["x1"]) - max(x0, f["x0"]))
            iy = max(0, min(y1, f["chin"]) - max(y0, f["y0"] - 0.2 * f["h"]))
            if ix * iy > 0.06 * (f["x1"] - f["x0"]) * (f["chin"] - f["y0"]):
                issues.append("%s: júzdi jawıp tur — y ózgertiń yamasa pos: top/chest" % lab)
        if f and el["kind"] == "behind" and y1 > f["y0"] + 0.3 * f["h"]:
            issues.append("%s: sóz kózge shekem túsip tur — qısqaraq sóz yamasa y kishireytiń" % lab)
    if C.caps:
        face_warn = zone_warn = False
        for i, c in enumerate(C.caps.chunks):
            C.ctx.begin(c["s"], None)
            b = C.caps.block(i, C.ctx, False)
            f = C.ctx.face_span(c["s"], c["e"]) if C.video else None
            if f and b["top"] < f["chin"] + 5 and not face_warn:
                issues.append("subtitr %.1f s: iyekke jaqın — captions.y ni úlkeytiń" % c["s"])
                face_warn = True
            if not T.frame_box_ok(b["x0"], b["top"], b["x1"], b["bottom"]) and not zone_warn:
                issues.append("subtitr %.1f s «%s»: qáwipsiz zonadan shıǵıp tur — captions.size kishireytiń"
                              % (c["s"], " ".join(w["w"] for w in c["words"])[:24]))
                zone_warn = True
    return issues


def preview(p, M, times=None):
    C = Composer(p, M)
    D = C.D
    if not times:
        pts = sorted({round(min(e["s"] + 0.6, e["e"] - 0.05), 2) for e in C.els})
        times = pts[:5]
        k = 8 - len(times)
        times += [round(D * (i + 0.5) / k, 2) for i in range(k)]
        times = sorted(set(times))[:8]
    tw, th = 270, 480
    cols = 4
    rows = (len(times) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw + (cols + 1) * 12, rows * (th + 40) + 12), (24, 24, 28))
    d = ImageDraw.Draw(sheet)
    for i, t in enumerate(times):
        raw = base_frame_at(p, t) if C.video else None
        fr = C.compose(raw, t)
        im = Image.fromarray(fr).resize((tw, th), Image.LANCZOS)
        dd = ImageDraw.Draw(im)
        s = tw / float(W)
        dd.rectangle((SAFE_L * s, SAFE_T * s, SAFE_R * s, SAFE_B * s), outline=(0, 255, 170))
        dd.line((BTN_R * s, BTN_Y * s, BTN_R * s, SAFE_B * s), fill=(255, 80, 80))
        x = 12 + (i % cols) * (tw + 12)
        y = 12 + (i // cols) * (th + 40)
        sheet.paste(im, (x, y))
        d.text((x, y + th + 8), "%.2f s" % t, fill=(230, 230, 230), font=T.font("bold", 22))
    out = path_in(ESKIZ, "%s_eskiz.jpg" % p["name"])
    os.makedirs(os.path.dirname(out), exist_ok=True)
    sheet.save(out, quality=88)
    issues = check(C, p)
    say("eskiz: %s" % out)
    say("TEKSERIW: " + ("hámmesi durıs" if not issues else "\n  - " + "\n  - ".join(issues)))
    return out, issues


# ---------------------------------------------------------------- oblojka
def cover(p, M, t, title, word=None, tag=None):
    import cv2
    L = looks.get(M.get("look") or p.get("look") or "navy", M.get("accent"))
    if p["type"] == "motion":
        img = E.Backdrop(L, "look").frame(0.0)
        f = None
    else:
        img = base_frame_at(p, t)
        tr = vision.FaceTrack(work(p["name"], "faces.json"))
        f = tr.at(t)
    frame = img.copy()
    if word:
        bi, pad, it, ib, y = E.behind_fit(L, dict(text=word, size=360), f)
        before = frame.copy()
        T.paste(frame, bi, W / 2 - bi.width / 2, y)
        if f and vision.models_ok():
            m = vision.Seg().mask(img, smooth=False)[:, :, None]
            frame = (frame * (1 - m) + before * m).astype(np.uint8)
    y0 = 1000
    x = np.clip((np.arange(H - y0) / float(H - y0)), 0, 1)
    frame[y0:] = (frame[y0:].astype(np.float32) * (1 - 0.82 * x * x)[:, None, None]).astype(np.uint8)
    parts = E.stars(title)
    normal = " ".join(w for w, a in parts if not a)
    accent = " ".join(w for w, a in parts if a)
    blocks = []
    if normal:
        for ln in T.wrap(normal.split(), 820, lambda s: T.text_w(s, "xbold", 78)):
            blocks.append(T.render(" ".join(ln), "xbold", 78, (255, 255, 255)))
    if accent:
        size = 128
        while T.text_w(T.up(accent), "black", size) > 820 and size > 60:
            size -= 4
        blocks.append(T.render(T.up(accent), "black", size, L["rgb"]["accent"]))
    total = sum(b.height for b in blocks)
    yy = min(SAFE_B, 1660) - total
    if tag:  # teg sarlavhanıń ústinde
        lab = T.render(tag, "bold", 40, E.text_on(L["rgb"]["accent"]))
        pill = T.rounded(lab.width + 48, lab.height + 16, (lab.height + 16) // 2, L["rgb"]["accent"] + (255,))
        pill.alpha_composite(lab, (24, 8))
        T.paste(frame, pill, 96, yy - pill.height - 18)
    for b in blocks:
        hb, pad = T.halo(b, 10, (0, 6), 0.5)
        T.paste(frame, hb, 96 - pad, yy - pad)
        yy += b.height
    out = next_version(path_in(TAYAR), p["name"] + "_oblojka", ".png")
    Image.fromarray(frame).save(out)
    say("oblojka: %s" % out)
    return out
