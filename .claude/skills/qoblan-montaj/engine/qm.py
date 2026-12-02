#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Qoblan Montaj — Reels montaj dvijogı (avtor: Qoblan Sherniyazov).

Buyrıqlar (proekt papkasınan, ol jerde kirish/ eskiz/ tayar/ bar):
  setup | check | looks
  new NAME --type talking|voiceover|motion|podcast [--look L] [--lang kk] [--text t.txt]
           [--voice v.m4a] [--music m.mp3] [--cta SÓZ] [fayllar...]
  cuts NAME [--gap 0.35] [--keep-retakes] [--range 120.5-170]   pauza/dubl kesiwler
  find NAME                                                     uzın videonıń teksti (podkast)
  assemble NAME [--reframe auto|face|fit|split|cover]           9:16 video + dawıs + sózler
  plan NAME [--look L] [--cta SÓZ]                              dáslepki montaj.json
  preview NAME [--t 1.2 3.4 ...]                                eskiz + tekseriw
  render NAME [--max-mb 90]                                     tayar video → tayar/
  cover NAME --t 3.2 --title "Montaj *10 minutta*" [--word SÓZ] [--tag "1-sabaq"]
"""
import argparse
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from qmlib import core  # noqa: E402
from qmlib.core import KIRISH, TYPES, die, ensure_dirs, jload, kind_of, path_in, say, work  # noqa: E402

PIP = ["numpy", "opencv-python-headless", "pillow", "faster-whisper", "fonttools"]
# Jańa Linux'ta ulıwma Python'ǵa pip ruxsat etilmewi múmkin (PEP 668) — onda óz venv'imiz
VENV = os.path.join(core.CACHE, "venv")
VENV_PY = os.path.join(VENV, "Scripts" if os.name == "nt" else "bin", "python.exe" if os.name == "nt" else "python")


def use_venv():
    """paketler joq, al venv bar bolsa — qm.py ni sol venv penen qaytadan iske túsiriw"""
    if os.path.isfile(VENV_PY) and os.path.abspath(sys.executable) != os.path.abspath(VENV_PY):
        os.execv(VENV_PY, [VENV_PY] + sys.argv)


def missing():
    out = []
    for mod, pkg in (("numpy", "numpy"), ("cv2", "opencv-python-headless"), ("PIL", "pillow"),
                     ("faster_whisper", "faster-whisper"), ("fontTools", "fonttools")):
        try:
            __import__(mod)
        except ImportError:
            out.append(pkg)
    return out


def cmd_setup(a):
    miss = missing()
    if miss:
        use_venv()
        say("ornatılıp atır: " + ", ".join(miss))
        rc = subprocess.call([sys.executable, "-m", "pip", "install", "-q", "--disable-pip-version-check"] + miss)
        if rc != 0 and os.path.abspath(sys.executable) == os.path.abspath(VENV_PY):
            die("paketler ornatılmadı (internet? Orta sazlawlarında tarmaqqa kiriw «Full» bolıwı kerek)")
        if rc != 0:
            say("ulıwma Python'ǵa ornatıw bolmadı — bólek venv jasalıp atır: %s" % VENV)
            subprocess.call([sys.executable, "-m", "venv", "--system-site-packages", VENV])
            if not os.path.isfile(VENV_PY):
                die("venv jasalmadı (Linux: apt-get install -y python3-venv)")
            subprocess.call([VENV_PY, "-m", "pip", "install", "-q", "--disable-pip-version-check"] + PIP)
            os.execv(VENV_PY, [VENV_PY] + sys.argv)
    from qmlib import vision
    try:
        vision.fetch_models()
    except Exception as e:
        say("DIQQAT: modeller júklenbedi (%s) — júz/adam tabılmaydı, qalǵanı isleydi" % e)
    cmd_check(a)


def cmd_check(a):
    ok = True
    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            say("✗ %s joq (Linux: apt-get install -y ffmpeg)" % tool)
            ok = False
    miss = missing()
    if miss:
        say("✗ Python paketleri joq: %s → qm.py setup" % ", ".join(miss))
        ok = False
    else:
        from qmlib import text as T, vision
        say("✓ paketler")
        say(("✓" if vision.models_ok() else "✗") + " júz/adam modelleri" + ("" if vision.models_ok() else " → qm.py setup"))
        for role in ("black", "medium", "serif"):
            say("✓ shrift %s: %s" % (role, os.path.basename(T.font_path(role, "Ǵǵ ıń áóú"))))
    say("TAYAR" if ok else "JETISPEYDI")
    if not ok:
        sys.exit(1)


def cmd_looks(a):
    from qmlib import looks
    for k in looks.names():
        L = looks.get(k)
        say("%-8s %-18s akcent %s, subtitr %s" % (k, L["title"], L["accent"], L["caption"]))


def cmd_new(a):
    ensure_dirs()
    from qmlib import looks
    if a.type not in TYPES:
        die("túr: " + ", ".join(TYPES))
    files = a.files or sorted(os.path.join(KIRISH, f) for f in os.listdir(path_in(KIRISH)) if not f.startswith("."))
    sources, voice, music = [], a.voice, a.music
    for f in files:
        if not os.path.isfile(f):
            die("fayl joq: %s" % f)
        k = kind_of(f)
        low = os.path.basename(f).lower()
        if k == "audio":
            if any(x in low for x in ("music", "muzik", "muzyk", "muz")) and not music:
                music = f
            elif not voice and a.type == "voiceover":
                voice = f
            elif not music:
                music = f
            continue
        if f in (voice, music):
            continue
        sources.append(dict(file=f, kind=k))
    if a.type == "voiceover" and not voice:
        vids = [s for s in sources if s["kind"] == "video"]
        if not vids:
            die("voiceover ushın dawıs faylı kerek (--voice)")
        voice = vids[0]["file"]
        say("dawıs faylı berilmedi — %s videosınıń dawısı alındı" % voice)
    if a.type in ("talking", "podcast") and not any(s["kind"] == "video" for s in sources):
        die("kirish/ papkasında video joq")
    look = a.look or looks.DEFAULT_LOOK[a.type]
    looks.get(look)
    os.makedirs(work(a.name), exist_ok=True)
    text = None
    if a.text:
        text = work(a.name, "text.txt")
        shutil.copyfile(a.text, text)
    prompt = None
    if text:
        with open(text, encoding="utf-8") as f:
            prompt = f.read().replace("*", "")
    p = dict(name=a.name, type=a.type, look=look, lang=a.lang, model=a.model, text=text, prompt=prompt,
             sources=sources, voice=voice, music=music, cta=a.cta, reframe=a.reframe)
    core.save_project(p)
    say("proekt: %s (%s, look %s), fayllar: %d%s%s" % (a.name, a.type, look, len(sources),
        ", dawıs: " + voice if voice else "", ", muzıka: " + music if music else ""))


def cmd_cuts(a):
    from qmlib import assemble
    p = core.project(a.name)
    if p["type"] == "motion":
        die("motion túrinde kesiw joq")
    rng = None
    if a.range:
        lo, hi = [float(x) for x in a.range.split("-")]
        rng = (lo, hi)
    segs, dropped = assemble.make_cuts(p, gap=a.gap, retakes=not a.keep_retakes, rng=rng)
    total = sum(s["out"] - s["in"] for s in segs)
    for s in segs:
        say("#%d %s %.2f–%.2f «%s»" % (s["id"], os.path.basename(s["file"]), s["in"], s["out"], s["text"][:70]))
    for d in dropped:
        say("  ✗ alıp taslandı (qaytalanǵan dubl) %s %.1f s «%s»" % (os.path.basename(d["file"]), d["s"], d["text"][:60]))
    say("bólekler: %d, uzınlıǵı %.1f s → %s" % (len(segs), total, work(a.name, "cuts.json")))


def cmd_find(a):
    from qmlib import speech
    p = core.project(a.name)
    f = [s["file"] for s in p["sources"] if s["kind"] == "video"][0]
    words = speech.transcribe(a.name, f, p.get("lang"), p.get("model", "small"), p.get("prompt"))
    for ph in speech.phrases(words, gap=0.8):
        say("[%7.1f–%7.1f] %s" % (ph[0]["s"], ph[-1]["e"], " ".join(w["w"] for w in ph)))


def cmd_assemble(a):
    from qmlib import assemble
    p = core.project(a.name)
    assemble.assemble(p, reframe=a.reframe)


def cmd_plan(a):
    from qmlib import plan
    p = core.project(a.name)
    if a.look:
        p["look"] = a.look
        core.save_project(p)
    plan.draft(p, a.look, a.cta or p.get("cta"))


def cmd_preview(a):
    from qmlib import render
    p = core.project(a.name)
    render.preview(p, jload(work(a.name, "montaj.json")), a.t)


def cmd_render(a):
    from qmlib import render
    p = core.project(a.name)
    render.render(p, jload(work(a.name, "montaj.json")), max_mb=a.max_mb)


def cmd_cover(a):
    from qmlib import render
    p = core.project(a.name)
    render.cover(p, jload(work(a.name, "montaj.json"), default={}), a.t, a.title, a.word, a.tag)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    ap = argparse.ArgumentParser(description="Qoblan Montaj")
    sp = ap.add_subparsers(dest="cmd")
    sp.add_parser("setup")
    sp.add_parser("check")
    sp.add_parser("looks")
    p = sp.add_parser("new")
    p.add_argument("name")
    p.add_argument("files", nargs="*")
    p.add_argument("--type", required=True)
    p.add_argument("--look")
    p.add_argument("--lang", default="kk")
    p.add_argument("--model", default="small")
    p.add_argument("--text")
    p.add_argument("--voice")
    p.add_argument("--music")
    p.add_argument("--cta")
    p.add_argument("--reframe", default="auto")
    p = sp.add_parser("cuts")
    p.add_argument("name")
    p.add_argument("--gap", type=float, default=0.35)
    p.add_argument("--keep-retakes", action="store_true")
    p.add_argument("--range")
    p = sp.add_parser("find")
    p.add_argument("name")
    p = sp.add_parser("assemble")
    p.add_argument("name")
    p.add_argument("--reframe")
    p = sp.add_parser("plan")
    p.add_argument("name")
    p.add_argument("--look")
    p.add_argument("--cta")
    p = sp.add_parser("preview")
    p.add_argument("name")
    p.add_argument("--t", type=float, nargs="*")
    p = sp.add_parser("render")
    p.add_argument("name")
    p.add_argument("--max-mb", type=float)
    p = sp.add_parser("cover")
    p.add_argument("name")
    p.add_argument("--t", type=float, default=1.0)
    p.add_argument("--title", required=True)
    p.add_argument("--word")
    p.add_argument("--tag")
    a = ap.parse_args()
    fn = {"setup": cmd_setup, "check": cmd_check, "looks": cmd_looks, "new": cmd_new, "cuts": cmd_cuts,
          "find": cmd_find, "assemble": cmd_assemble, "plan": cmd_plan, "preview": cmd_preview,
          "render": cmd_render, "cover": cmd_cover}.get(a.cmd)
    if not fn:
        ap.print_help()
        sys.exit(1)
    if a.cmd != "setup" and missing():
        use_venv()
        if a.cmd not in ("check", "looks"):
            die("Python paketleri joq — aldın `python3 %s setup`" % os.path.abspath(__file__))
    fn(a)


if __name__ == "__main__":
    main()
