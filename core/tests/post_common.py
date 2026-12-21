"""Utilitas tes pascarender: baca frame PNG f_0001.png.. dari folder render, proyeksi kamera dari qc/scene_data.json."""
import os, math, glob
import numpy as np
from PIL import Image

def frames_dir(ep, arg=None):
    return os.path.abspath(arg or os.path.join(ep, 'render', 'frames'))

def frame_path(d, f): return os.path.join(d, f'f_{f:04d}.png')

def load(d, f, size=None, gray=False):
    im = Image.open(frame_path(d, f)).convert('L' if gray else 'RGB')
    if size: im = im.resize(size, Image.BILINEAR)
    return np.asarray(im, dtype=np.float32)

def available(d): return sorted(int(os.path.basename(p)[2:6]) for p in glob.glob(os.path.join(d, 'f_[0-9][0-9][0-9][0-9].png')))

def _qrot(q, v):  # q = (w,x,y,z)
    w, x, y, z = q; vx, vy, vz = v
    tx = 2 * (y * vz - z * vy); ty = 2 * (z * vx - x * vz); tz = 2 * (x * vy - y * vx)
    return (vx + w * tx + y * tz - z * ty, vy + w * ty + z * tx - x * tz, vz + w * tz + x * ty - y * tx)

def project(cam, p, W=1080, H=1920):
    """Titik dunia -> piksel (x, y, kedalaman). Kamera Blender: lensa mm, sensor 36 mm pada sisi terpanjang (AUTO)."""
    w, x, y, z = cam['quat']; inv = (w, -x, -y, -z)
    d = _qrot(inv, tuple(p[i] - cam['pos'][i] for i in range(3)))
    if d[2] >= -1e-3: return None
    fpx = cam['lens'] / 36.0 * max(W, H)
    return (W / 2 + fpx * d[0] / -d[2], H / 2 - fpx * d[1] / -d[2], -d[2])
