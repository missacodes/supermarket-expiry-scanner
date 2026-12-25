"""Find photos that show the same pack twice. By machine only: nobody looks at the photos.
Every pair is compared, on the graphics chip. Likely matches are then checked properly.
"""

import json
import time
from pathlib import Path
from multiprocessing import Pool
import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
E = ROOT / 'Products-Real/evaluation'
A = json.load(open(E / 'annotations.json'))
names = sorted(A)
K = 500


def feat(n):
    cv2.setNumThreads(1)
    im = cv2.imread(str(E / 'images' / n), cv2.IMREAD_GRAYSCALE)
    h, w = im.shape
    s = 640 / max(h, w)
    im = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    k, d = cv2.SIFT_create(K).detectAndCompute(im, None)
    P = np.zeros((K, 2), np.float32)
    D = np.zeros((K, 128), np.float32)
    m = min(K, len(k))
    if m:
        P[:m] = [p.pt for p in k[:m]]
        d = d[:m] / (d[:m].sum(1, keepdims=True) + 1e-7)
        D[:m] = np.sqrt(d)
    return P, D, m


def check(a):
    i, j, _ = a
    pi, di, mi = F[i]
    pj, dj, mj = F[j]
    s = di[:mi] @ dj[:mj].T
    o = np.argsort(-s, 1)[:, :2]
    r = np.arange(mi)
    d1 = 2 - 2 * s[r, o[:, 0]]
    d2 = 2 - 2 * s[r, o[:, 1]]
    g = np.where(d1 < 0.56 * d2)[0]
    if len(g) < 8:
        return (0, i, j)
    H, mask = cv2.findHomography(pi[g], pj[o[g, 0]], cv2.RANSAC, 6.0)
    return (int(mask.sum()) if mask is not None else 0, i, j)


if __name__ == '__main__':
    import torch
    t = time.time()
    with Pool(6) as p:
        F = p.map(feat, names, chunksize=12)
    print(f'read {len(F)} photos in {time.time()-t:.0f}s', flush=True)
    t = time.time()
    D = torch.tensor(np.stack([f[1] for f in F])).half().to('mps')
    N = len(F)
    cand = []
    for i in range(N - 1):
        S = (D[i] @ D[i + 1:].reshape(-1, 128).T).reshape(K, N - 1 - i, K)
        v = S.topk(2, dim=2).values.float()
        g = ((2 - 2 * v[..., 0]) < 0.56 * (2 - 2 * v[..., 1])) & (v[..., 0] > 0.1)
        c = g.sum(0).cpu().numpy()
        cand += [(i, i + 1 + int(j), 0) for j in np.where(c >= 9)[0]]
    print(
        f'compared {N*(N-1)//2} pairs in {time.time()-t:.0f}s, {len(cand)} worth checking',
        flush=True,
    )
    t = time.time()
    R = [check(c) for c in cand]
    exp = [next(x['transcription'] for x in A[n]['ann'] if x['cls'] == 'exp') for n in names]
    out = sorted(
        [(n, names[i], names[j], exp[i], exp[j]) for n, i, j in R if n >= 10], reverse=True
    )
    json.dump(out, open(ROOT / 'work/twins.json', 'w'))
    same = [o[0] for o in out if o[3] == o[4]]
    diff = [o[0] for o in out if o[3] != o[4]]
    b = [10, 12, 15, 20, 30, 50, 100, 1000]
    print(f'checked in {time.time()-t:.0f}s')
    print('edges      ', b)
    print('same date  ', np.histogram(same, b)[0])
    print('other date ', np.histogram(diff, b)[0])
