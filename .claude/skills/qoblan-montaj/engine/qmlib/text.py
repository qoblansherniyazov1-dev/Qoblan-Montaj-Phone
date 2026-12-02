# -*- coding: utf-8 -*-
"""Shriftler, tekst súwreti, kóleńke/jıltır, dóńgelek plashkalar hám kadrǵa qoyıw."""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .core import SKILL, W, H, die

# Hár rol ushın shriftler — birinshi tabılǵan hám tekstiń hámme háriplerin bilgeni alınadı.
ROLES = {
    "black": ["Montserrat-Black.ttf", "DejaVuSans-Bold.ttf", "arialbd.ttf"],
    "xbold": ["Montserrat-ExtraBold.ttf", "DejaVuSans-Bold.ttf", "arialbd.ttf"],
    "bold": ["Montserrat-Bold.ttf", "DejaVuSans-Bold.ttf", "arialbd.ttf"],
    "medium": ["Montserrat-Medium.ttf", "DejaVuSans.ttf", "arial.ttf"],
    "serif": ["EBGaramond12-Italic.otf", "EBGaramond-Italic.otf", "EBGaramond-Italic.ttf",
              "NotoSerif-Italic.ttf", "DejaVuSerif-Italic.ttf", "georgiai.ttf", "timesi.ttf"],
}
_SEARCH = [os.path.join(SKILL, "fonts"), "/usr/share/fonts", "/usr/local/share/fonts",
           os.path.expanduser("~/.fonts"), os.path.expanduser("~/.local/share/fonts"),
           "C:/Windows/Fonts", os.path.expanduser("~/AppData/Local/Microsoft/Windows/Fonts"),
           "/Library/Fonts", "/System/Library/Fonts"]
_INDEX, _CMAPS, _FONTS, _IMG = None, {}, {}, {}


def up(s):
    """qaraqalpaq latın jazıwı: ı → Í (str.upper() onı I qılar edi)"""
    return s.replace("ı", "Í").upper()


def _index():
    global _INDEX
    if _INDEX is None:
        _INDEX = {}
        for d in _SEARCH:
            if not os.path.isdir(d):
                continue
            for base, _, files in os.walk(d):
                for f in files:
                    if f.lower().endswith((".ttf", ".otf")):
                        _INDEX.setdefault(f.lower(), os.path.join(base, f))
    return _INDEX


def _cmap(path):
    if path not in _CMAPS:
        try:
            from fontTools.ttLib import TTFont
            _CMAPS[path] = set(TTFont(path, lazy=True).getBestCmap().keys())
        except Exception:
            _CMAPS[path] = None
    return _CMAPS[path]


def font_path(role, text=""):
    need = {ord(c) for c in text if not c.isspace()}
    first = None
    for name in ROLES[role]:
        p = _index().get(name.lower())
        if not p:
            continue
        first = first or p
        cm = _cmap(p)
        if cm is None or need <= cm:
            return p
    if first:
        return first
    die("'%s' ushın shrift tabılmadı (setup.sh shriftlerdi ornatadı)" % role)


def font(role, size, text=""):
    p = font_path(role, text)
    key = (p, int(size))
    if key not in _FONTS:
        _FONTS[key] = ImageFont.truetype(p, int(size))
    return _FONTS[key]


def text_w(text, role, size, track=0, condense=1.0):
    if not text:
        return 0
    f = font(role, size, text)
    return (f.getlength(text) + track * (len(text) - 1)) * condense


def render(text, role, size, fill=(255, 255, 255), track=0, condense=1.0, stroke=0,
           stroke_fill=(0, 0, 0), grad=None):
    """tekstti RGBA súwret etip sızadı. Biyikligi = ascent+descent, sonda qatarlar bir sızıqta turadı.
    grad = ((r,g,b,a) joqarı, (r,g,b,a) tómen) — vertikal gradient."""
    key = (text, role, int(size), tuple(fill), track, round(condense, 3), stroke, tuple(stroke_fill),
           grad and tuple(tuple(c) for c in grad))
    if key in _IMG:
        return _IMG[key]
    f = font(role, size, text)
    asc, desc = f.getmetrics()
    pad = stroke + 4
    widths = [f.getlength(c) for c in text] if track else None
    w = int((sum(widths) + track * (len(text) - 1)) if track else f.getlength(text)) + 2 * pad
    h = asc + desc + 2 * pad
    img = Image.new("RGBA", (max(1, w), max(1, h)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    kw = dict(font=f, fill=tuple(fill) + (255,))
    if stroke:
        kw.update(stroke_width=stroke, stroke_fill=tuple(stroke_fill) + (255,))
    if track:
        x = pad
        for c, cw in zip(text, widths):
            d.text((x, pad), c, **kw)
            x += cw + track
    else:
        d.text((pad, pad), text, **kw)
    if grad:
        a = np.asarray(img).astype(np.float32)
        k = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
        top, bot = np.array(grad[0], np.float32), np.array(grad[1], np.float32)
        g = top * (1 - k) + bot * k
        a[:, :, :3] = g[:, :, :3] * np.ones_like(a[:, :, :3])
        a[:, :, 3] *= g[:, :, 3] / 255.0
        img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")
    if condense != 1.0:
        img = img.resize((max(1, int(img.width * condense)), img.height), Image.LANCZOS)
    if len(_IMG) > 3000:
        _IMG.clear()
    _IMG[key] = img
    return img


def halo(img, radius=10, offset=(0, 6), opacity=0.55, color=(0, 0, 0), spread=1.0):
    """súwret astına kóleńke (offset) yamasa jıltır (offset=0, reńli) qosadı → (jańa súwret, pad)"""
    pad = int(radius * 2.5 + max(abs(offset[0]), abs(offset[1])))
    w2, h2 = img.width + 2 * pad, img.height + 2 * pad
    alpha = Image.new("L", (w2, h2), 0)
    alpha.paste(img.getchannel("A"), (pad + offset[0], pad + offset[1]))
    alpha = alpha.filter(ImageFilter.GaussianBlur(radius))
    a = np.asarray(alpha).astype(np.float32) * opacity * spread
    sh = np.zeros((h2, w2, 4), np.uint8)
    sh[:, :, :3] = color
    sh[:, :, 3] = np.clip(a, 0, 255).astype(np.uint8)
    out = Image.fromarray(sh, "RGBA")
    out.alpha_composite(img, (pad, pad))
    return out, pad


def rounded(w, h, r, fill, border=None, border_w=0, grad=None):
    """dóńgelek múyeshli plashka (RGBA). grad=((r,g,b),(r,g,b)) — vertikal gradient."""
    w, h = max(2, int(w)), max(2, int(h))
    r = int(max(0, min(r, w // 2, h // 2)))
    s = 3
    m = Image.new("L", (w * s, h * s), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w * s - 1, h * s - 1), r * s, fill=255)
    m = m.resize((w, h), Image.LANCZOS)
    a = np.zeros((h, w, 4), np.float32)
    if grad:
        k = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
        a[:, :, :3] = np.array(grad[0], np.float32) * (1 - k) + np.array(grad[1], np.float32) * k
    else:
        a[:, :, :3] = fill[:3]
    fa = (fill[3] if len(fill) > 3 else 255) / 255.0
    a[:, :, 3] = np.asarray(m, np.float32) * fa
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")
    if border and border_w:
        b = Image.new("L", (w * s, h * s), 0)
        ImageDraw.Draw(b).rounded_rectangle((0, 0, w * s - 1, h * s - 1), r * s, outline=255, width=border_w * s)
        b = b.resize((w, h), Image.LANCZOS)
        layer = Image.new("RGBA", (w, h), tuple(border[:3]) + (0,))
        ba = (border[3] if len(border) > 3 else 255) / 255.0
        layer.putalpha(Image.fromarray((np.asarray(b, np.float32) * ba).astype(np.uint8)))
        img.alpha_composite(layer)
    return img


def wrap(words, maxw, measure):
    """sózlerdi 1–2 teń qatarǵa bóledi (bir sóz jalǵız qalmaw ushın)"""
    if not words:
        return []
    if measure(" ".join(words)) <= maxw or len(words) == 1:
        return [words]
    best = None
    for i in range(1, len(words)):
        a, b = words[:i], words[i:]
        wa, wb = measure(" ".join(a)), measure(" ".join(b))
        if wa <= maxw and wb <= maxw:
            score = abs(wa - wb) + (300 if (len(a) == 1 or len(b) == 1) and len(words) > 2 else 0)
            if best is None or score < best[0]:
                best = (score, [a, b])
    if best:
        return best[1]
    lines = [[]]
    for w in words:
        if lines[-1] and measure(" ".join(lines[-1] + [w])) > maxw:
            lines.append([w])
        else:
            lines[-1].append(w)
    return lines


def paste(frame, img, x, y, alpha=1.0):
    """RGBA súwretti numpy RGB kadrǵa (orında) qoyadı; kadrdan shıqqan bólegi kesiledi"""
    if alpha <= 0.003 or img is None:
        return
    x, y = int(round(x)), int(round(y))
    h, w = img.height, img.width
    x0, y0, x1, y1 = max(0, x), max(0, y), min(frame.shape[1], x + w), min(frame.shape[0], y + h)
    if x1 <= x0 or y1 <= y0:
        return
    src = np.asarray(img)[y0 - y:y1 - y, x0 - x:x1 - x]
    a = src[:, :, 3:4].astype(np.float32) * (alpha / 255.0)
    roi = frame[y0:y1, x0:x1]
    roi[:] = (roi.astype(np.float32) * (1 - a) + src[:, :, :3].astype(np.float32) * a).astype(np.uint8)


def scaled(img, k):
    if abs(k - 1) < 0.01:
        return img
    return img.resize((max(1, int(img.width * k)), max(1, int(img.height * k))), Image.BILINEAR)


def blurred(img, r):
    if r < 0.4:
        return img
    pad = int(r * 2)
    big = Image.new("RGBA", (img.width + 2 * pad, img.height + 2 * pad), (0, 0, 0, 0))
    big.paste(img, (pad, pad))
    return big.filter(ImageFilter.GaussianBlur(r)).crop((pad, pad, pad + img.width, pad + img.height))


def frame_box_ok(x0, y0, x1, y1):
    from .core import SAFE_L, SAFE_T, SAFE_R, SAFE_B, BTN_Y, BTN_R
    ok = x0 >= SAFE_L - 2 and y0 >= SAFE_T - 2 and x1 <= SAFE_R + 2 and y1 <= SAFE_B + 2
    if y1 > BTN_Y and x1 > BTN_R + 2:
        ok = False
    return ok


__all__ = ["up", "font", "font_path", "text_w", "render", "halo", "rounded", "wrap", "paste",
           "scaled", "blurred", "frame_box_ok", "W", "H"]
