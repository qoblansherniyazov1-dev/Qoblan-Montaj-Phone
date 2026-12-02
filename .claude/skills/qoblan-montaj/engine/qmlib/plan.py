# -*- coding: utf-8 -*-
"""Dáslepki montaj.json: subtitrler, akcent sózlerden elementler, kamera, ótiwler, CTA."""
import os
import re

from . import looks
from .core import jload, jsave, say, work
from .elements import chunk_words


def _scenes_from_text(path):
    """motion: hár qatar — bir sahna. «kicker | BAS *akcent* | sub» yamasa ápiwayı gáp."""
    out = []
    if not path or not os.path.isfile(path):
        return out
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = [x.strip() for x in line.split("|")]
            if len(parts) >= 3:
                out.append(dict(kicker=parts[0], text=parts[1], sub=parts[2]))
            elif len(parts) == 2:
                out.append(dict(kicker=parts[0], text=parts[1]))
            else:
                out.append(dict(text=parts[0]))
    return out


def draft(p, look=None, cta=None):
    name = p["name"]
    typ = p["type"]
    L = looks.get(look or p.get("look") or looks.DEFAULT_LOOK[typ])
    els = []
    caps = None
    if typ == "motion":
        scenes = _scenes_from_text(p.get("text"))
        if not scenes:
            scenes = [dict(kicker="bul — mısal", text="*Ideyańızdı* | jazıń"), dict(text="Claude | montajlaydı")]
        t = 0.0
        for i, sc in enumerate(scenes):
            n_words = len(re.findall(r"\w+", " ".join(sc.values())))
            d = max(2.2, min(4.5, 1.2 + 0.32 * n_words))
            el = dict(kind="title", s=round(t + 0.05, 2), e=round(t + d - 0.05, 2), **sc)
            els.append(el)
            if i:
                els.append(dict(kind="transition", t=round(t, 2), style=L["trans"][i % len(L["trans"])]))
            t += d
        if cta:
            els.append(dict(kind="transition", t=round(t, 2), style="flash"))
            els.append(dict(kind="cta", s=round(t + 0.1, 2), e=round(t + 3.0, 2), word=cta))
            t += 3.1
        D = round(t, 2)
    else:
        tl = jload(work(name, "timeline.json"))
        D = tl["duration"]
        words = jload(work(name, "words.json"), default=dict(words=[]))["words"]
        chunks = chunk_words(words, L["caption"], tl.get("cuts", []))
        caps = dict(style=L["caption"], chunks=chunks)
        segs = tl["segs"]
        # kamera: talking/podcast — kesiwlerde náwbetli punch; voiceover fotolarında aste push
        for i, s in enumerate(segs):
            dur = s["out_e"] - s["out_s"]
            if typ == "voiceover":
                if s["kind"] == "image":
                    els.append(dict(kind="zoom", s=s["out_s"], e=s["out_e"], to=1.07, mode="push"))
            elif i % 2 == 1 and dur > 0.6:
                els.append(dict(kind="zoom", s=s["out_s"], e=s["out_e"], to=1.08, mode="punch"))
            elif dur > 3.5:
                els.append(dict(kind="zoom", s=s["out_s"], e=s["out_e"], to=1.05, mode="push"))
            if typ == "voiceover" and i:
                els.append(dict(kind="transition", t=s["out_s"], style=L["trans"][i % len(L["trans"])]))
        # akcent sózler → hero / bas artındaǵı sóz / pill (hár ~5 s ta biri)
        acc = [w for w in words if w.get("a")]
        last_end, k = -9.0, 0
        face = typ in ("talking", "podcast")
        order = (["behind", "pill", "hero"] if face else ["hero", "pill"])
        cta_s = D - 2.6 if (cta and D > 4) else D
        for w in acc:
            if w["s"] - last_end < 4.5 or w["s"] > cta_s - 1.0:
                continue
            kind = order[k % len(order)]
            if k == 0 and w["s"] < 4.0:
                kind = "behind" if face else "hero"
            txt = re.sub(r"[^\w\-%+$’'ʻ]", "", w["w"], flags=re.U)
            if not txt:
                continue
            el = dict(kind=kind, s=round(w["s"] - 0.05, 2), e=round(min(cta_s - 0.1, w["s"] + 1.8), 2), text=txt)
            els.append(el)
            if kind in ("behind", "hero") and face:
                els.append(dict(kind="zoom", s=el["s"], e=el["e"], to=1.1, mode="punch"))
            last_end, k = el["e"], k + 1
        if cta and D > 4:
            els.append(dict(kind="cta", s=round(D - 2.6, 2), e=round(D, 2), word=cta))
    M = dict(type=typ, look=L["key"], duration=D, captions=caps or dict(chunks=[]), elements=els,
             music=p.get("music"), music_db=-20 if typ != "motion" else -12, progress=True, sfx=True)
    jsave(work(name, "montaj.json"), M)
    say("montaj.json tayar: %s (%s, %.1f s, %d element, %d subtitr bólimi)"
        % (work(name, "montaj.json"), L["title"], D, len(els), len((caps or {}).get("chunks", []))))
    return M
