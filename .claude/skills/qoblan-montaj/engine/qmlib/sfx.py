# -*- coding: utf-8 -*-
"""Dawıs effektleri (kod penen sintez) hám aqırǵı dawıs aralastırıw (dawıs + muzıka + SFX)."""
import os

import numpy as np

from .core import run

SR = 48000
_rng = np.random.default_rng(11)


def _env(n, attack=0.004, decay=0.08):
    t = np.arange(n) / SR
    return np.minimum(1.0, t / max(attack, 1e-4)) * np.exp(-t / decay)


def _lowpass(x, k):
    """bir polyuslı filtr; k 0…1 (kishi = tómen)"""
    y = np.empty_like(x)
    acc = 0.0
    kk = np.broadcast_to(np.asarray(k, np.float32), x.shape)
    for i in range(len(x)):
        acc += kk[i] * (x[i] - acc)
        y[i] = acc
    return y


def pop(pitch=1.0):
    n = int(0.09 * SR)
    t = np.arange(n) / SR
    f = (900 - 380 * t / 0.09) * pitch
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(n, 0.002, 0.035)
    s[:120] += _rng.normal(0, 0.25, 120) * np.linspace(1, 0, 120)
    return s * 0.8


def tick():
    n = int(0.03 * SR)
    s = _rng.normal(0, 1, n) * _env(n, 0.0005, 0.004)
    return np.diff(s, prepend=0) * 0.5


def whoosh(dur=0.42, rise=0.55):
    n = int(dur * SR)
    x = _rng.normal(0, 1, n).astype(np.float32)
    t = np.linspace(0, 1, n)
    k = 0.02 + 0.25 * np.sin(np.pi * t) ** 2
    y = _lowpass(x, k)
    env = np.where(t < rise, (t / rise) ** 2, ((1 - t) / (1 - rise)) ** 1.5)
    return y * env * 2.2


def impact():
    n = int(0.6 * SR)
    t = np.arange(n) / SR
    f = 75 * np.exp(-t * 3) + 38
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(n, 0.002, 0.22)
    s[:400] += _rng.normal(0, 0.5, 400) * np.linspace(1, 0, 400)
    return s * 0.9


def chime():
    n = int(0.9 * SR)
    t = np.arange(n) / SR
    s = sum(a * np.sin(2 * np.pi * f * t) for f, a in ((1318.5, 0.5), (1975.5, 0.3), (2637, 0.18)))
    return s * _env(n, 0.003, 0.3) * 0.5


def typing(nkeys=6, gap=0.07):
    out = np.zeros(int((nkeys * gap + 0.05) * SR), np.float32)
    for i in range(nkeys):
        k = tick() * (0.7 + 0.3 * _rng.random())
        a = int(i * gap * SR + _rng.integers(0, 300))
        out[a:a + len(k)] += k[:len(out) - a]
    return out


def riser(dur=0.9):
    n = int(dur * SR)
    t = np.linspace(0, 1, n)
    x = _rng.normal(0, 1, n).astype(np.float32)
    y = _lowpass(x, 0.03 + 0.4 * t ** 2)
    tone = np.sin(2 * np.pi * np.cumsum(300 + 900 * t ** 2) / SR) * 0.15
    return (y * 1.6 + tone) * t ** 1.5


KINDS = {"pop": pop, "tick": tick, "whoosh": whoosh, "impact": impact, "chime": chime,
         "type": typing, "riser": riser}
LEVEL_DB = {"pop": -20, "tick": -24, "whoosh": -22, "impact": -18, "chime": -24, "type": -24, "riser": -24}


def build(events, duration, path):
    """events: [(t, kind)] → stereo wav (SFX jolı)"""
    n = int((duration + 1.0) * SR)
    track = np.zeros(n, np.float32)
    cache = {}
    last = {}
    for t, kind in sorted(events):
        if kind not in KINDS or t < 0 or t > duration:
            continue
        if t - last.get(kind, -9) < 0.09:
            continue
        last[kind] = t
        if kind not in cache or kind in ("pop", "type"):
            cache[kind] = KINDS[kind]() if kind != "pop" else pop(0.9 + 0.25 * _rng.random())
        s = cache[kind] * (10 ** (LEVEL_DB[kind] / 20.0)) / max(1e-6, np.abs(cache[kind]).max())
        a = int(t * SR)
        if kind == "whoosh":
            a = max(0, a - int(0.55 * len(s)))  # whoosh shıńı kesiwge tuwra kelsin
        b = min(n, a + len(s))
        track[a:b] += s[:b - a]
    st = np.stack([track, track], axis=1)
    from .assemble import write_wav
    write_wav(path, st[:int(duration * SR)])


def mix(video, out, duration, voice=None, music=None, sfx=None, music_db=-20, duck=True):
    """video (dawıssız) + dawıs + muzıka (sóylegende páseyedi) + SFX → aqırǵı mp4"""
    ins = ["-i", video]
    chains, labels, idx = [], [], 1
    vi = mi = si = None
    if voice and os.path.isfile(voice):
        ins += ["-i", voice]
        vi = idx
        idx += 1
    if music and os.path.isfile(music):
        ins += ["-stream_loop", "-1", "-i", music]
        mi = idx
        idx += 1
    if sfx and os.path.isfile(sfx):
        ins += ["-i", sfx]
        si = idx
        idx += 1
    if vi is not None:
        if mi is not None and duck:
            chains.append("[%d:a]aresample=%d,aformat=channel_layouts=stereo,asplit=2[v][vk]" % (vi, SR))
        else:
            chains.append("[%d:a]aresample=%d,aformat=channel_layouts=stereo[v]" % (vi, SR))
        labels.append("[v]")
    if mi is not None:
        fade = max(0.0, duration - 1.2)
        chains.append("[%d:a]aresample=%d,aformat=channel_layouts=stereo,atrim=0:%.3f,volume=%ddB,"
                      "afade=t=in:d=0.6,afade=t=out:st=%.3f:d=1.2[m0]" % (mi, SR, duration, music_db, fade))
        if vi is not None and duck:
            chains.append("[m0][vk]sidechaincompress=threshold=0.025:ratio=6:attack=15:release=350:makeup=1[m]")
        else:
            chains.append("[m0]anull[m]")
        labels.append("[m]")
    if si is not None:
        chains.append("[%d:a]aresample=%d,aformat=channel_layouts=stereo[s]" % (si, SR))
        labels.append("[s]")
    cmd = ["ffmpeg", "-y", "-v", "error"] + ins
    if labels:
        # Instagram/TikTok ushın gómskilik: -15 LUFS, pik -1.5 dB
        chains.append("%samix=inputs=%d:duration=longest:normalize=0,loudnorm=I=-15:TP=-1.5:LRA=11,"
                      "aresample=%d,atrim=0:%.3f[a]" % ("".join(labels), len(labels), SR, duration))
        cmd += ["-filter_complex", ";".join(chains), "-map", "0:v", "-map", "[a]", "-c:a", "aac", "-b:a", "192k"]
    else:
        cmd += ["-f", "lavfi", "-i", "anullsrc=r=%d:cl=stereo" % SR, "-map", "0:v", "-map", "%d:a" % idx,
                "-c:a", "aac", "-b:a", "128k", "-shortest"]
    cmd += ["-c:v", "copy", "-movflags", "+faststart", "-t", "%.3f" % duration, out]
    run(cmd)
