# -*- coding: utf-8 -*-
"""Kesiwler (pauza/dubl), kliplerdi birlestiriw, 9:16 ǵa ótkeriw, dawıs jolı hám sózlerdiń waqıtı."""
import os
import subprocess
import wave

import numpy as np

from . import speech, vision
from .core import FPS, H, W, clamp, die, jload, jsave, kind_of, probe, run, say, work

ASR = 48000


# ---------------------------------------------------------------- kesiwler
def make_cuts(p, gap=0.35, retakes=True, rng=None):
    """talking/podcast: hár fayldan qaldırılatuǵın bólekler; voiceover: dawıs faylınıń bólekleri"""
    name = p["name"]
    files = [p["voice"]] if p["type"] == "voiceover" else [s["file"] for s in p["sources"] if s["kind"] == "video"]
    segs, dropped, n = [], [], 0
    for f in files:
        info = probe(f)
        words = speech.transcribe(name, f, p.get("lang"), p.get("model", "small"), p.get("prompt"))
        lo, hi = (rng if rng else (0.0, info["duration"]))
        words = [w for w in words if w["s"] >= lo and w["e"] <= hi]
        if words:
            audio = speech.load_audio(f)
            active = speech.speech_spans(audio, min_gap=gap)
            spans, drop = speech.keep_spans(words, hi, gap=gap, retakes=retakes and p["type"] != "podcast",
                                            active=active)
            spans = [(max(a, lo), min(b, hi), t) for a, b, t in spans]
        else:  # sóylew tanılmadı — energiya boyınsha
            audio = speech.load_audio(f, lo, hi)
            spans = [(lo + a, lo + b, "") for a, b in speech.speech_spans(audio)] or [(lo, hi, "")]
            drop = []
        for a, b, t in spans:
            n += 1
            segs.append(dict(id=n, file=f, **{"in": round(a, 3), "out": round(b, 3)}, text=t))
        for ph in drop:
            dropped.append(dict(file=f, s=ph[0]["s"], text=" ".join(w["w"] for w in ph)))
    key = "voice_segments" if p["type"] == "voiceover" else "segments"
    jsave(work(name, "cuts.json"), {key: segs, "dropped": dropped, "gap": gap})
    return segs, dropped


# ---------------------------------------------------------------- 9:16 ǵa ótkeriw
def _even(x):
    return int(x) // 2 * 2


def _faces_in(path, t0, t1, det, n=3):
    info = probe(path)
    out = []
    for k in range(n):
        t = t0 + (t1 - t0) * (k + 0.5) / n
        cmd = ["ffmpeg", "-v", "error", "-ss", "%.3f" % t, "-i", path, "-frames:v", "1",
               "-vf", "scale=640:-2", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
        raw = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout
        w = 640
        h = len(raw) // (w * 3)
        if h <= 0:
            continue
        fr = np.frombuffer(raw[:w * h * 3], np.uint8).reshape(h, w, 3)
        k_ = info["width"] / float(w)
        out.append([(x * k_, y * k_, fw * k_, fh * k_, s) for x, y, fw, fh, s in det.detect(fr)])
    return out, info


def decide_frame(path, t0, t1, mode, det, kind):
    """reframe sheshimi: dict(mode, fx, fy, faces)"""
    if kind == "image":
        info = probe(path)
        samples = []
        if det:
            from PIL import Image
            im = np.asarray(Image.open(path).convert("RGB"))
            k_ = 640.0 / max(im.shape[:2])
            import cv2
            sm = cv2.resize(im, (int(im.shape[1] * k_), int(im.shape[0] * k_)))
            samples = [[(x / k_, y / k_, fw / k_, fh / k_, s) for x, y, fw, fh, s in det.detect(sm)]]
    else:
        samples, info = _faces_in(path, t0, t1, det) if det else ([], probe(path))
    w, h = info["width"], info["height"]
    main = [s[0] for s in samples if s]
    two = [s[:2] for s in samples if len(s) >= 2]
    fx, fy = 0.5, 0.42
    if main:
        m = np.median(np.array([b[:4] for b in main]), axis=0)
        fx, fy = (m[0] + m[2] / 2) / w, (m[1] + m[3] / 2) / h
    if mode == "auto":
        ar = w / float(h)
        if ar < 0.8:
            mode = "face" if main else "cover"
        elif len(two) >= max(1, len(samples) // 2):
            a, b = two[0]
            size_ok = min(a[2], b[2]) / max(a[2], b[2]) > 0.55
            far = abs((a[0] + a[2] / 2) - (b[0] + b[2] / 2)) > w * 0.25
            mode = "split" if size_ok and far else ("face" if main else "fit")
        elif main:
            big = np.median([b[3] for b in main]) / h
            mode = "face" if big > 0.12 else "fit"
        else:
            mode = "fit"
    pair = None
    if mode == "split":
        if two:
            arr = np.median(np.array([[list(x[:4]) for x in sorted(p_, key=lambda b: b[0])] for p_ in two]), axis=0)
            pair = arr.tolist()
        else:
            mode = "fit"
    return dict(mode=mode, fx=float(fx), fy=float(fy), pair=pair, w=w, h=h)


def vf_for(dec):
    w, h, mode = dec["w"], dec["h"], dec["mode"]
    if mode in ("face", "cover"):
        k = max(W / float(w), H / float(h))
        sw, sh = max(W, _even(w * k + 1)), max(H, _even(h * k + 1))
        fx = dec["fx"] if mode == "face" else 0.5
        fy = dec["fy"] if mode == "face" else 0.45
        x = int(clamp(fx * sw - W / 2, 0, sw - W))
        y = int(clamp(fy * sh - H * 0.38, 0, sh - H)) if mode == "face" else int((sh - H) / 2)
        return "scale=%d:%d:flags=lanczos,crop=%d:%d:%d:%d,setsar=1" % (sw, sh, W, H, x, y)
    if mode == "split":
        parts = []
        for i, (x, y, fw, fh) in enumerate(dec["pair"]):
            ch = min(h, fh * 3.0)
            cw = min(w, ch * (W / (H / 2.0)))
            ch = cw / (W / (H / 2.0))
            cx = clamp(x + fw / 2 - cw / 2, 0, w - cw)
            cy = clamp(y + fh * 0.45 - ch * 0.42, 0, h - ch)
            parts.append("[s%d]crop=%d:%d:%d:%d,scale=%d:%d:flags=lanczos[p%d]"
                         % (i, _even(cw), _even(ch), int(cx), int(cy), W, H // 2, i))
        return "split=2[s0][s1];%s;%s;[p0][p1]vstack=inputs=2,drawbox=x=0:y=%d:w=%d:h=6:color=white@0.9:t=fill,setsar=1" \
            % (parts[0], parts[1], H // 2 - 3, W)
    # fit: bulıńǵır fon + ortada tolıq kadr
    return ("split=2[a][b];[a]scale=270:480:force_original_aspect_ratio=increase,crop=270:480,"
            "boxblur=12:2,eq=brightness=-0.10:saturation=1.1,scale=%d:%d[bg];"
            "[b]scale=%d:-2:flags=lanczos[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1" % (W, H, W))


def render_piece(src, kind, t0, dur, dec, out):
    nfr = max(1, int(round(dur * FPS)))
    if kind == "image":
        cmd = ["ffmpeg", "-y", "-v", "error", "-loop", "1", "-framerate", str(FPS), "-i", src]
    else:
        cmd = ["ffmpeg", "-y", "-v", "error", "-ss", "%.3f" % t0, "-i", src]
    vf = vf_for(dec) + ",fps=%d,tpad=stop_mode=clone:stop_duration=2,format=yuv420p" % FPS
    cmd += ["-an", "-filter_complex", "[0:v]" + vf, "-frames:v", str(nfr), "-c:v", "libx264",
            "-preset", "veryfast", "-crf", "16", "-r", str(FPS), out]
    run(cmd)
    return nfr / float(FPS)


def _pcm(path, t0, dur):
    cmd = ["ffmpeg", "-v", "error", "-ss", "%.3f" % t0, "-t", "%.3f" % dur, "-i", path, "-vn",
           "-ac", "2", "-ar", str(ASR), "-f", "f32le", "-"]
    raw = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout
    a = np.frombuffer(raw, np.float32).reshape(-1, 2) if raw else np.zeros((0, 2), np.float32)
    n = int(round(dur * ASR))
    if len(a) < n:
        a = np.vstack([a, np.zeros((n - len(a), 2), np.float32)])
    a = a[:n].copy()
    f = min(len(a) // 2, int(0.008 * ASR))
    if f > 0:
        ramp = np.linspace(0, 1, f, dtype=np.float32)[:, None]
        a[:f] *= ramp
        a[-f:] *= ramp[::-1]
    return a


def write_wav(path, a):
    a = np.clip(a, -1, 1)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(ASR)
        wf.writeframes((a * 32767).astype("<i2").tobytes())


def _concat(pieces, out):
    lst = out + ".txt"
    with open(lst, "w", encoding="utf-8") as f:
        for p in pieces:
            f.write("file '%s'\n" % os.path.abspath(p).replace("\\", "/").replace("'", "'\\''"))
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out])
    os.remove(lst)


def _slots(words, total, lo=1.6, hi=3.6):
    """voiceover: kadr almasatuǵın waqıtlar — gáp/pauza shegaralarında, hár 1.6–3.6 s"""
    ends = sorted({round(w["e"], 2) for w in words if w["w"][-1:] in ".!?,;:"}
                  | {round(a["e"], 2) for a, b in zip(words, words[1:]) if b["s"] - a["e"] > 0.25})
    cuts, t = [0.0], 0.0
    while total - t > hi:
        cand = [e for e in ends if t + lo <= e <= t + hi]
        t = cand[-1] if cand else t + (lo + hi) / 2
        cuts.append(t)
    cuts.append(total)
    return list(zip(cuts[:-1], cuts[1:]))


def _owner(words, spans):
    """hár sóz qaysı bólekke tiyisli: eń kóp kesilisetuǵın bólek (sóz eki bólekke túspewi ushın)"""
    own = {}
    for wi, w in enumerate(words):
        best, bo = None, 0.0
        for si, (a, b) in enumerate(spans):
            o = min(w["e"], b) - max(w["s"], a)
            if o > bo + 1e-6:
                best, bo = si, o
        if best is not None and bo > 0.03:
            own[wi] = best
    return own


def _map_words(words, own, si, t_in, d, t_out):
    """si-bólektiń sózleri jańa videonıń waqıtına (shegarada qısılıp)"""
    out = []
    for wi, w in enumerate(words):
        if own.get(wi) != si:
            continue
        s_ = max(w["s"], t_in) - t_in + t_out
        e_ = min(w["e"], t_in + d) - t_in + t_out
        out.append(dict(w=w["w"], s=round(s_, 3), e=round(max(e_, s_ + 0.05), 3)))
    return out


# ---------------------------------------------------------------- tiykarǵı jıynaw
def assemble(p, reframe=None):
    name = p["name"]
    typ = p["type"]
    if typ == "motion":
        die("motion túrinde video jıynalmaydı — tikkeley `plan` hám `render`")
    det = None
    if vision.models_ok():
        det = vision.Faces()
    else:
        say("júz modeli joq — kadrlar ortasınan kesiledi (qm.py setup)")
    cuts = jload(work(name, "cuts.json"), default={})
    tmp = work(name, "pieces")
    os.makedirs(tmp, exist_ok=True)
    for f in os.listdir(tmp):
        os.remove(os.path.join(tmp, f))
    pieces, segs, voice, t_out = [], [], [], 0.0
    words_raw = []

    if typ == "voiceover":
        vsegs = cuts.get("voice_segments") or [dict(id=1, file=p["voice"], **{"in": 0.0, "out": probe(p["voice"])["duration"]})]
        vwords = speech.transcribe(name, p["voice"], p.get("lang"), p.get("model", "small"), p.get("prompt"))
        vown = _owner(vwords, [(s["in"], s["out"]) for s in vsegs])
        for si, s in enumerate(vsegs):
            d = round((s["out"] - s["in"]) * FPS) / FPS
            voice.append(_pcm(p["voice"], s["in"], d))
            words_raw += _map_words(vwords, vown, si, s["in"], d, t_out)
            t_out += d
        total = t_out
        media = [s for s in p["sources"] if s["kind"] in ("video", "image")]
        if not media:
            die("voiceover ushın kadrlar (video/foto) kerek: kirish/ papkasına salıń")
        slots = _slots(words_raw, total)
        used = {}
        t_out = 0.0
        for i, (a, b) in enumerate(slots):
            m = media[i % len(media)]
            d = round((b - a) * FPS) / FPS
            info = probe(m["file"])
            st = 0.0
            if m["kind"] == "video":
                st = used.get(m["file"], min(0.3, info["duration"] * 0.05))
                if st + d > info["duration"]:
                    st = max(0.0, info["duration"] - d - 0.05)
                used[m["file"]] = st + d
            dec = decide_frame(m["file"], st, st + d, (reframe or m.get("reframe") or "auto"), det, m["kind"])
            if dec["mode"] == "split":
                dec["mode"] = "face"
            out = os.path.join(tmp, "p%03d.mp4" % i)
            d = render_piece(m["file"], m["kind"], st, d, dec, out)
            pieces.append(out)
            segs.append(dict(out_s=round(t_out, 3), out_e=round(t_out + d, 3), file=m["file"], kind=m["kind"],
                             **{"in": round(st, 3)}, mode=dec["mode"]))
            t_out += d
    else:
        ss = cuts.get("segments")
        if not ss:
            ss = []
            for i, s in enumerate([s for s in p["sources"] if s["kind"] in ("video", "image")]):
                d = probe(s["file"])["duration"] or 3.0
                ss.append(dict(id=i + 1, file=s["file"], **{"in": 0.0, "out": d}))
        raw_cache, owners = {}, {}
        for i, s in enumerate(ss):
            f = s["file"]
            k = kind_of(f)
            d = round((s["out"] - s["in"]) * FPS) / FPS
            if d < 1.0 / FPS:
                continue
            dec = decide_frame(f, s["in"], s["out"], s.get("reframe") or reframe or p.get("reframe") or "auto", det, k)
            out = os.path.join(tmp, "p%03d.mp4" % i)
            d = render_piece(f, k, s["in"], d, dec, out)
            pieces.append(out)
            if k == "video" and probe(f)["has_audio"]:
                voice.append(_pcm(f, s["in"], d))
                if f not in raw_cache:
                    raw_cache[f] = speech.transcribe(name, f, p.get("lang"), p.get("model", "small"), p.get("prompt"))
                    owners[f] = _owner(raw_cache[f], [(x["in"], x["out"]) if x["file"] == f else (-9, -9) for x in ss])
                words_raw += _map_words(raw_cache[f], owners[f], i, s["in"], d, t_out)
            else:
                voice.append(np.zeros((int(round(d * ASR)), 2), np.float32))
            segs.append(dict(out_s=round(t_out, 3), out_e=round(t_out + d, 3), file=f, kind=k,
                             **{"in": s["in"]}, mode=dec["mode"]))
            say("  bólek %d: %s %.2f–%.2f → %s" % (i + 1, os.path.basename(f), s["in"], s["in"] + d, dec["mode"]))
            t_out += d
        total = t_out

    if not pieces:
        die("jıynaytuǵın bólek joq")
    base = work(name, "base.mp4")
    _concat(pieces, base)
    va = np.vstack(voice) if voice else np.zeros((int(total * ASR), 2), np.float32)
    write_wav(work(name, "voice.wav"), va)
    script = speech.read_script(p.get("text"))
    words, ratio = speech.align(script, words_raw)
    jsave(work(name, "words.json"), dict(words=words, match=round(ratio, 3), recognized=len(words_raw)))
    jsave(work(name, "timeline.json"), dict(duration=round(total, 3), segs=segs,
                                            cuts=[s["out_s"] for s in segs[1:]]))
    vision.track_faces(work(name, "faces.json"), base)
    say("jıynaldı: %.2f s, %d bólek; sózler: %d%s" % (total, len(segs), len(words),
        (" (tekst penen sáykes: %d%%)" % round(ratio * 100)) if script else ""))
    if script and ratio < 0.7:
        say("DIQQAT: teksttiń %d%% sózi ǵana tabıldı — subtitr waqıtı shamalı, eskizdi jaqsılap tekseriń"
            % round(ratio * 100))
    return total
