"""Animation layer for cz3: pose blending with eased key-to-key transitions (overshoot + settle), face keys,
automatic blinks, audio-driven lip-sync (12-viseme set), small accent nods on stressed syllables only."""
import math, wave
import numpy as np
from cz3_char import CAST
from cz3_poses import POSES, FACES

FPS = 24
ARM_DEF = dict(w=(0.10, 0.92, 0.10), pole=(0.25, 0.0, -1.0), palm=(-1.0, 0.0, 0.25), hand='relax')
LEG_DEF = dict(foot=(0.11, 0.0), lift=0.0, pole=(0.15, 0.0, 1.0), toe=(0.12, 0.0, 1.0))
NUM = ('yaw', 'lean', 'side', 'twist', 'hip_roll', 'drop')
TUP = ('head', 'root')


def norm(cid, pose):
    """resolve a pose name / dict into a full, blendable dict (sit -> numeric drop)."""
    if isinstance(pose, str):
        pose = POSES[pose]
    p = {k: 0.0 for k in NUM}
    p['head'] = (0.0, 0.0, 0.0); p['root'] = (0.0, 0.0, 0.0)
    for k, v in pose.items():
        if k in ('armL', 'armR', 'legL', 'legR'):
            continue
        p[k] = v
    c = CAST[cid]
    if pose.get('sit'):
        p['drop'] = c.hip_h - getattr(c, 'seat_h', c.hip_h * 0.58)
    p['drop'] = p.get('drop') or 0.0
    p.pop('sit', None)
    for nm in ('armL', 'armR'):
        a = dict(ARM_DEF); a.update(pose.get(nm, {})); p[nm] = a
    for nm in ('legL', 'legR'):
        a = dict(LEG_DEF); a.update(pose.get(nm, {})); p[nm] = a
    return p


def mix(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def blend(A, B, t):
    out = {}
    for k in NUM:
        out[k] = A[k] + (B[k] - A[k]) * t
    for k in TUP:
        out[k] = mix(A[k], B[k], t)
    for nm in ('armL', 'armR'):
        a, b = A[nm], B[nm]; o = {}
        for k in ('w', 'pole', 'palm'):
            o[k] = mix(a[k], b[k], t)
        if 'wt' in a and 'wt' in b:
            o['wt'] = mix(a['wt'], b['wt'], t)
        elif 'wt' in (b if t > 0.5 else a):
            o['wt'] = (b if t > 0.5 else a)['wt']
        if 'fdir' in a and 'fdir' in b:
            o['fdir'] = mix(a['fdir'], b['fdir'], t)
        elif 'fdir' in (b if t > 0.6 else a):
            o['fdir'] = (b if t > 0.6 else a)['fdir']
        o['hand'] = b['hand'] if t > 0.45 else a['hand']
        pr = (b if t > 0.5 else a).get('prop')
        if pr:
            o['prop'] = pr
        ga, gb = a.get('grip'), b.get('grip')
        if ga and gb:
            o['grip'] = blend_grip(ga, gb, t)
        elif (gb if t > 0.5 else ga):
            o['grip'] = gb if t > 0.5 else ga
        out[nm] = o
    for nm in ('legL', 'legR'):
        a, b = A[nm], B[nm]
        out[nm] = dict(foot=mix(a['foot'], b['foot'], t), lift=a['lift'] + (b['lift'] - a['lift']) * t,
                       pole=mix(a['pole'], b['pole'], t), toe=mix(a['toe'], b['toe'], t))
    return out


def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def blend_grip(a, b, t):
    """V3: interpolate a held-prop controller (position, screen normal, up, hold...) so the hand and the phone move as one."""
    o = {}
    for k in set(a) | set(b):
        x, y = a.get(k), b.get(k)
        if x is None or y is None:
            o[k] = y if t > 0.5 else x
            if o[k] is None:
                o.pop(k)
        elif _num(x) and _num(y):
            o[k] = x + (y - x) * t
        elif isinstance(x, tuple) and isinstance(y, tuple) and len(x) == len(y) and all(_num(q) for q in x + y):
            o[k] = mix(x, y, t)
        else:
            o[k] = y if t > 0.5 else x
    return o


def ease_back(t, s=1.25):
    """ease-in-out with a small overshoot past 1 then settle (snap + settle)."""
    if t <= 0:
        return 0.0
    if t >= 1:
        return 1.0
    if t < 0.5:
        u = 2 * t
        return 0.5 * u * u
    u = 2 * t - 2
    return 1 + 0.5 * (u * u * ((s + 1) * u + s))


def ease_io(t):
    t = min(1, max(0, t)); return t * t * (3 - 2 * t)


def deep_update(p, over):
    p = dict(p)
    for k, v in over.items():
        if k in ('armL', 'armR', 'legL', 'legR'):
            d = dict(p.get(k, {})); d.update(v); p[k] = d
        else:
            p[k] = v
    return p


class Track:
    """keys: list of (t_sec, pose(name|dict), overrides dict, dur_frames, easing)."""

    def __init__(self, cid, keys):
        self.cid = cid
        self.keys = []
        for k in keys:
            t, pose = k[0], k[1]
            over = k[2] if len(k) > 2 else {}
            dur = k[3] if len(k) > 3 else 7
            ez = k[4] if len(k) > 4 else 'back'
            base = POSES[pose] if isinstance(pose, str) else pose
            self.keys.append((t, norm(cid, deep_update(base, over)), dur, ez))

    def at(self, t):
        ks = self.keys
        cur = ks[0][1]
        for i in range(1, len(ks)):
            t0, P, dur, ez = ks[i]
            if t < t0:
                break
            u = (t - t0) * FPS / max(1, dur)
            if u >= 1:
                cur = P
            else:
                e = ease_back(u) if ez == 'back' else ease_io(u)
                cur = blend(cur, P, e)
                break
        return cur


class FaceTrack:
    """keys: (t, face name|dict, overrides). Brows/cheek/jaw blend over 3 frames, eye states switch."""

    def __init__(self, keys, blink_seed=1, blink=True):
        self.keys = []
        for k in keys:
            t, fc = k[0], k[1]
            over = k[2] if len(k) > 2 else {}
            d = dict(FACES[fc]) if isinstance(fc, str) else dict(fc)
            d.update(over)
            self.keys.append((t, d))
        rng = np.random.RandomState(blink_seed)
        self.blinks = []
        t = rng.uniform(0.4, 1.6)
        while blink and t < 200:
            self.blinks.append(t)
            if rng.rand() < 0.15:
                self.blinks.append(t + 0.38)
            t += rng.uniform(2.2, 4.2)

    def at(self, t):
        prev, cur, tc = None, self.keys[0][1], self.keys[0][0]
        for tk, d in self.keys:
            if t >= tk:
                prev, cur, tc = cur, d, tk
        F = dict(cur)
        if prev is not None:
            u = min(1.0, (t - tc) * FPS / 3.0)
            for k in ('cheek', 'jaw'):
                F[k] = prev.get(k, 0.0) + (cur.get(k, 0.0) - prev.get(k, 0.0)) * u
            pb = prev.get('brows', (0, 0, 0)); cb = cur.get('brows', (0, 0, 0))
            F['brows'] = tuple(a + (b - a) * u for a, b in zip(pb, cb))
        # blink: 4 frames  half / closed / closed / half
        if F.get('eyes', 'open') in ('open', 'wide', 'half', 'squint', 'angry', 'sad', 'tiny', 'sleepy'):
            for b in self.blinks:
                fr = (t - b) * FPS
                if 0 <= fr < 4:
                    F['eyes'] = 'half' if fr < 1 or fr >= 3 else 'closed'
                    break
        return F


# ---------------------------------------------------------------- lip-sync from audio
def load_wav(path):
    w = wave.open(path); sr = w.getframerate(); n = w.getnframes()
    x = np.frombuffer(w.readframes(n), np.int16).astype(np.float32) / 32768.0
    if w.getnchannels() > 1:
        x = x.reshape(-1, w.getnchannels()).mean(1)
    return x, sr


class LipSync:
    """viseme per frame from energy + spectral balance; holds >= 2 frames; closes on pauses; MBP on hard onsets."""

    def __init__(self, path, t0=0.0, t1=None):
        x, sr = load_wav(path)
        hop = sr // FPS
        nf = len(x) // hop
        E = np.zeros(nf); C = np.zeros(nf); Z = np.zeros(nf)
        win = np.hanning(hop * 2)
        fr = np.fft.rfftfreq(hop * 2, 1 / sr)
        for i in range(nf):
            seg = x[max(0, i * hop - hop // 2): i * hop + hop + hop // 2]
            if len(seg) < hop * 2:
                seg = np.pad(seg, (0, hop * 2 - len(seg)))
            seg = seg[:hop * 2]
            E[i] = np.sqrt(np.mean(seg ** 2))
            sp = np.abs(np.fft.rfft(seg * win))
            lo = sp[(fr > 150) & (fr < 900)].sum(); mid = sp[(fr > 900) & (fr < 2500)].sum(); hi = sp[(fr > 3000) & (fr < 8000)].sum()
            C[i] = mid / (lo + 1e-6); Z[i] = hi / (lo + mid + 1e-6)
        En = E / (np.percentile(E, 97) + 1e-9)
        self.E = En
        vis = []
        for i in range(nf):
            e = En[i]
            if e < 0.07:
                v = 'rest'
            elif Z[i] > 0.55 and e < 0.45:
                v = 'fv' if Z[i] > 0.9 else 'e'
            elif e < 0.22:
                v = 'small'
            elif C[i] < 0.35:
                v = 'o' if e > 0.45 else 'u'
            elif C[i] > 0.9:
                v = 'e'
            else:
                v = 'a'
            if e > 0.75 and v == 'a':
                v = 'a'
            vis.append(v)
        # hard onset after silence -> one MBP frame before the open shape
        for i in range(1, nf):
            if vis[i] != 'rest' and En[i - 1] < 0.05 and En[i] > 0.3:
                vis[i - 1] = 'mbp'
        # enforce min hold of 2 frames
        out = list(vis)
        i = 0
        while i < nf:
            j = i + 1
            if j < nf and out[j] != out[i]:
                out[j] = out[i]
                i += 2
            else:
                i += 1
        self.vis = out
        # stressed syllable onsets (for small accent nods)
        sm = np.convolve(En, np.ones(3) / 3, 'same')
        self.accents = [i / FPS for i in range(2, nf - 1) if sm[i] > 0.6 and sm[i] > sm[i - 1] and sm[i] >= sm[i + 1] and sm[i] - sm[max(0, i - 4)] > 0.35]

    def mouth(self, t):
        i = int(round(t * FPS))
        return self.vis[i] if 0 <= i < len(self.vis) else 'rest'

    def energy(self, t):
        i = int(round(t * FPS))
        return self.E[i] if 0 <= i < len(self.E) else 0.0

    def nod(self, t):
        """small head pitch accent (deg) decaying after each stressed onset."""
        v = 0.0
        for a in self.accents:
            d = t - a
            if 0 <= d < 0.5:
                v += 3.2 * math.sin(math.pi * min(1, d / 0.12) / 2) * math.exp(-d / 0.16)
            if a > t:
                break
        return v
