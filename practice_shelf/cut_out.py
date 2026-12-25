"""Cut a pack out of its photo: no hand, no background.
Two things must both agree that a dot belongs to the pack:
  1. the Mac's own "lift the subject" mask (removes the shop behind it)
  2. an outline traced by eye (removes the hand holding it)
Then it is straightened, so it stands upright on a shelf.
"""

import json
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageOps

HERE = Path(__file__).resolve().parent
# practice packs, then the final test's
TRACES = {
    n: t
    for f in ('traces.json', 'traces_final.json')
    if (HERE / f).exists()
    for n, t in json.load(open(HERE / f)).items()
}


def cut_out(name, photo_dir, mask_dir, trim=2.0):
    t = TRACES[name]
    im = np.asarray(
        ImageOps.exif_transpose(Image.open(Path(photo_dir) / f'{name}.jpg')).convert('RGB')
    ).astype(np.float32)
    h, w = im.shape[:2]
    subject = np.zeros((h, w), np.float32)
    for f in Path(mask_dir).glob(f'{name}.subject*.png'):
        subject = np.maximum(
            subject,
            np.asarray(Image.open(f).convert('L').resize((w, h), Image.BILINEAR), np.float32) / 255,
        )
    # the Mac's mask misses part of this pack: trust the outline alone
    if t.get('by_eye'):
        subject[:] = 1
    k = 4
    big = np.zeros((h * k, w * k), np.uint8)
    cv2.fillPoly(big, [np.int32(np.round(np.float32(t['outline']) * k))], 255)
    big = cv2.erode(big, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(trim * k) | 1,) * 2))
    traced = cv2.resize(big, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    body = np.clip((subject - .5) * 4 + .5, 0, 1)  # firm up soft or see-through edges
    n, lab, st, _ = cv2.connectedComponentsWithStats((body * traced > .5).astype(np.uint8))
    keep = (lab == 1 + np.argmax(st[1:, 4])).astype(np.uint8)  # one piece only
    keep = cv2.morphologyEx(keep, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))
    cs, _ = cv2.findContours(keep, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    # no holes
    solid = np.zeros_like(keep)
    cv2.drawContours(solid, cs, -1, 1, -1)
    # except a real one, like a handle, or where a finger showed
    for spot in t.get('holes', []) + t.get('fingers', []):
        cv2.fillPoly(solid, [np.int32(np.round(spot))], 0)
    alpha = np.minimum(cv2.GaussianBlur(solid.astype(np.float32), (0, 0), .8), traced)
    # colours weighted by alpha: no dark fringe
    rgba = np.dstack([im * alpha[..., None], alpha * 255])
    M = np.eye(3, dtype=np.float64)
    if 'straighten' in t:
        q = np.float32(t['straighten'])
        W = (np.linalg.norm(q[1] - q[0]) + np.linalg.norm(q[2] - q[3])) / 2
        H = (np.linalg.norm(q[3] - q[0]) + np.linalg.norm(q[2] - q[1])) / 2
        M = cv2.getPerspectiveTransform(q, np.float32([[0, 0], [W, 0], [W, H], [0, H]]))
    # lean it back upright
    if 'turn' in t:
        a = np.deg2rad(t['turn'])
        M = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]]) @ M
    M = np.diag([t['scale'], t['scale'], 1]) @ M
    ys, xs = np.where(alpha > .5)
    hull = cv2.convexHull(np.float32(np.stack([xs, ys], 1))).reshape(-1, 1, 2)
    p = cv2.perspectiveTransform(hull, M).reshape(-1, 2)
    lo = p.min(0) - 2
    W, H = np.ceil(p.max(0) - lo + 2).astype(int)
    M = np.array([[1, 0, -lo[0]], [0, 1, -lo[1]], [0, 0, 1]]) @ M
    small = rgba
    S = np.eye(3)
    if t['scale'] < .9:  # shrink first, so small print stays clean
        size = (round(w * t['scale']), round(h * t['scale']))
        small = cv2.resize(rgba, size, interpolation=cv2.INTER_AREA)
        S = np.diag([w / size[0], h / size[1], 1])
    out = cv2.warpPerspective(small, M @ S, (int(W), int(H)), flags=cv2.INTER_CUBIC)
    a = np.clip(out[..., 3:] / 255, 0, 1)
    rgb = np.where(a > .02, out[..., :3] / np.maximum(a, .02), 0)
    return np.clip(np.dstack([rgb, a[..., 0] * 255]), 0, 255).astype(np.uint8), M
