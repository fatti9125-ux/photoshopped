"""Shot segmentation + camera-move measurement for a reference clip.
usage: python3 shots.py <clip.mp4> <out_dir> <source_start_seconds>
writes <out_dir>/<ID>_shots.json and <ID>_sheet.jpg (one row per shot: start / mid / end frames)"""
import sys, os, json, subprocess, numpy as np, cv2
from PIL import Image, ImageDraw
clip, out, s0 = sys.argv[1], sys.argv[2], float(sys.argv[3]); os.makedirs(out, exist_ok=True)
cid = os.path.basename(clip)[:3]; W, H = 640, 360; FPS = 30000 / 1001
raw = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-i', clip, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
fr = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3); n = len(fr)
small = np.stack([cv2.resize(cv2.cvtColor(f, cv2.COLOR_RGB2GRAY), (160, 90), interpolation=cv2.INTER_AREA) for f in fr]).astype(np.float32)
luma = small.mean((1, 2))
d = np.r_[0, np.abs(np.diff(small, axis=0)).mean((1, 2))]
hist = [cv2.calcHist([cv2.cvtColor(f, cv2.COLOR_RGB2HSV)], [0, 1], None, [16, 8], [0, 180, 0, 256]) for f in fr[:, ::4, ::4]]
hist = [cv2.normalize(h, h).flatten() for h in hist]
hd = np.r_[0, [cv2.compareHist(hist[i - 1], hist[i], cv2.HISTCMP_BHATTACHARYYA) for i in range(1, n)]]
cuts = [0]
for i in range(1, n):
    loc = np.median(d[max(1, i - 15):i + 15]) + 1e-3
    if (d[i] > 18 and d[i] > 4 * loc) or (hd[i] > 0.35 and d[i] > 8):
        if i - cuts[-1] >= 3: cuts.append(i)
cuts.append(n)
# dark fades: luma dips below 12 inside a shot
def kind_at(i):
    a = luma[max(0, i - 12):i]; b = luma[i:i + 12]
    if len(a) and len(b) and (a.min() < 14 or b.min() < 14): return 'fade/dark'
    if len(a) and len(b) and (a.max() > 245 or b.max() > 245): return 'flash/white'
    return 'cut'
orb = cv2.ORB_create(1500)
def motion(i, j):
    """similarity transform from frame i to j estimated on all matched features (background dominates)"""
    g1, g2 = (cv2.cvtColor(fr[k], cv2.COLOR_RGB2GRAY) for k in (i, j))
    k1, d1 = orb.detectAndCompute(g1, None); k2, d2 = orb.detectAndCompute(g2, None)
    if d1 is None or d2 is None or len(k1) < 20 or len(k2) < 20: return None
    m = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True).match(d1, d2)
    if len(m) < 20: return None
    p1 = np.float32([k1[x.queryIdx].pt for x in m]); p2 = np.float32([k2[x.trainIdx].pt for x in m])
    M, inl = cv2.estimateAffinePartial2D(p1, p2, method=cv2.RANSAC, ransacReprojThreshold=2.0)
    if M is None: return None
    s = float(np.hypot(M[0, 0], M[1, 0])); return dict(scale=round(s, 4), tx=round(float(M[0, 2]), 1), ty=round(float(M[1, 2]), 1), inliers=int(inl.sum()), matches=len(m))
shots = []
for a, b in zip(cuts, cuts[1:]):
    mid = (a + b) // 2; mv = motion(a + 1 if b - a > 3 else a, b - 2 if b - a > 3 else b - 1)
    act = float(d[a + 1:b].mean()) if b - a > 2 else 0.0
    moving = mv is not None and (abs(mv['scale'] - 1) > 0.015 or abs(mv['tx']) > 6 or abs(mv['ty']) > 6) and mv['inliers'] > 40
    shots.append(dict(clip=cid, f0=a, f1=b - 1, t0=round(a / FPS, 3), t1=round(b / FPS, 3), src0=round(s0 + a / FPS, 3), src1=round(s0 + b / FPS, 3),
                      dur=round((b - a) / FPS, 3), enter=kind_at(a) if a else 'start', cam=mv, cam_moving=bool(moving), activity=round(act, 2)))
json.dump(dict(clip=cid, frames=n, shots=shots, luma=[round(float(x), 1) for x in luma], diff=[round(float(x), 2) for x in d]), open(f'{out}/{cid}_shots.json', 'w'))
TW, TH = 320, 180; rows = len(shots)
sh = Image.new('RGB', (TW * 3 + 260, rows * (TH + 4)), 'black'); dr = ImageDraw.Draw(sh)
for r, s in enumerate(shots):
    for c, k in enumerate((s['f0'], (s['f0'] + s['f1']) // 2, s['f1'])):
        sh.paste(Image.fromarray(fr[k]).resize((TW, TH)), (c * TW, r * (TH + 4)))
    cm = s['cam']; txt = f"#{r} {s['t0']:.2f}-{s['t1']:.2f}s\nsrc {s['src0']:.2f}\ndur {s['dur']:.2f}\nin: {s['enter']}\n" + (f"cam s={cm['scale']} tx={cm['tx']} ty={cm['ty']}\ninl {cm['inliers']}/{cm['matches']}" if cm else 'cam n/a') + f"\nMOVE" * s['cam_moving'] + f"\nact {s['activity']}"
    dr.text((TW * 3 + 6, r * (TH + 4) + 4), txt, fill='yellow')
sh.save(f'{out}/{cid}_sheet.jpg', quality=82)
print(cid, n, 'frames', len(shots), 'shots', sum(s['cam_moving'] for s in shots), 'moving')
