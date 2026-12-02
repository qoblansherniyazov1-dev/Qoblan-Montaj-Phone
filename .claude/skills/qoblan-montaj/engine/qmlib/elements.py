# -*- coding: utf-8 -*-
"""Kadrǵa sızılatuǵın elementler. Hár funkciya (frame, el, ctx) aladı hám sızǵan qutısın qaytaradı."""
import math
import re

import numpy as np
from PIL import Image, ImageDraw

from . import text as T
from .core import (BTN_R, BTN_Y, FPS, H, SAFE_B, SAFE_L, SAFE_R, SAFE_T, W, back_out, clamp, ease_in_out,
                   ease_out, hex_rgb, luminance)

CAP_Y = 1300


def low(s):
    return s.replace("Í", "ı").lower()


def case(s, mode):
    if mode == "upper":
        return T.up(s)
    if mode == "lower":
        return low(s)
    return s


def col(L, c, default="ink"):
    if isinstance(c, (list, tuple)):
        return tuple(c[:3])
    if isinstance(c, str) and c.startswith("#"):
        return hex_rgb(c)
    return L["rgb"].get(c or default, L["rgb"]["ink"])


def text_on(fill):
    return (17, 17, 17) if luminance(fill) > 0.55 else (255, 255, 255)


def life(t, el, tin=0.22, tout=0.16):
    s, e = el["s"], el["e"]
    if t < s - 1e-6 or t > e + 1e-6:
        return None
    kin = clamp((t - s) / tin, 0, 1)
    kout = clamp((e - t) / tout, 0, 1)
    return kin, kout


def star_runs(s):
    """'*5*-QÁDEM bul' → [('5', akcent, False), ('-QÁDEM', False, True), ('bul', False, False)];
    úshinshisi — aldınǵı bólekke bos orınsız jabısa ma"""
    out, acc = [], False
    for tok in s.split():
        first = True
        for part in re.split(r"(\*)", tok):
            if part == "*":
                acc = not acc
                continue
            if part:
                out.append((part, acc, not first))
                first = False
    return out


def stars(s):
    """'Montaj *10 minutta*' → [(sóz, akcent?)]"""
    return [(w, a) for w, a, _ in star_runs(s)]


def join_runs(imgs, glue, sp):
    """sóz súwretlerin bir qatarǵa (jabısıqlar bos orınsız)"""
    w = sum(i.width for i in imgs) + sum(sp for g in glue[1:] if not g)
    out = Image.new("RGBA", (max(1, w), max(i.height for i in imgs)), (0, 0, 0, 0))
    x = 0
    for k, (im, g) in enumerate(zip(imgs, glue)):
        if k and not g:
            x += sp
        out.alpha_composite(im, (x, 0))
        x += im.width
    return out


# ---------------------------------------------------------------- jaylastırıw
def place_y(ctx, el, h, pref):
    """elementtiń joqarǵı y'i: el['y'] bolsa — sol; bolmasa top (bas tóbesinen joqarı) / chest / center"""
    if el.get("y") is not None:
        return float(el["y"])
    f = ctx.face_span(el["s"], el["e"])
    gap = 34
    if pref == "top":
        if f:
            y = f["top"] - gap - h
            if y >= SAFE_T:
                return y
            pref = "chest"
        else:
            return SAFE_T + 70
    if pref == "chest":
        cap_top = ctx.caption_top(el["s"], el["e"])
        if f:
            y = f["chin"] + gap
            if y + h <= cap_top - 16:
                return y
            return max(SAFE_T, cap_top - 16 - h)
        return min(1040.0, cap_top - 20 - h)
    if pref == "low":
        return ctx.caption_top(el["s"], el["e"]) - 20 - h
    return (H - h) / 2.0 - 60


# ---------------------------------------------------------------- shiyshe hám plashkalar
def glass(frame, x, y, w, h, r=30, tint=(18, 20, 26), strength=0.42, alpha=1.0, light=False):
    import cv2
    x, y, w, h = int(x), int(y), int(w), int(h)
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0 or alpha <= 0.01:
        return
    roi = frame[y0:y1, x0:x1].astype(np.float32)
    bl = cv2.GaussianBlur(roi, (0, 0), 18)
    tint = np.array((250, 250, 252) if light else tint, np.float32)
    g = bl * (1 - strength) + tint * strength
    hl = np.linspace(0.14, 0.0, y1 - y0, dtype=np.float32)[:, None, None]
    g = g * (1 - hl) + 255 * hl
    m = np.asarray(T.rounded(w, h, r, (255, 255, 255)).getchannel("A"), np.float32)[y0 - y:y1 - y, x0 - x:x1 - x] / 255.0
    rim = np.clip(m - cv2.erode(m, np.ones((3, 3), np.uint8)), 0, 1) * 0.45
    a = (m * alpha)[:, :, None]
    out = roi * (1 - a) + g * a
    out = out * (1 - rim[:, :, None] * alpha) + 255 * rim[:, :, None] * alpha
    frame[y0:y1, x0:x1] = np.clip(out, 0, 255).astype(np.uint8)


def plate_img(L, style, w, h, r):
    """solid / dark / grad plashka súwreti (glass — bólek sızıladı)"""
    if style == "dark":
        return T.rounded(w, h, r, L["rgb"]["dark"] + (255,))
    if style == "grad":
        a2 = L["rgb"].get("accent2", L["rgb"]["accent"])
        return T.rounded(w, h, r, L["rgb"]["accent"] + (255,), grad=(a2, L["rgb"]["accent"]),
                         border=(255, 255, 255, 70), border_w=2)
    fill = L["rgb"].get("pill_fill", L["rgb"]["accent"])
    return T.rounded(w, h, r, fill + (255,))


def plate_text_color(L, style):
    if style == "glass":
        return (255, 255, 255)
    if style == "dark":
        return L["rgb"].get("paper", (255, 255, 255))
    if style == "grad":
        return L["rgb"].get("cream", (255, 255, 255))
    return text_on(L["rgb"].get("pill_fill", L["rgb"]["accent"]))


# ---------------------------------------------------------------- hero
def hero_img(L, el, maxw=900):
    hs = L["hero"]
    runs = star_runs(el["text"])
    words = [(w, a) for w, a, _ in runs]
    mode = el.get("case") or hs["case"]
    size = el.get("size") or 210
    cond = el.get("condense", hs["condense"])
    while size > 70:
        w = sum(T.text_w(case(wd, mode), hs["role"], size, -size * 0.02, cond) for wd, _ in words) \
            + T.text_w(" ", hs["role"], size) * cond * sum(1 for _, _, g in runs[1:] if not g)
        if w <= maxw:
            break
        size -= 6
    fill = el.get("fill") or hs["fill"]
    ink, acc = L["rgb"]["ink"], L["rgb"]["accent"]
    a2 = L["rgb"].get("accent2", acc)
    parts = []
    for wd, is_acc in words:
        kw = dict(track=-int(size * 0.02), condense=cond)
        f2 = "accent" if is_acc and fill in ("ink", "fade") else fill
        if f2 == "accent":
            im = T.render(case(wd, mode), hs["role"], size, acc, **kw)
        elif f2 == "fade":
            im = T.render(case(wd, mode), hs["role"], size, ink, grad=(ink + (255,), ink + (40,)), **kw)
        elif f2 in ("grad", "glow"):
            im = T.render(case(wd, mode), hs["role"], size, acc, grad=(a2 + (255,), acc + (255,)), **kw)
        else:
            im = T.render(case(wd, mode), hs["role"], size, ink, **kw)
        parts.append(im)
    sp = int(T.text_w(" ", hs["role"], size) * cond * 0.8)
    img = join_runs(parts, [g for _, _, g in runs], sp)
    if fill == "glow":
        img, _ = T.halo(img, radius=22, offset=(0, 0), opacity=1.0, color=acc, spread=1.6)
    return img, size


def stack_lines(blocks, gap=10):
    """[(img, align)] ústi-astına (ortada)"""
    blocks = [b for b in blocks if b is not None]
    w = max(b.width for b in blocks)
    h = sum(b.height for b in blocks) + gap * (len(blocks) - 1)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    y = 0
    for b in blocks:
        out.alpha_composite(b, ((w - b.width) // 2, y))
        y += b.height + gap
    return out


def small_line(L, s, size=48, serif=None, color=None):
    serif = L.get("serif") if serif is None else serif
    role = "serif" if serif else "medium"
    return T.render(s, role, size if not serif else int(size * 1.25), color or L["rgb"]["ink"])


def draw_hero(frame, el, ctx):
    lf = life(ctx.t, el, 0.18, 0.12)
    if not lf:
        return None
    L = ctx.look
    key = ("hero", id(el))
    if key not in ctx.cache:
        img, size = hero_img(L, el)
        blocks = [small_line(L, el["kicker"], 48, False) if el.get("kicker") else None, img,
                  small_line(L, el["sub"], 52, True, L["rgb"]["accent"]) if el.get("sub") else None]
        comp, pad = stack_lines(blocks, gap=6), 0
        if ctx.video and el.get("fill", L["hero"]["fill"]) != "glow":
            comp, pad = T.halo(comp, radius=14, offset=(0, 8), opacity=0.45)
        ctx.cache[key] = (comp, pad)
    comp, pad = ctx.cache[key]
    kin, kout = lf
    k = ease_out(kin)
    sc = 1.08 - 0.08 * k
    im = T.blurred(T.scaled(comp, sc), 8 * (1 - k) + 6 * (1 - kout))
    y = place_y(ctx, el, comp.height, el.get("pos", "top" if ctx.has_face else "center"))
    x = W / 2 - im.width / 2
    yy = y + (comp.height - im.height) / 2
    T.paste(frame, im, x, yy, min(k * 1.4, 1) * kout)
    p_ = pad * sc
    return (x + p_, yy + p_, x + im.width - p_, yy + im.height - p_)


# ---------------------------------------------------------------- bas artındaǵı sóz
def behind_img(L, el, size=None):
    """(súwret, kóleńke shegarası, hárip joqarı y, hárip tómen y, ólshem) — y súwret ishinde"""
    style = el.get("style") or L["behind"]
    word = T.up(el["text"])
    cond = el.get("condense", 0.74 if L["key"] in ("rose",) else 0.9)
    role = "black"
    size = size or el.get("size") or 380
    while size > 110 and T.text_w(word, role, size, -size * 0.03, cond) > 880:
        size -= 6
    ink, acc = L["rgb"]["ink"], L["rgb"]["accent"]
    kw = dict(track=-int(size * 0.03), condense=cond)
    if style == "fade":
        im = T.render(word, role, size, ink, grad=(ink + (255,), ink + (20,)), **kw)
    elif style == "accent":
        im = T.render(word, role, size, acc, **kw)
    elif style == "glow":
        a2 = L["rgb"].get("accent2", acc)
        im = T.render(word, role, size, acc, grad=(a2 + (255,), acc + (255,)), **kw)
    elif style == "chrome":
        im = T.render(word, role, size, ink, grad=((255, 255, 255, 255), (176, 180, 190, 255)), **kw)
    else:
        im = T.render(word, role, size, ink, **kw)
    bb = T.render(word, role, size, (255, 255, 255), **kw).getchannel("A").getbbox() or (0, 0, im.width, im.height)
    extra = 0
    if style == "glow":
        im, extra = T.halo(im, radius=26, offset=(0, 0), opacity=1.0, color=acc, spread=1.5)
    im, pad = T.halo(im, radius=20, offset=(0, 10), opacity=0.35)
    pad += extra
    return im, pad, pad + bb[1], pad + bb[3], size


def behind_fit(L, el, f):
    """bas artındaǵı sóz: ólshem bastıń ústindegi orınǵa qarap; hárip biyikliginiń ~45%-i bas artında.
    Qaytaradı: (súwret, pad, hárip joqarı, hárip tómen, súwrettiń y'i)"""
    im, pad, it, ib, size = behind_img(L, el)
    if el.get("y") is not None:
        return im, pad, it, ib, float(el["y"]) - it
    if not f:
        return im, pad, it, ib, SAFE_T + 20 - it
    ih = ib - it
    room = f["top"] - SAFE_T
    if room > 40 and 0.55 * ih > room:
        size2 = max(110, int(size * room / (0.55 * ih)))
        im, pad, it, ib, size = behind_img(L, el, size2)
        ih = ib - it
    y = f["top"] + 0.48 * ih - ib
    return im, pad, it, ib, max(y, SAFE_T - it)


def draw_behind(frame, el, ctx):
    lf = life(ctx.t, el, 0.3, 0.2)
    if not lf:
        return None
    key = ("behind", id(el))
    if key not in ctx.cache:
        ctx.cache[key] = behind_fit(ctx.look, el, ctx.face_span(el["s"], el["e"]))
    im, pad, it, ib, y0 = ctx.cache[key]
    kin, kout = lf
    k = ease_out(kin)
    y = y0 + (1 - k) * 60
    x = W / 2 - im.width / 2
    a = min(1, k * 1.5) * ease_out(kout)
    mask = ctx.person_mask() if ctx.has_face else None
    if mask is None:
        T.paste(frame, im, x, y, a)
    else:
        xa, ya = max(0, int(x)), max(0, int(y))
        xb, yb = min(W, int(x) + im.width), min(H, int(y) + im.height)
        before = frame[ya:yb, xa:xb].copy()
        T.paste(frame, im, x, y, a)
        m = mask[ya:yb, xa:xb][:, :, None]
        frame[ya:yb, xa:xb] = (frame[ya:yb, xa:xb] * (1 - m) + before * m).astype(np.uint8)
    return (x + pad, y + it, x + im.width - pad, y + ib)


# ---------------------------------------------------------------- pill hám plashka
def _pill_core(L, s, style, size, padx, pady, maxw, lines_max=1):
    color = plate_text_color(L, style)
    words = s.split()
    lines = T.wrap(words, maxw - 2 * padx, lambda x: T.text_w(x, "xbold", size)) if lines_max > 1 else [words]
    imgs = [T.render(" ".join(l), "xbold", size, color) for l in lines]
    tw = max(i.width for i in imgs)
    th = sum(i.height for i in imgs) - 8 * (len(imgs) - 1)
    return imgs, tw + 2 * padx, th + 2 * pady


def draw_pill(frame, el, ctx, plate=False):
    lf = life(ctx.t, el, 0.24, 0.16)
    if not lf:
        return None
    L = ctx.look
    style = el.get("style") or (L["plate"] if plate else L["pill"])
    size = el.get("size") or (50 if plate else 56)
    txt = el["text"] if plate or el.get("case") == "asis" else T.up(el["text"])
    key = ("pill", id(el))
    if key not in ctx.cache:
        imgs, w, h = _pill_core(L, txt, style, size, 40 if plate else 34, 22 if plate else 16,
                                860 if plate else 900, 2 if plate else 1)
        ctx.cache[key] = (imgs, w, h)
    imgs, w, h = ctx.cache[key]
    r = 30 if plate else h // 2
    kin, kout = lf
    k = ease_out(kin)
    y = place_y(ctx, el, h, el.get("pos", "top" if plate else "chest"))
    x = W / 2 - w / 2 if el.get("x") is None else float(el["x"])
    if not plate and x + w > BTN_R and y + h > BTN_Y:
        x = BTN_R - w
    a = kout
    if plate:  # plashka astınan kóteriledi
        y += (1 - k) * 22
        a *= k
        ww = w
    else:  # pill shepten wipe
        ww = max(2, int(w * k))
    if style == "glass":
        glass(frame, x, y, ww, h, r, alpha=a)
    else:
        pim = plate_img(L, style, w, h, r)
        if ww < w:
            pim = pim.crop((0, 0, ww, h))
        sh, pad = T.halo(pim, radius=12, offset=(6, 10), opacity=0.35)
        T.paste(frame, sh, x - pad, y - pad, a)
    ta = a * clamp((k - 0.25) / 0.6, 0, 1) if not plate else a
    yy = y + (h - (sum(i.height for i in imgs) - 8 * (len(imgs) - 1))) / 2
    for im in imgs:
        T.paste(frame, im, x + (w - im.width) / 2 + (1 - k) * -20 * (not plate), yy, ta)
        yy += im.height - 8
    return (x, y, x + w, y + h)


# ---------------------------------------------------------------- media (kartochka, b-roll)
class Media:
    """foto yamasa videodan kadr alıw (video izbe-iz oqıladı)"""

    def __init__(self, path):
        import cv2
        self.cv2 = cv2
        self.path = path
        self.img = None
        self.cap = None
        self.pos = -1
        low_ = path.lower()
        if low_.endswith((".jpg", ".jpeg", ".png", ".webp", ".bmp")):
            self.img = np.asarray(Image.open(path).convert("RGB"))
        else:
            self.cap = cv2.VideoCapture(path)
            self.fps = self.cap.get(cv2.CAP_PROP_FPS) or 30
            self.last = None

    def frame(self, t):
        if self.img is not None:
            return self.img
        want = max(0, int(t * self.fps))
        if want < self.pos or want > self.pos + 90:
            self.cap.set(self.cv2.CAP_PROP_POS_FRAMES, want)
            self.pos = want - 1
        while self.pos < want:
            ok, fr = self.cap.read()
            if not ok:
                break
            self.pos += 1
            self.last = self.cv2.cvtColor(fr, self.cv2.COLOR_BGR2RGB)
        return self.last if self.last is not None else np.zeros((H, W, 3), np.uint8)


def cover(img, w, h, fx=0.5, fy=0.5, z=1.0):
    import cv2
    ih, iw = img.shape[:2]
    k = max(w / float(iw), h / float(ih)) * z
    sw, sh = max(w, int(iw * k + 0.5)), max(h, int(ih * k + 0.5))
    big = cv2.resize(img, (sw, sh), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_LINEAR)
    x = int(clamp(fx * sw - w / 2, 0, sw - w))
    y = int(clamp(fy * sh - h / 2, 0, sh - h))
    return big[y:y + h, x:x + w]


def grade(img, mode, L):
    if not mode:
        return img
    g = np.dot(img[..., :3].astype(np.float32), [0.299, 0.587, 0.114])
    if mode == "bw":
        return np.repeat(g[:, :, None], 3, axis=2).astype(np.uint8)
    if mode == "duo":
        dark = np.array(L["rgb"]["dark"], np.float32)
        light = np.array(L["rgb"].get("paper", (255, 255, 255)), np.float32)
        k = (g / 255.0)[:, :, None]
        return (dark * (1 - k) + light * k).astype(np.uint8)
    return img


def draw_card(frame, el, ctx):
    lf = life(ctx.t, el, 0.38, 0.22)
    if not lf:
        return None
    L = ctx.look
    m = ctx.media(el["media"])
    src = m.frame(ctx.t - el["s"] + el.get("media_in", 0.0))
    w = int(el.get("w") or 640)
    h = int(el.get("h") or (round(w * src.shape[0] / float(src.shape[1])) if el.get("keep_ratio") else w * 0.66))
    h = min(h, 760)
    pic = grade(cover(src, w, h, z=1.04 - 0.04 * clamp((ctx.t - el["s"]) / max(0.5, el["e"] - el["s"]), 0, 1)),
                el.get("grade"), L)
    card = Image.fromarray(pic).convert("RGBA")
    r = el.get("radius", 36)
    mk = T.rounded(w, h, r, (255, 255, 255)).getchannel("A")
    card.putalpha(mk)
    bc = col(L, el.get("border", "paper" if L.get("paper") else "ink"))
    card.alpha_composite(T.rounded(w, h, r, (0, 0, 0, 0), border=bc + (235,), border_w=5))
    if el.get("label"):
        lab = T.render(el["label"], "bold", 34, (255, 255, 255))
        pill = T.rounded(lab.width + 36, lab.height + 10, (lab.height + 10) // 2, (0, 0, 0, 150))
        pill.alpha_composite(lab, (18, 5))
        card.alpha_composite(pill, (22, h - pill.height - 22))
    rot = el.get("rotate", 0)
    if rot:
        card = card.rotate(rot, resample=Image.BICUBIC, expand=True)
    sh, pad = T.halo(card, radius=22, offset=(0, 16), opacity=0.5)
    kin, kout = lf
    k = back_out(kin, 1.3)
    sc = (0.82 + 0.18 * k) * (0.92 + 0.08 * kout)
    im = T.scaled(sh, sc)
    y = place_y(ctx, el, card.height, el.get("pos", "top" if ctx.has_face else "center"))
    y += (1 - ease_out(kin)) * 90
    x = W / 2 - im.width / 2 if el.get("x") is None else float(el["x"]) - pad * sc
    yy = y - pad * sc + (card.height - card.height * sc) / 2
    T.paste(frame, im, x, yy, clamp(kin * 2, 0, 1) * ease_out(kout))
    return (x + pad * sc, yy + pad * sc, x + im.width - pad * sc, yy + im.height - pad * sc)


def draw_broll(frame, el, ctx):
    """tolıq ekran video/foto (spiker kórinbeydi), aste push"""
    if not (el["s"] <= ctx.t <= el["e"]):
        return None
    m = ctx.media(el["media"])
    src = m.frame(ctx.t - el["s"] + el.get("media_in", 0.0))
    k = clamp((ctx.t - el["s"]) / max(0.5, el["e"] - el["s"]), 0, 1)
    z = 1.08 - 0.08 * k if el.get("push", True) else 1.0
    pic = cover(src, W, H, el.get("fx", 0.5), el.get("fy", 0.45), z)
    frame[:] = grade(pic, el.get("grade"), ctx.look)
    ctx.covered = True
    ctx.cover_light = False
    return (0, 0, W, H)


# ---------------------------------------------------------------- fon sahnası
class Backdrop:
    def __init__(self, L, kind="look"):
        import cv2
        self.cv2 = cv2
        self.L = L
        r = L["rgb"]
        if kind == "paper":
            top = bot = r.get("paper", (255, 255, 255))
            bot = tuple(int(c * 0.94) for c in bot)
        elif kind == "white":
            top, bot = (255, 255, 255), (244, 239, 233)
        elif kind == "dark":
            top, bot = r["dark"], tuple(int(c * 0.6) for c in r["dark"])
        elif kind == "accent":
            top, bot = r.get("accent2", r["accent"]), r["accent"]
        else:
            top, bot = r["bg"]
        k = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
        g = np.array(top, np.float32) * (1 - k) + np.array(bot, np.float32) * k
        self.base = np.repeat(g, W, axis=1)
        self.light = luminance(top) > 0.45
        if L.get("circles") and kind == "look":
            img = Image.new("L", (W, H), 0)
            d = ImageDraw.Draw(img)
            for rr in (380, 620, 860, 1100):
                d.ellipse((W * 0.62 - rr, H * 0.3 - rr, W * 0.62 + rr, H * 0.3 + rr), outline=255, width=2)
            c = np.asarray(img, np.float32)[:, :, None] / 255.0 * 0.18
            self.base = self.base * (1 - c) + np.array((90, 70, 50), np.float32) * c
        rng = np.random.default_rng(3)
        self.grain = [rng.normal(0, 255 * L.get("grain", 0.02), (H // 2, W // 2)).astype(np.float32) for _ in range(4)]
        self.blobs = L.get("blobs") and kind == "look"
        self.particles = L.get("particles") and kind == "look"
        self.pts = rng.random((9, 3))

    def frame(self, t):
        out = self.base.copy()
        if self.blobs:
            a = self.L["rgb"]["accent"]
            sw, sh = 135, 240
            yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32)
            f = np.zeros((sh, sw), np.float32)
            for i, (px, py, sp) in enumerate(((0.3, 0.3, 0.13), (0.75, 0.62, 0.09), (0.45, 0.85, 0.11))):
                cx = (px + 0.12 * math.sin(t * sp * 6 + i)) * sw
                cy = (py + 0.08 * math.cos(t * sp * 5 + i * 2)) * sh
                f += np.exp(-(((xx - cx) / (sw * 0.32)) ** 2 + ((yy - cy) / (sh * 0.2)) ** 2))
            f = self.cv2.resize(np.clip(f * 0.55, 0, 1), (W, H))[:, :, None]
            out = out * (1 - f) + np.array(a, np.float32) * f
        if self.particles:
            for px, py, ph in self.pts:
                x = int((px * W + 25 * math.sin(t * 0.7 + ph * 6)) % W)
                y = int((py * H - t * 22 * (0.5 + ph)) % H)
                self.cv2.circle(out, (x, y), int(3 + ph * 4), tuple(float(c) for c in self.L["rgb"]["accent"]), -1,
                                self.cv2.LINE_AA)
        gn = self.grain[int(t * 12) % len(self.grain)]
        out += self.cv2.resize(gn, (W, H), interpolation=self.cv2.INTER_NEAREST)[:, :, None]
        return np.clip(out, 0, 255).astype(np.uint8)


def draw_scene(frame, el, ctx):
    if not (el["s"] <= ctx.t <= el["e"]):
        return None
    bd = ctx.backdrop(el.get("bg", "look"))
    frame[:] = bd.frame(ctx.t)
    ctx.covered = True
    ctx.cover_light = bd.light
    return (0, 0, W, H)


# ---------------------------------------------------------------- xabarlama, sanaǵısh, dizim
def notif_img(L, item, dark=False):
    w, h = 860, 150
    bg = (34, 36, 42, 236) if dark else (250, 250, 252, 238)
    card = T.rounded(w, h, 36, bg)
    ic = T.rounded(84, 84, 22, L["rgb"]["accent"] + (255,))
    letter = T.render((item.get("icon") or item.get("app") or "•")[:2], "black", 44, text_on(L["rgb"]["accent"]))
    ic.alpha_composite(letter, ((84 - letter.width) // 2, (84 - letter.height) // 2))
    card.alpha_composite(ic, (28, (h - 84) // 2))
    fg = (240, 240, 245) if dark else (20, 20, 24)
    sub = (170, 170, 180) if dark else (95, 95, 105)
    tl = T.render(item.get("title", ""), "bold", 38, fg)
    card.alpha_composite(tl, (134, 24))
    body = item.get("body", "")
    if body:
        bl = T.render(body if T.text_w(body, "medium", 33) < 660 else body[:44] + "…", "medium", 33, sub)
        card.alpha_composite(bl, (134, 74))
    now = T.render(item.get("time", "házir"), "medium", 28, sub)
    card.alpha_composite(now, (w - now.width - 30, 28))
    sh, pad = T.halo(card, radius=18, offset=(0, 12), opacity=0.35)
    return sh, pad


def draw_notif(frame, el, ctx):
    if not (el["s"] <= ctx.t <= el["e"]):
        return None
    items = el.get("items") or [dict(title=el.get("title", ""), body=el.get("body", ""), icon=el.get("icon"),
                                     app=el.get("app"), time=el.get("time"))]
    key = ("notif", id(el))
    if key not in ctx.cache:
        ctx.cache[key] = [notif_img(ctx.look, it, el.get("dark", False)) for it in items]
    y0 = place_y(ctx, el, 150 + 168 * (len(items) - 1), el.get("pos", "top" if ctx.has_face else "center"))
    box = None
    for i, (im, pad) in enumerate(ctx.cache[key]):
        st = el["s"] + i * el.get("stagger", 0.35)
        if ctx.t < st:
            continue
        k = back_out(clamp((ctx.t - st) / 0.32, 0, 1), 1.2)
        kout = clamp((el["e"] - ctx.t) / 0.18, 0, 1)
        y = y0 + i * 168 - (1 - k) * 60
        T.paste(frame, im, W / 2 - im.width / 2, y - pad, clamp(k * 1.6, 0, 1) * kout)
        box = (W / 2 - 430, y0, W / 2 + 430, y + 150)
    return box


def fmt_num(v, dec=0):
    s = ("%." + str(dec) + "f") % v
    ip, _, fp = s.partition(".")
    neg = ip.startswith("-")
    ip = ip.lstrip("-")
    groups = []
    while len(ip) > 3:
        groups.insert(0, ip[-3:])
        ip = ip[:-3]
    groups.insert(0, ip)
    out = " ".join(groups) + ("," + fp if fp else "")
    return ("-" if neg else "") + out


def draw_counter(frame, el, ctx):
    lf = life(ctx.t, el, 0.25, 0.18)
    if not lf:
        return None
    L = ctx.look
    a, b = float(el.get("from", 0)), float(el["to"])
    dur = min(1.3, max(0.4, el["e"] - el["s"] - 0.5))
    k = ease_out(clamp((ctx.t - el["s"] - 0.1) / dur, 0, 1))
    dec = int(el.get("decimals", 0))
    s = el.get("prefix", "") + fmt_num(a + (b - a) * k, dec) + el.get("suffix", "")
    panel = el.get("panel", True)
    numc = L["rgb"]["accent"]
    final = el.get("prefix", "") + fmt_num(b, dec) + el.get("suffix", "")
    size = 190
    while T.text_w(final, "black", size, -6) > 700 and size > 80:
        size -= 6
    num = T.render(s, "black", size, numc, track=-6)
    lab = T.render(el["label"], "medium", 44, (90, 90, 100) if panel else L["rgb"]["ink"]) if el.get("label") else None
    pw = max(560, int(T.text_w(final, "black", size, -6)) + 120, (lab.width + 120) if lab else 0)
    ph = num.height + (lab.height + 10 if lab else 0) + 70
    kin, kout = lf
    kk = back_out(kin, 1.4)
    y = place_y(ctx, el, ph, el.get("pos", "top" if ctx.has_face else "center"))
    x = W / 2 - pw / 2
    if panel:
        card = T.rounded(pw, ph, 44, L["rgb"].get("paper", (255, 255, 255)) + (250,))
        sh, pad = T.halo(card, radius=24, offset=(0, 16), opacity=0.4)
        im = T.scaled(sh, 0.85 + 0.15 * kk)
        T.paste(frame, im, W / 2 - im.width / 2, y - pad + (ph - ph * (0.85 + 0.15 * kk)) / 2, clamp(kin * 2, 0, 1) * kout)
    nb = T.blurred(num, 5 * (1 - k)) if k < 1 else num
    T.paste(frame, nb, W / 2 - num.width / 2, y + 30, clamp(kin * 2, 0, 1) * kout)
    if lab:
        T.paste(frame, lab, W / 2 - lab.width / 2, y + 30 + num.height, clamp((kin - 0.3) * 2, 0, 1) * kout)
    return (x, y, x + pw, y + ph)


def tick_icon(L, d=72):
    s = 3
    img = Image.new("RGBA", (d * s, d * s), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    dr.ellipse((0, 0, d * s - 1, d * s - 1), fill=L["rgb"]["accent"] + (255,))
    c = text_on(L["rgb"]["accent"]) + (255,)
    dr.line([(d * s * 0.28, d * s * 0.52), (d * s * 0.44, d * s * 0.67), (d * s * 0.73, d * s * 0.36)],
            fill=c, width=int(d * s * 0.11), joint="curve")
    return img.resize((d, d), Image.LANCZOS)


def draw_list(frame, el, ctx):
    if not (el["s"] <= ctx.t <= el["e"]):
        return None
    L = ctx.look
    items = el["items"]
    light = ctx.cover_light or (not ctx.video and L["light_bg"])
    color = L["rgb"]["dark"] if light else (255, 255, 255)
    rows = [T.render(it, "bold", el.get("size", 56), color) for it in items]
    tick = tick_icon(L)
    rh = 112
    total = rh * len(items)
    y0 = place_y(ctx, el, total, el.get("pos", "center"))
    wmax = max(r.width for r in rows) + 100
    x0 = W / 2 - wmax / 2
    kout = clamp((el["e"] - ctx.t) / 0.18, 0, 1)
    for i, row in enumerate(rows):
        st = el["s"] + i * el.get("stagger", 0.32)
        if ctx.t < st:
            continue
        k = clamp((ctx.t - st) / 0.28, 0, 1)
        y = y0 + i * rh
        tk = T.scaled(tick, back_out(k, 2.0) if k < 1 else 1)
        T.paste(frame, tk, x0 + 36 - tk.width / 2, y + 36 - tk.height / 2, kout)
        r = row if not ctx.video or light else T.halo(row, 8, (0, 4), 0.5)[0]
        T.paste(frame, r, x0 + 100 + (1 - ease_out(k)) * 30, y + 36 - r.height / 2, ease_out(k) * kout)
    return (x0, y0, x0 + wmax, y0 + total)


# ---------------------------------------------------------------- sarlavha, citata, jazıw, CTA
def rich_line(L, s, role, size, base, acc, cond=1.0, mode="asis"):
    runs = star_runs(s)
    parts = [T.render(case(w, mode), role, size, acc if a else base, condense=cond) for w, a, _ in runs]
    if not parts:
        return None
    return join_runs(parts, [g for _, _, g in runs], int(T.text_w(" ", role, size) * cond))


def draw_title(frame, el, ctx):
    if not (el["s"] <= ctx.t <= el["e"]):
        return None
    L = ctx.look
    light = ctx.cover_light or (not ctx.video and L["light_bg"])
    ink = L["rgb"]["ink"] if (light == L["light_bg"]) else ((17, 17, 17) if light else (255, 255, 255))
    acc = L["rgb"]["accent"]
    key = ("title", id(el), light)
    if key not in ctx.cache:
        blocks = []
        if el.get("kicker"):
            blocks.append(("k", rich_line(L, el["kicker"], "serif" if L.get("serif") else "medium",
                                          66 if L.get("serif") else 52, ink, acc)))
        hs = L["hero"]
        for line in re.split(r"\s*\|\s*|\n", el.get("text", "")):
            if not line.strip():
                continue
            size = el.get("size") or 150
            while size > 60:
                im = rich_line(L, line, hs["role"], size, ink, acc, hs["condense"], el.get("case") or hs["case"])
                if im.width <= 900:
                    break
                size -= 6
            blocks.append(("h", im))
        if el.get("sub"):
            blocks.append(("s", rich_line(L, el["sub"], "serif" if L.get("serif") else "medium", 60, acc, acc)))
        ctx.cache[key] = blocks
    blocks = ctx.cache[key]
    total = sum(b.height for _, b in blocks) + 10 * (len(blocks) - 1)
    y = place_y(ctx, el, total, el.get("pos", "top" if ctx.has_face and not ctx.covered else "center"))
    kout = clamp((el["e"] - ctx.t) / 0.15, 0, 1)
    box = None
    for i, (_, b) in enumerate(blocks):
        st = el["s"] + i * 0.14
        if ctx.t >= st:
            k = ease_out(clamp((ctx.t - st) / 0.22, 0, 1))
            im = T.blurred(b, 8 * (1 - k))
            if ctx.video and not ctx.covered:
                im = T.halo(im, 12, (0, 6), 0.45)[0]
            T.paste(frame, im, W / 2 - im.width / 2, y + (1 - k) * 34, k * kout)
        y += b.height + 10
        box = (W / 2 - 450, y - total, W / 2 + 450, y)
    return box


def draw_quote(frame, el, ctx):
    if not (el["s"] <= ctx.t <= el["e"]):
        return None
    L = ctx.look
    light = ctx.cover_light or (not ctx.video and L["light_bg"])
    ink = (20, 20, 24) if light else (255, 255, 255)
    acc = L["rgb"]["accent"]
    words = stars(el["text"])
    size = el.get("size", 64)
    lines = T.wrap([w for w, _ in words], 820, lambda s: T.text_w(s, "serif", size))
    q = T.render("“", "serif", 260, acc)
    lh = int(size * 1.35)
    total = q.height * 0.55 + lh * len(lines)
    y = place_y(ctx, el, total, el.get("pos", "center"))
    kout = clamp((el["e"] - ctx.t) / 0.18, 0, 1)
    T.paste(frame, q, W / 2 - q.width / 2, y - q.height * 0.25, kout * clamp((ctx.t - el["s"]) / 0.2, 0, 1))
    per = max(0.06, min(0.18, (el["e"] - el["s"] - 0.8) / max(1, len(words))))
    yy, n = y + q.height * 0.55, 0
    for line in lines:
        imgs = []
        for w in line:
            acc_w = words[n][1]
            imgs.append((T.render(w, "serif", size, (255, 255, 255) if acc_w and not light else ink), acc_w,
                         el["s"] + 0.25 + n * per))
            n += 1
        sp = T.text_w(" ", "serif", size)
        lw = sum(i.width for i, _, _ in imgs) + sp * (len(imgs) - 1)
        x = W / 2 - lw / 2
        for im, acc_w, st in imgs:
            if ctx.t >= st:
                k = clamp((ctx.t - st) / 0.12, 0, 1)
                if acc_w:
                    bar = T.rounded(im.width + 16, int(size * 1.05), 8, (acc if light else (17, 17, 17)) + (255,))
                    bw = max(2, int(bar.width * ease_out(k)))
                    T.paste(frame, bar.crop((0, 0, bw, bar.height)), x - 8, yy + size * 0.1, kout)
                T.paste(frame, im, x, yy, k * kout)
            x += im.width + sp
        yy += lh
    return (W / 2 - 430, y, W / 2 + 430, yy)


def draw_label(frame, el, ctx):
    lf = life(ctx.t, el, 0.18, 0.12)
    if not lf:
        return None
    L = ctx.look
    role = el.get("role", "bold")
    im = T.render(el["text"] if el.get("case") != "upper" else T.up(el["text"]), role, el.get("size", 52),
                  col(L, el.get("color", "ink")))
    if ctx.video and not ctx.covered:
        im = T.halo(im, 10, (0, 5), 0.5)[0]
    kin, kout = lf
    k = ease_out(kin)
    y = place_y(ctx, el, im.height, el.get("pos", "chest"))
    align = el.get("align", "center")
    x = float(el["x"]) if el.get("x") is not None else (W / 2 - im.width / 2 if align == "center" else SAFE_L + 10)
    T.paste(frame, T.blurred(im, 6 * (1 - k)), x, y + (1 - k) * 18, k * kout)
    return (x, y, x + im.width, y + im.height)


def draw_cta(frame, el, ctx):
    lf = life(ctx.t, el, 0.3, 0.2)
    if not lf:
        return None
    L = ctx.look
    kw = T.up(el.get("word", "MONTAJ"))
    line = el.get("line", "Kommentariyaǵa jazıń")
    kin, kout = lf
    k = back_out(kin, 1.3)
    light = ctx.cover_light or (not ctx.video and L["light_bg"])
    head = T.render(line, "serif" if L.get("serif") else "bold", 58 if L.get("serif") else 50,
                    (20, 20, 24) if light else (255, 255, 255))
    if not light:
        head = T.halo(head, 10, (0, 5), 0.5)[0]
    fw, fh = 820, 124
    y = place_y(ctx, el, head.height + 24 + fh, el.get("pos", "chest" if ctx.has_face and not ctx.covered else "center"))
    T.paste(frame, head, W / 2 - head.width / 2, y, clamp(kin * 2, 0, 1) * kout)
    field = T.rounded(fw, fh, fh // 2, (255, 255, 255, 242))
    av = T.rounded(76, 76, 38, L["rgb"]["accent"] + (255,))
    field.alpha_composite(av, (24, (fh - 76) // 2))
    ttime = clamp((ctx.t - el["s"] - 0.35) / max(0.3, 0.07 * len(kw)), 0, 1)
    typed = kw[:int(round(ttime * len(kw)))]
    caret = "|" if int(ctx.t * 4) % 2 == 0 and ttime < 1 else ""
    tx = T.render(("«%s»" % typed if typed else "") + caret, "black", 54, (20, 20, 24))
    field.alpha_composite(tx, (122, (fh - tx.height) // 2))
    send = T.rounded(70, 70, 35, (L["rgb"]["accent"] if ttime >= 1 else (200, 200, 205)) + (255,))
    ImageDraw.Draw(send).polygon([(25, 20), (52, 35), (25, 50)], fill=text_on(L["rgb"]["accent"]) + (255,))
    field.alpha_composite(send, (fw - 70 - 26, (fh - 70) // 2))
    sh, pad = T.halo(field, radius=18, offset=(0, 12), opacity=0.4)
    im = T.scaled(sh, 0.8 + 0.2 * k)
    T.paste(frame, im, W / 2 - im.width / 2, y + head.height + 24 - pad * (0.8 + 0.2 * k), clamp(kin * 2, 0, 1) * kout)
    return (W / 2 - fw / 2, y, W / 2 + fw / 2, y + head.height + 24 + fh)


DRAW = {"hero": draw_hero, "behind": draw_behind, "pill": draw_pill,
        "plate": lambda f, e, c: draw_pill(f, e, c, plate=True), "card": draw_card, "broll": draw_broll,
        "scene": draw_scene, "notif": draw_notif, "counter": draw_counter, "list": draw_list,
        "title": draw_title, "quote": draw_quote, "label": draw_label, "cta": draw_cta}
FIRST = ("scene", "broll")  # hámmesinen aldın (fondı jabadı)
SFX_OF = {"hero": "impact", "behind": "whoosh", "pill": "pop", "plate": "pop", "card": "pop", "broll": "whoosh",
          "scene": "whoosh", "notif": "pop", "counter": "tick", "list": "pop", "title": "whoosh", "quote": "type",
          "label": "tick", "cta": "type"}


# ---------------------------------------------------------------- subtitrler
class Captions:
    def __init__(self, cfg, L):
        self.cfg = cfg or {}
        self.L = L
        self.style = self.cfg.get("style") or L["caption"]
        self.chunks = self.cfg.get("chunks", [])
        self.layout = {}
        self.light_of = {}  # bólim → jaqtı fon ba (video ózi aq/krem bolsa tekst qara)

    def _word_img(self, w, size, color, role, light, cas):
        """(súwret, kóleńke shegarası) — shegara aralıqtı ólshewde esapqa alınbaydı"""
        im = T.render(case(w, cas), role, size, color)
        if light:
            return im, 0
        return T.halo(im, radius=7, offset=(0, 4), opacity=0.62)

    def block(self, i, ctx, light):
        key = (i, light)
        if key in self.layout:
            return self.layout[key]
        c = self.chunks[i]
        L = self.L
        st = self.style
        cas = self.cfg.get("case") or L["cap_case"]
        size = int(self.cfg.get("size") or {"pop": 64, "clean": 60, "karaoke": 58, "stack": 50}[st])
        ink = (20, 20, 24) if light else (255, 255, 255)
        acc = L["rgb"]["accent"]
        if light and luminance(acc) > 0.6:
            acc = L["rgb"]["dark"]
        f = ctx.face_span(c["s"], c["e"]) if ctx.has_face else None
        y_c = float(self.cfg.get("y") or CAP_Y)
        for _try in range(8):
            items = []
            if st == "stack":
                small = [w for w in c["words"] if not w.get("a")]
                big = [w for w in c["words"] if w.get("a")] or ([small.pop()] if small else [])
                maxw = 680 if y_c + size > BTN_Y else 860
                bs = int(size * 2.0)
                big_txt = " ".join(T.up(w["w"]) for w in big)
                while bs > size and T.text_w(big_txt, "black", bs) > maxw:
                    bs -= 4
                ss_ = size
                while ss_ > 30 and T.text_w(" ".join(case(w["w"], "lower") for w in small), "bold", ss_) > maxw:
                    ss_ -= 2
                rows = [[(w, ss_, "bold", ink, "lower") for w in small],
                        [(w, bs, "black", acc if w.get("a") else ink, "upper") for w in big]]
                rows = [r for r in rows if r]
            else:
                wd = [(w, int(size * (1.12 if w.get("a") and st == "pop" else 1)), "xbold",
                       acc if w.get("a") and st in ("pop", "clean") else ink, cas) for w in c["words"]]
                maxw = 680 if y_c + size > BTN_Y else 860
                meas = {id(x[0]): T.text_w(case(x[0]["w"], x[4]), x[2], x[1]) for x in wd}
                # sózlerdi qatarlarǵa bóliw (ólshew sóz boyınsha)
                words_txt = [str(k) for k in range(len(wd))]
                sp = T.text_w(" ", "xbold", size)
                lines = T.wrap(words_txt, maxw, lambda s_: sum(meas[id(wd[int(k)][0])] for k in s_.split()) + sp * (len(s_.split()) - 1))
                rows = [[wd[int(k)] for k in ln] for ln in lines]
                widest = max(sum(meas[id(x[0])] for x in r) + sp * (len(r) - 1) for r in rows)
                if (widest > maxw or len(rows) > 2) and size > 36:  # uzın sóz sıymasa — qarip kishireyedi
                    size = max(36, int(size * min(maxw / widest, 0.9 if len(rows) > 2 else 1.0)))
                    continue
            lh = [max(int(x[1] * 1.16) for x in r) for r in rows]
            bh = sum(lh)
            top = y_c - bh / 2
            if f and top < f["chin"] + 24:
                top = f["chin"] + 24
            if top + bh > SAFE_B:
                top = SAFE_B - bh
            if f and top < f["chin"] + 10 and size > 40:
                size = int(size * 0.88)
                continue
            break
        y = top
        for r, h_ in zip(rows, lh):
            imgs = [(x[0],) + self._word_img(x[0]["w"], x[1], x[3], x[2], light, x[4]) for x in r]
            sp = T.text_w(" ", r[0][2], r[0][1]) * 0.9
            # súwrettiń ishki 4 px shetin hám kóleńke shegarasın esaplamay — tek hárip keńligi
            lw = sum(im.width - 2 * pd - 8 for _, im, pd in imgs) + sp * (len(imgs) - 1)
            x = W / 2 - lw / 2
            for w, im, pd in imgs:
                items.append(dict(w=w, img=im, x=x - pd - 4, y=y + (h_ - im.height) / 2 + (pd > 0) * 4, pad=pd + 4))
                x += im.width - 2 * pd - 8 + sp
            y += h_
        xs = [(it["x"] + it["pad"], it["x"] + it["img"].width - it["pad"]) for it in items] or [(W / 2, W / 2)]
        res = dict(items=items, top=top, bottom=top + bh, x0=min(a for a, _ in xs), x1=max(b for _, b in xs))
        self.layout[key] = res
        return res

    def top_at(self, t0, t1, ctx):
        tops = [self.block(i, ctx, False)["top"] for i, c in enumerate(self.chunks) if c["e"] > t0 and c["s"] < t1]
        return min(tops) if tops else float(self.cfg.get("y") or CAP_Y) - 50

    def draw(self, frame, ctx):
        t = ctx.t
        for i, c in enumerate(self.chunks):
            if not (c["s"] <= t < c["e"]):
                continue
            light = ctx.cover_light
            if not light and ctx.video and not ctx.covered:
                if i not in self.light_of:
                    b0 = self.block(i, ctx, False)
                    y0, y1 = int(max(0, b0["top"] - 10)), int(min(H, b0["bottom"] + 10))
                    roi = frame[y0:y1, int(max(0, b0["x0"])):int(min(W, b0["x1"]))]
                    self.light_of[i] = bool(roi.size) and float(roi.mean()) > 170
                light = self.light_of[i]
            b = self.block(i, ctx, light)
            kout = clamp((c["e"] - t) / 0.07, 0, 1)
            st = self.style
            acc = self.L["rgb"]["accent"]
            for it in b["items"]:
                w = it["w"]
                if st == "pop":
                    if t < w["s"]:
                        continue
                    k = clamp((t - w["s"]) / 0.16, 0, 1)
                    sc = 0.72 + 0.28 * back_out(k, 2.2)
                    im = T.scaled(it["img"], sc)
                    T.paste(frame, im, it["x"] + (it["img"].width - im.width) / 2,
                            it["y"] + (it["img"].height - im.height) / 2, clamp(k * 2.5, 0, 1) * kout)
                elif st == "karaoke":
                    spoken = t >= w["s"]
                    cur = w["s"] <= t < max(w["e"], w["s"] + 0.12)
                    if cur:
                        pd = it["pad"]
                        iw, ih = it["img"].width - 2 * pd, it["img"].height - 2 * pd
                        bx = T.rounded(iw + 10, int(ih * 0.86), 16, acc + (255,))
                        T.paste(frame, bx, it["x"] + pd - 5, it["y"] + pd + ih * 0.08, kout)
                    T.paste(frame, it["img"], it["x"], it["y"], (1.0 if spoken else 0.45) * kout)
                elif st == "stack":
                    if t < w["s"] - 0.05:
                        continue
                    k = clamp((t - w["s"] + 0.05) / 0.14, 0, 1)
                    T.paste(frame, it["img"], it["x"], it["y"] + (1 - ease_out(k)) * 14, k * kout)
                else:  # clean
                    k = clamp((t - w["s"]) / 0.1, 0, 1)
                    T.paste(frame, it["img"], it["x"], it["y"], (0.28 + 0.72 * k) * kout)
            return (SAFE_L, b["top"], SAFE_R, b["bottom"])
        return None


def chunk_words(words, style, cuts=(), maxn=None):
    """sózlerdi subtitr bólimlerine bóledi"""
    maxn = maxn or {"pop": 3, "clean": 4, "karaoke": 5, "stack": 4}.get(style, 4)
    chunks, cur = [], []
    for i, w in enumerate(words):
        cur.append(dict(w=w["w"], s=w["s"], e=w["e"], a=bool(w.get("a"))))
        nxt = words[i + 1] if i + 1 < len(words) else None
        brk = len(cur) >= maxn or re.search(r"[.!?…,;:]$", w["w"]) or nxt is None \
            or (nxt["s"] - w["e"] > 0.35) or any(w["e"] <= c < (nxt["s"] if nxt else w["e"] + 1) for c in cuts)
        if style == "stack" and w.get("a"):
            brk = True
        if brk:
            chunks.append(dict(s=cur[0]["s"], e=cur[-1]["e"], words=cur))
            cur = []
    for i, c in enumerate(chunks):
        nxt = chunks[i + 1]["s"] if i + 1 < len(chunks) else c["e"] + 0.5
        c["e"] = round(min(nxt, max(c["e"] + 0.25, c["s"] + 0.6)), 3)
        c["s"] = round(c["s"] - 0.04, 3)
    return chunks
