# -*- coding: utf-8 -*-
"""Júz (OpenCV YuNet) hám adam maskası (OpenCV PP-HumanSeg). Modeller ~/.cache/qoblan-montaj ishinde."""
import os
import subprocess
import urllib.request

import numpy as np

from .core import CACHE, FPS, H, W, jsave, jload, say

_ZOO = "https://github.com/opencv/opencv_zoo/raw/main/models/"
MODELS = {
    "face": ("face_detection_yunet_2023mar.onnx", _ZOO + "face_detection_yunet/face_detection_yunet_2023mar.onnx"),
    "seg": ("human_segmentation_pphumanseg_2023mar.onnx",
            _ZOO + "human_segmentation_pphumanseg/human_segmentation_pphumanseg_2023mar.onnx"),
}


def model_path(key):
    return os.path.join(CACHE, MODELS[key][0])


def fetch_models():
    os.makedirs(CACHE, exist_ok=True)
    for key, (fname, url) in MODELS.items():
        p = os.path.join(CACHE, fname)
        if os.path.isfile(p) and os.path.getsize(p) > 50000:
            continue
        say("model júklenip atır: %s" % fname)
        urllib.request.urlretrieve(url, p + ".part")
        if os.path.getsize(p + ".part") < 50000:
            os.remove(p + ".part")
            raise RuntimeError("model durıs júklenbedi: " + url)
        os.replace(p + ".part", p)


def models_ok():
    return all(os.path.isfile(model_path(k)) for k in MODELS)


class Faces:
    def __init__(self):
        import cv2
        self.cv2 = cv2
        self.det = cv2.FaceDetectorYN.create(model_path("face"), "", (320, 320), 0.6, 0.3, 20)

    def detect(self, rgb):
        """[(x, y, w, h, score)] rgb koordinatlarında, úlkeninen kishisine"""
        cv2 = self.cv2
        h, w = rgb.shape[:2]
        k = min(1.0, 640.0 / max(w, h))
        img = cv2.resize(rgb, (int(w * k), int(h * k))) if k < 1 else rgb
        bgr = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
        self.det.setInputSize((bgr.shape[1], bgr.shape[0]))
        _, faces = self.det.detect(bgr)
        out = []
        if faces is not None:
            for f in faces:
                x, y, fw, fh, sc = float(f[0]), float(f[1]), float(f[2]), float(f[3]), float(f[-1])
                out.append((x / k, y / k, fw / k, fh / k, sc))
        out.sort(key=lambda b: -b[2] * b[3])
        return out


class Seg:
    """adam maskası 0…1 (1 = adam). Waqıt boyınsha jumsartıladı."""

    def __init__(self):
        import cv2
        self.cv2 = cv2
        self.net = cv2.dnn.readNet(model_path("seg"))
        self.prev = None

    def mask(self, rgb, smooth=True):
        cv2 = self.cv2
        h, w = rgb.shape[:2]
        x = cv2.resize(rgb, (192, 192), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
        x = (x - 0.5) / 0.5
        self.net.setInput(cv2.dnn.blobFromImage(x))
        out = self.net.forward()[0]
        e = np.exp(out - out.max(axis=0, keepdims=True))
        p = (e[1] / e.sum(axis=0)).astype(np.float32)
        p = np.clip((p - 0.3) / 0.4, 0, 1)
        if smooth and self.prev is not None:
            p = 0.65 * p + 0.35 * self.prev
        self.prev = p
        m = cv2.resize(p, (w, h), interpolation=cv2.INTER_LINEAR)
        return cv2.GaussianBlur(m, (0, 0), 2.0)


def read_frames(path, w, h, fps=None, start=None, dur=None):
    """ffmpeg arqalı kadrlar (RGB) generatorı"""
    cmd = ["ffmpeg", "-v", "error"]
    if start is not None:
        cmd += ["-ss", "%.3f" % start]
    cmd += ["-i", path]
    if dur is not None:
        cmd += ["-t", "%.3f" % dur]
    vf = "scale=%d:%d:force_original_aspect_ratio=disable" % (w, h)
    if fps:
        vf = "fps=%g," % fps + vf
    cmd += ["-an", "-vf", vf, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    n = w * h * 3
    try:
        while True:
            buf = p.stdout.read(n)
            if len(buf) < n:
                break
            yield np.frombuffer(buf, np.uint8).reshape(h, w, 3)
    finally:
        p.stdout.close()
        p.wait()


def track_faces(out_path, base, rate=5.0):
    """tayar base.mp4 boyınsha júzler (kadr koordinatlarında, 1080x1920) → faces.json"""
    if not models_ok():
        say("júz modeli joq — júz tabılmaydı (qm.py setup)")
        jsave(out_path, dict(rate=rate, samples=[]))
        return
    det, seg = Faces(), Seg()
    sw, sh = W // 3, H // 3
    samples = []
    for i, fr in enumerate(read_frames(base, sw, sh, fps=rate)):
        fs = det.detect(fr)
        ht = -1.0
        if fs:  # bas tóbesi (shash penen) — adam maskası boyınsha, júz qutısınıń ústinen izlenedi
            x, y, w, h = fs[0][:4]
            m = seg.mask(fr, smooth=False)
            c0, c1 = int(max(0, x + 0.25 * w)), int(min(sw, x + 0.75 * w))
            r0, r1 = int(max(0, y - 1.3 * h)), int(max(1, y))
            if c1 > c0 and r1 > r0:
                rows = np.where(m[r0:r1, c0:c1].mean(axis=1) > 0.5)[0]
                ht = float(r0 + rows[0]) if len(rows) else -1.0
        samples.append(dict(t=round(i / rate, 3), f=[[round(v * 3, 1) for v in b[:4]] + [round(b[4], 2)]
                                                     for b in fs[:3]], ht=round(ht * 3, 1) if ht >= 0 else -1))
    jsave(out_path, dict(rate=rate, samples=samples))
    found = sum(1 for s in samples if s["f"])
    say("júz: %d kadrdıń %d-inde tabıldı" % (len(samples), found))


class FaceTrack:
    def __init__(self, path):
        d = jload(path, default=dict(rate=5.0, samples=[]))
        self.rate = d.get("rate", 5.0)
        self.s = d.get("samples", [])

    def at(self, t, win=0.3):
        """t waqıttaǵı tiykarǵı júz: dict(x0,y0,x1,y1,cx,cy,w,h, top=bas tóbesi, chin) yamasa None"""
        near = [s for s in self.s if abs(s["t"] - t) <= win and s["f"]]
        if not near:
            near = [s for s in self.s if abs(s["t"] - t) <= 1.2 and s["f"]]
        if not near:
            return None
        a = np.median(np.array([s["f"][0] for s in near], np.float32), axis=0)
        x, y, w, h = [float(v) for v in a[:4]]
        hts = [s.get("ht", -1) for s in near if s.get("ht", -1) >= 0]
        top = float(np.median(hts)) if hts else y - 0.35 * h
        # maska kreslonı yamasa qara fondı da «adam» dep alıwı múmkin — aqılǵa say shekte uslaymız
        top = min(max(top, y - 0.42 * h), y - 0.15 * h)
        return dict(x0=x, y0=y, x1=x + w, y1=y + h, cx=x + w / 2, cy=y + h / 2, w=w, h=h,
                    top=top, chin=y + 1.02 * h)

    def span(self, t0, t1):
        """aralıqtaǵı eń joqarı bas tóbesi hám eń tómen iyek (orın tańlaw ushın)"""
        fs = [self.at(t0 + (t1 - t0) * k / 4.0) for k in range(5)]
        fs = [f for f in fs if f]
        if not fs:
            return None
        return dict(top=min(f["top"] for f in fs), chin=max(f["chin"] for f in fs),
                    x0=min(f["x0"] for f in fs), x1=max(f["x1"] for f in fs),
                    cx=float(np.mean([f["cx"] for f in fs])), cy=float(np.mean([f["cy"] for f in fs])),
                    w=float(np.mean([f["w"] for f in fs])), h=float(np.mean([f["h"] for f in fs])))


__all__ = ["Faces", "Seg", "FaceTrack", "fetch_models", "models_ok", "read_frames", "track_faces", "FPS"]
