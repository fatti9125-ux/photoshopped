"""Put a character's face pack on another drawing of the same character (seated, holding something, ...).

The pack (face_pack.py) is cut from the Silent_Straight drawing. Other pose drawings show the same face at another
size / place (and sometimes a small tilt). The face region of the standing drawing (both eyes + mouth) is matched on
the pose drawing over scale x rotation x position; every eye and mouth layer is then resampled with that transform
and saved with positions in the pose drawing's coordinates — so Face2 (lid blink from the drawing's own eye) and
LipSet (own-lips mouths) work on the pose exactly as on the standing drawing.

usage: python3 face_register.py standing.png face_dir pose.png out_dir
"""
import sys, os, json, glob
import numpy as np, cv2
from PIL import Image


def _gray(rgba):
    a = rgba[..., 3:4].astype(np.float32) / 255
    g = cv2.cvtColor(rgba[..., :3], cv2.COLOR_RGB2GRAY).astype(np.float32)
    return g * a[..., 0] + 128 * (1 - a[..., 0])


def register(stand, face_dir, pose):
    m = json.load(open(f'{face_dir}/face.json'))
    boxes = []
    for k, (x, y) in list(m['eyes'].items()) + list(m['mouths'].items()):
        nm = f'eye_{k}' if k in m['eyes'] else f'mouth_{k}'
        h, w = Image.open(f'{face_dir}/{nm}.png').size[::-1]
        boxes.append((x, y, x + w, y + h))
    b = np.array(boxes); x0, y0 = b[:, 0].min() - 24, b[:, 1].min() - 30
    x1, y1 = b[:, 2].max() + 24, b[:, 3].max() + 16
    tpl = _gray(stand[y0:y1, x0:x1])
    tgt = _gray(pose)
    tgt_top = tgt[:int(tgt.shape[0] * 0.45)]                  # the face is in the upper part of every pose
    best = (-1, None)
    for deg in np.arange(-8, 8.1, 2.0):
        for s in np.arange(0.80, 1.40, 0.02):
            M = cv2.getRotationMatrix2D(((x1 - x0) / 2, (y1 - y0) / 2), deg, s)
            W, H = int((x1 - x0) * s), int((y1 - y0) * s)
            M[:, 2] += [(W - (x1 - x0)) / 2, (H - (y1 - y0)) / 2]
            t = cv2.warpAffine(tpl, M, (W, H), borderValue=128)
            if t.shape[0] >= tgt_top.shape[0] or t.shape[1] >= tgt_top.shape[1]: continue
            r = cv2.matchTemplate(tgt_top, t, cv2.TM_CCOEFF_NORMED)
            _, v, _, loc = cv2.minMaxLoc(r)
            if v > best[0]: best = (v, (deg, s, loc, M))
    v, (deg, s, loc, M) = best
    # refine scale/angle finely around the coarse best
    for d2 in np.arange(deg - 1.5, deg + 1.6, 0.5):
        for s2 in np.arange(s - 0.02, s + 0.021, 0.005):
            M2 = cv2.getRotationMatrix2D(((x1 - x0) / 2, (y1 - y0) / 2), d2, s2)
            W, H = int((x1 - x0) * s2), int((y1 - y0) * s2)
            M2[:, 2] += [(W - (x1 - x0)) / 2, (H - (y1 - y0)) / 2]
            t = cv2.warpAffine(tpl, M2, (W, H), borderValue=128)
            r = cv2.matchTemplate(tgt_top, t, cv2.TM_CCOEFF_NORMED)
            _, v2, _, loc2 = cv2.minMaxLoc(r)
            if v2 > v: v, deg, s, loc, M = v2, d2, s2, loc2, M2
    # full map: standing sprite coords -> pose coords
    A = np.vstack([M, [0, 0, 1]]) @ np.array([[1, 0, -x0], [0, 1, -y0], [0, 0, 1]], np.float64)
    A[:2, 2] += loc
    return A[:2], v, deg, s


def write_pack(face_dir, A, pose_shape, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    m = json.load(open(f'{face_dir}/face.json')); out = {'eyes': {}, 'mouths': {}}
    for grp, pre in (('eyes', 'eye_'), ('mouths', 'mouth_')):
        for k, (x, y) in m[grp].items():
            im = np.array(Image.open(f'{face_dir}/{pre}{k}.png').convert('RGBA'))
            h, w = im.shape[:2]
            corners = np.array([[x, y, 1], [x + w, y, 1], [x, y + h, 1], [x + w, y + h, 1]], np.float64) @ A.T
            X0, Y0 = np.floor(corners.min(0)).astype(int) - 2
            X1, Y1 = np.ceil(corners.max(0)).astype(int) + 2
            L = A.copy(); L[:, 2] += A[:, :2] @ [x, y] - [X0, Y0]
            pm = im.astype(np.float32); pm[..., :3] *= pm[..., 3:4] / 255
            r = cv2.warpAffine(pm, L, (X1 - X0, Y1 - Y0), flags=cv2.INTER_CUBIC, borderValue=0).clip(0, 255)
            r[..., :3] = np.where(r[..., 3:4] > 1e-3, r[..., :3] / np.maximum(r[..., 3:4] / 255, 1e-3), 0)
            Image.fromarray(r.clip(0, 255).astype(np.uint8), 'RGBA').save(f'{out_dir}/{pre}{k}.png')
            out[grp][k] = [int(X0), int(Y0)]
    json.dump(out, open(f'{out_dir}/face.json', 'w'), indent=1)


if __name__ == '__main__':
    st, fd, po, od = sys.argv[1:5]
    stand = np.array(Image.open(st).convert('RGBA')); pose = np.array(Image.open(po).convert('RGBA'))
    A, v, deg, s = register(stand, fd, pose)
    print(f'match {v:.3f}  angle {deg:.1f}  scale {s:.3f}')
    write_pack(fd, A, pose.shape, od)
