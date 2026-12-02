# -*- coding: utf-8 -*-
"""Sóylewdi tanıw (faster-whisper), oqıwshı tekstine sáykeslew, pauza hám qaytalanǵan dubllar."""
import difflib
import hashlib
import os
import re
import subprocess

import numpy as np

from .core import die, jload, jsave, say, work

SR = 16000

# Kirill hám latın qaraqalpaq/qazaq/ózbek jazıwın bir «qańqaǵa» keltiremiz — sonda oqıwshınıń
# latınsha teksti Whisper'diń kirillshe nátiyjesi menen sáykeslenedi.
_TR = {
    "а": "a", "ә": "a", "б": "b", "в": "v", "г": "g", "ғ": "g", "д": "d", "е": "e", "ё": "o", "ж": "j",
    "з": "z", "и": "i", "й": "y", "к": "k", "қ": "k", "л": "l", "м": "m", "н": "n", "ң": "n", "о": "o",
    "ө": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u", "ү": "u", "ұ": "u", "ў": "w", "ф": "f",
    "х": "h", "ҳ": "h", "һ": "h", "ц": "s", "ч": "c", "ш": "s", "щ": "s", "ъ": "", "ы": "i", "і": "i",
    "ь": "", "э": "e", "ю": "yu", "я": "ya",
    "á": "a", "ä": "a", "ǵ": "g", "ğ": "g", "ı": "i", "í": "i", "ń": "n", "ñ": "n", "ó": "o", "ö": "o",
    "ú": "u", "ü": "u", "ş": "s", "ç": "c", "q": "k", "x": "h", "ʻ": "", "'": "", "’": "", "`": "",
}


def norm(word):
    return re.sub(r"[^\w]", "", word.lower(), flags=re.U)


def skel(word):
    s = "".join(_TR.get(c, c) for c in norm(word))
    return s.replace("sh", "s").replace("ch", "c")


def load_audio(path, start=None, end=None):
    cmd = ["ffmpeg", "-v", "error"]
    if start is not None:
        cmd += ["-ss", "%.3f" % start]
    if end is not None:
        cmd += ["-to", "%.3f" % end]
    cmd += ["-i", path, "-vn", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
    raw = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout
    return np.frombuffer(raw, np.float32)


def energy(audio, hop=0.02):
    n = int(SR * hop)
    m = len(audio) // n
    if m == 0:
        return np.zeros(0, np.float32)
    e = np.sqrt(np.mean(audio[:m * n].reshape(m, n) ** 2, axis=1) + 1e-12)
    return 20 * np.log10(e + 1e-9)


def speech_spans(audio, hop=0.02, thr_db=None, min_gap=0.25):
    """energiya boyınsha sóylew aralıqları (Whisper'siz, zapas jol)"""
    e = energy(audio, hop)
    if not len(e):
        return []
    if thr_db is None:
        thr_db = max(np.percentile(e, 20) + 10, np.percentile(e, 95) - 35)
    on = e > thr_db
    spans, s = [], None
    for i, v in enumerate(on):
        if v and s is None:
            s = i
        elif not v and s is not None:
            spans.append([s * hop, i * hop])
            s = None
    if s is not None:
        spans.append([s * hop, len(on) * hop])
    out = []
    for a, b in spans:
        if out and a - out[-1][1] < min_gap:
            out[-1][1] = b
        elif b - a > 0.08:
            out.append([a, b])
    return out


_MODEL = {}


def _model(name):
    if name not in _MODEL:
        try:
            from faster_whisper import WhisperModel
        except ImportError:
            die("faster-whisper ornatılmaǵan — aldın `qm.py setup`")
        try:
            import ctranslate2
            cuda = ctranslate2.get_cuda_device_count() > 0
        except Exception:
            cuda = False
        m = None
        if cuda:  # GPU bar dep kórinse de, kitapxanaları jetispewi múmkin — sınap kóremiz
            try:
                m = WhisperModel(name, device="cuda", compute_type="int8_float16")
                list(m.transcribe(np.zeros(SR, np.float32), language="en")[0])
            except Exception:
                m = None
        say("Whisper modeli: %s (%s)…" % (name, "GPU" if m else "CPU"))
        _MODEL[name] = m or WhisperModel(name, device="cpu", compute_type="int8")
    return _MODEL[name]


def _windows(audio, size=14.0):
    """audionı sóylew bóleklerine bóledi (≤14 s, tıńıshlıq jerinen). Whisper uzın bólekte gáplerdi
    tústirip ketiwi múmkin (ásirese qazaq/qaraqalpaq tilinde) — qısqa bólekler isenimlirek."""
    dur = len(audio) / SR
    spans = speech_spans(audio, min_gap=0.3)
    if not spans:
        return [(0.0, dur)]
    chunks = []
    for a, b in spans:
        if chunks and b - chunks[-1][0] <= size:
            chunks[-1][1] = b
        else:
            chunks.append([a, b])
    out = []
    e = energy(audio)
    for a, b in chunks:
        while b - a > size + 6:  # tıńıshlıqsız uzın sóylew — eń tınısh jerinen bóliw
            i0, i1 = int((a + size - 4) / 0.02), int((a + size + 2) / 0.02)
            cut = (i0 + int(np.argmin(e[i0:i1]))) * 0.02 if i1 > i0 else a + size
            out.append((a, cut))
            a = cut
        out.append((a, b))
    return [(max(0.0, a - 0.25), min(dur, b + 0.25)) for a, b in out]


def transcribe(name, path, lang=None, model="small", prompt=None, redo=False):
    """fayldıń sózleri [{w, s, e}] — kesh .qm/<name>/tx/ ishinde"""
    st = os.stat(path)
    key = hashlib.md5(("%s|%d|%d|%s|%s" % (os.path.abspath(path), st.st_size, int(st.st_mtime), lang, model))
                      .encode("utf-8")).hexdigest()[:12]
    cache = work(name, "tx", "%s_%s.json" % (re.sub(r"\W+", "_", os.path.basename(path)), key))
    if os.path.isfile(cache) and not redo:
        return jload(cache)["words"]
    audio = load_audio(path)
    if not len(audio):
        jsave(cache, dict(file=path, words=[]))
        return []
    m = _model(model)
    words = []
    wins = _windows(audio)
    for i, (a, b) in enumerate(wins):
        if len(wins) > 1:
            say("  tanıw: %s %d/%d" % (os.path.basename(path), i + 1, len(wins)))
        seg = audio[int(a * SR):int(b * SR)]
        segs, _ = m.transcribe(seg, language=lang or None, word_timestamps=True, vad_filter=False,
                               condition_on_previous_text=False, beam_size=5,
                               initial_prompt=(prompt or "")[:400] or None)
        for sg in segs:
            for w in sg.words or []:
                t = w.word.strip()
                if t and (not words or a + w.start >= words[-1]["s"]):
                    words.append(dict(w=t, s=round(a + w.start, 3), e=round(min(b, a + w.end), 3),
                                      p=round(float(getattr(w, "probability", 1.0)), 3)))
    jsave(cache, dict(file=path, lang=lang, model=model, words=words))
    return words


def read_script(path):
    """oqıwshı teksti: *juldızsha* = akcent sóz. Tınısh belgiler sózde qaladı."""
    if not path:
        return []
    with open(path, encoding="utf-8") as f:
        raw = f.read()
    toks = []
    for t in raw.split():
        acc = "*" in t
        t = t.replace("*", "")
        if not t:
            continue
        if not norm(t) and toks:
            toks[-1]["w"] += t
            continue
        toks.append(dict(w=t, a=acc))
    return toks


def align(script, recog):
    """oqıwshı tekstiniń hár sózine waqıt beredi: hárip qańqası boyınsha sáykeslew.
    Nátiyje: (sózler [{w,s,e,a}], sáykes kelgen úlesi)"""
    if not script:
        return [dict(w=r["w"], s=r["s"], e=r["e"], a=False) for r in recog], 1.0
    if not recog:
        return [], 0.0
    rch, rt = [], []
    for r in recog:
        k = skel(r["w"])
        for i, c in enumerate(k):
            rch.append(c)
            rt.append(r["s"] + (r["e"] - r["s"]) * (i + 0.5) / max(1, len(k)))
    uch, uw = [], []
    for wi, t in enumerate(script):
        for c in skel(t["w"]):
            uch.append(c)
            uw.append(wi)
    sm = difflib.SequenceMatcher(None, "".join(uch), "".join(rch), autojunk=False)
    hits = [[] for _ in script]
    for blk in sm.get_matching_blocks():
        if blk.size >= 2:
            for k in range(blk.size):
                hits[uw[blk.a + k]].append(rt[blk.b + k])
    times = [None] * len(script)
    for i, hs in enumerate(hits):
        if len(hs) >= max(2, len(skel(script[i]["w"])) // 2):
            times[i] = [min(hs) - 0.04, max(hs) + 0.06]
    last = -1.0
    for i in range(len(times)):  # waqıt artqa ketpewi kerek
        if times[i] is not None:
            if times[i][0] < last:
                times[i] = None
            else:
                last = times[i][0]
    matched = sum(1 for t in times if t is not None)
    t_first, t_last = recog[0]["s"], recog[-1]["e"]
    i = 0
    while i < len(times):  # tabılmaǵan sózler — qońsılardıń arasına uzınlıǵına qarap bólinedi
        if times[i] is not None:
            i += 1
            continue
        j = i
        while j < len(times) and times[j] is None:
            j += 1
        a = times[i - 1][1] if i > 0 else t_first
        b = times[j][0] if j < len(times) else t_last
        b = max(b, a + 0.12 * (j - i))
        wts = [len(skel(script[k]["w"])) + 2 for k in range(i, j)]
        tot, t = float(sum(wts)), a
        for k, wt in zip(range(i, j), wts):
            d = (b - a) * wt / tot
            times[k] = [t, t + d]
            t += d
        i = j
    out, prev = [], 0.0
    for t, (s, e) in zip(script, times):
        s = max(s, prev)
        e = max(e, s + 0.08)
        out.append(dict(w=t["w"], s=round(s, 3), e=round(e, 3), a=bool(t["a"])))
        prev = s + 0.02
    return out, matched / float(len(script))


def phrases(words, gap=0.5):
    out = []
    for w in words:
        if out and (w["s"] - out[-1][-1]["e"] > gap or re.search(r"[.!?…]$", out[-1][-1]["w"])):
            out.append([w])
        elif out:
            out[-1].append(w)
        else:
            out.append([w])
    return out


def _sim(a, b):
    sa, sb = " ".join(skel(w["w"]) for w in a), " ".join(skel(w["w"]) for w in b)
    if not sa or not sb:
        return 0.0
    return difflib.SequenceMatcher(None, sa, sb).ratio()


def keep_spans(words, dur, gap=0.35, head=0.12, tail=0.16, retakes=True, active=None):
    """qaldırılatuǵın aralıqlar: uzın pauzalar kesiledi, qaytalanǵan dubldıń aldınǵısı taslanadı.
    active — energiya boyınsha sóylew aralıqları: Whisper sońǵı sózdi tıńıshlıqqa sozıp jiberse,
    shegara usılar boyınsha dállenedi. Qaytaradı: [(in, out, tekst)]"""
    ph = phrases(words)
    drop = set()
    if retakes:
        for i in range(len(ph) - 1):
            a, b = ph[i], ph[i + 1]
            n = min(len(a), len(b), 4)
            restart = n >= 2 and _sim(a[:n], b[:n]) > 0.8 and len(a) <= len(b) + 2
            same = len(a) >= 3 and _sim(a, b[:len(a) + 2]) > 0.62
            short_false = len(a) <= 2 and b and skel(a[0]["w"])[:3] == skel(b[0]["w"])[:3]
            if restart or same or short_false:
                drop.add(i)
    spans = []  # [bas, aqır, [sózler]]
    for i, p in enumerate(ph):
        if i in drop:
            continue
        cur = None
        for w in p:
            if cur and w["s"] - cur[1] <= gap:
                cur[1] = w["e"]
                cur[2].append(w)
            else:
                if cur:
                    spans.append(cur)
                cur = [w["s"], w["e"], [w]]
        if cur:
            spans.append(cur)
    if active:
        fine = []
        for s, e, ws in spans:
            parts = [[max(s - 0.25, a), min(e + 0.25, b)] for a, b in active if b > s - 0.25 and a < e + 0.25]
            got = False
            for a, b in parts:  # tek ishinde sóz baslanǵan bólekler qaladı
                inside = [w for w in ws if a - 0.3 <= (w["s"] + w["e"]) / 2 < b + 0.1]
                if inside:
                    fine.append([a, b, inside])
                    got = True
            if not got:
                fine.append([s, e, ws])
        spans = fine
    out = []
    for s, e, ws in spans:
        a, b = max(0.0, s - head), min(dur, e + tail)
        txt = " ".join(w["w"] for w in ws)
        if out and a - out[-1][1] < 0.05:
            out[-1] = (out[-1][0], b, out[-1][2] + " " + txt)
        else:
            out.append((a, b, txt))
    return out, [ph[i] for i in sorted(drop)]
