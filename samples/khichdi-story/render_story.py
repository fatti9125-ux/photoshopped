"""Render a stretch of the Khichdi story with the sheet characters on the supplied backgrounds.

Quality rules: characters are sampled directly from the native 8K cut-outs (Lanczos, premultiplied alpha), backgrounds
from the 4K plates, sub-pixel camera, original drawn lips at rest, audio-driven mouth sprites, own-eye blinks.

Usage: python3 render_story.py <shots_module> <out.mp4> [--frames a:b] [--still t1,t2,...] [--jobs N]
"""
import sys, os, math, json, subprocess, importlib, functools, zlib
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'green-screen-animation', 'tools')); sys.path.insert(0, HERE)
from rig import Character, blink_state
import lipsync, props, props_tb

OW, OH, FPS = 1920, 1080, 30

def smooth(t): t = min(1.0, max(0.0, t)); return t * t * (3 - 2 * t)

class Story:
    def __init__(self, cfg):
        self.cfg = cfg; self.chars = {}; self.bgs = {}
        self.turns = cfg.TURNS
        y, sr = lipsync.load_audio(cfg.AUDIO, t0=cfg.T0, dur=cfg.T1 - cfg.T0)
        self.n = int(round((cfg.T1 - cfg.T0) * FPS))
        rms, cen = lipsync.frame_features(y, sr, FPS, self.n)
        ons = lipsync.onsets(y, sr, FPS, self.n)
        self.mouths = {who: lipsync.visemes(rms, cen, [(a - cfg.T0, b - cfg.T0) for a, b in t], FPS, ons) for who, t in cfg.TURNS.items()}
        self.fog = None

    def char(self, cid):
        if cid not in self.chars: self.chars[cid] = Character(os.path.join(self.cfg.PARTS, cid))
        return self.chars[cid]

    def bg(self, name):
        if name not in self.bgs: self.bgs[name] = Image.open(os.path.join(self.cfg.BGS, name + '.webp')).convert('RGB')
        return self.bgs[name]

    @functools.lru_cache(maxsize=48)
    def face(self, cid, pose, mouth, eye, gaze=0.0):
        return self.char(cid).face(pose, mouth, eye, gaze).clip(0, 255).astype(np.uint8)

    def gaze_at(self, who, f, speaking):
        """listeners' eyes dart every ~1.5-2.5 s (reference), snapping in one frame; speakers mostly look ahead"""
        rng = np.random.default_rng(zlib.crc32(who.encode()))
        t = 0; g = 0.0; seq = []
        while t <= f:
            hold = int(rng.integers(45, 80)); seq.append((t, float(rng.choice([-1.0, 0.0, 1.0, 0.0])))); t += hold
        g = seq[-1][1]
        return g * (0.3 if speaking else 0.65)

    # ---------------- one frame ----------------
    def frame(self, f):
        t = self.cfg.T0 + f / FPS
        shot = next(s for s in self.cfg.SHOTS if s['t0'] <= t < s['t1'] or s is self.cfg.SHOTS[-1])
        u = smooth((t - shot['t0']) / max(1e-6, shot['t1'] - shot['t0']))
        cx = shot['cam0'][0] + (shot['cam1'][0] - shot['cam0'][0]) * u
        cy = shot['cam0'][1] + (shot['cam1'][1] - shot['cam0'][1]) * u
        cw = shot['cam0'][2] + (shot['cam1'][2] - shot['cam0'][2]) * u
        ch_ = cw * OH / OW; bw_, bh_ = self.bg(shot['bg']).size
        cw = min(cw, bw_); ch_ = cw * OH / OW
        x0 = min(max(0.0, cx - cw / 2), bw_ - cw); y0 = min(max(0.0, cy - ch_ / 2), bh_ - ch_)
        Z = OW / cw                                                   # world px -> output px
        bg = self.bg(shot['bg']).resize((OW, OH), Image.LANCZOS, box=(x0, y0, x0 + cw, y0 + ch_))
        dof = min(3.5, max(0.0, (Z - 0.62) * 2.2)) if shot.get('dof', True) else 0
        if dof > 0.3: bg = bg.filter(ImageFilter.GaussianBlur(dof))
        canvas = bg.convert('RGBA')
        fx = shot.get('fx', [])
        if 'fog' in fx: canvas = self.add_fog(canvas, t, x0, y0, Z)
        if 'steam' in fx: canvas = self.add_steam(canvas, t, shot['steam'], x0, y0, Z)
        if 'flame' in fx: canvas = self.add_flame(canvas, t, shot['flame'], x0, y0, Z)
        if 'flame2' in fx: canvas = self.add_flame(canvas, t + 0.37, shot['flame2'], x0, y0, Z)
        if 'wisps' in fx: canvas.alpha_composite(props.wisps((OW, OH), t, ((shot['wisps'][0] - x0) * Z, (shot['wisps'][1] - y0) * Z), Z=Z))
        def draw_props(front):
          nonlocal canvas
          for pr in [q for q in shot.get('props', []) if bool(q.get('front')) == front]:   # props in the set (world coords, bottom-centre)
              ow = max(8, int(round(pr['w'] * Z / 4)) * 4); lt = t - shot['t0']
              if pr['kind'] == 'tadka': pim = props.tadka_pan(ow, lt, pr['events'])
              elif pr['kind'] == 'dibbi': pim = props.dibbi(ow, min(1.0, max(0.0, (lt - pr.get('close', 1e9)) / 0.7)) if 'close' in pr else pr.get('lid', 1.0))
              elif pr['kind'] == 'tap': pim = props_tb.tap(ow, t, tuple(pr.get('air', (1e9, 1e9))), pr.get('drop', 1e9))[0]
              else:
                  big = self.prop_img(pr['kind'], 2000)[0]; pim = big.resize((ow, max(1, round(big.height * ow / big.width))), Image.LANCZOS)
              L = (pr['x'] - x0) * Z - pim.width / 2; T = (pr['y'] - y0) * Z - pim.height
              if pr.get('shadow', True):
                  sh = Image.new('RGBA', canvas.size, (0, 0, 0, 0))
                  ImageDraw.Draw(sh).ellipse([L + pim.width * 0.06, T + pim.height * 0.86, L + pim.width * 0.94, T + pim.height * 1.04], fill=(30, 15, 5, 90))
                  canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(max(3, 12 * Z))))
              self._paste(canvas, pim, int(round(L)), int(round(T)))
              if pr.get('steam'): canvas = self.add_steam(canvas, t, [(pr['x'], pr['y'] - pr['w'] * 0.45, pr['w'] * 0.25)], x0, y0, Z)
        draw_props(False)
        self.emitters = []; self.puffs = []
        for a in sorted(shot.get('actors', []), key=lambda a: a.get('z', a['floor'])):
            self.draw_actor(canvas, a, f, t, x0, y0, Z)
        draw_props(True)
        if getattr(self, 'puffs', None): canvas = self.add_breath(canvas, f, x0, y0, Z)
        if self.emitters and shot.get('held_steam', True):
            canvas = self.add_steam(canvas, t, [(ex, ey - 20 * es, 180 * es) for ex, ey, es in self.emitters], x0, y0, Z)
        if 'insert' in shot:
            canvas = Image.fromarray(np.asarray(canvas.filter(ImageFilter.GaussianBlur(12)).convert('RGB'), np.float32).__mul__(0.85).astype(np.uint8)).convert('RGBA')
            canvas = self.insert(canvas, shot, t)
        img = canvas.convert('RGB')
        if shot.get('grade') == 'flashback': img = self.flashback(img)
        # dips to black
        for (a, b, kind) in self.cfg.FADES:
            if a <= t < b:
                k = (t - a) / (b - a); k = k if kind == 'in' else 1 - k
                img = Image.blend(Image.new('RGB', img.size), img, max(0.0, min(1.0, k)))
        return img

    @functools.lru_cache(maxsize=16)
    def arm_spans(self, who):
        """talking spans with short pauses bridged (the arm does not flap down between sentences)"""
        sp = sorted(self.turns.get(who, []))
        out = []
        for t0, t1 in sp:
            if out and t0 - out[-1][1] < 0.8: out[-1][1] = max(out[-1][1], t1)
            else: out.append([t0, t1])
        return tuple((a - 0.12, b + 0.35) for a, b in out)

    def arm_deg(self, who, t, A, pose, seed):
        """reference timing: the gesture arm rises in ~0.3 s when a line starts, sways a few degrees while talking,
        and lowers to rest in ~0.3 s once the speaker goes quiet. 0 = as drawn (raised)."""
        rest = A['delta'] * (0.55 if pose.startswith('sit') else 1.0)
        D = 0.3; up = 0.0
        for a, b in self.arm_spans(who):
            if a <= t < b + D:
                u = min(1.0, (t - a) / D) if t < b else 1.0 - min(1.0, (t - b) / D)
                v = u * u * (3 - 2 * u)
                if b - a > 6.0:                                      # long speech: brief dip-and-rise beats every ~7 s
                    for k in range(int((b - a - 3) // 7)):
                        c = a + 5.0 + 7.0 * k + (seed % 5) * 0.3
                        d = abs(t - c)
                        if d < 0.75: v *= 1 - 0.55 * (0.5 + 0.5 * math.cos(math.pi * d / 0.75))
                up = max(up, v)
        sway = 5.0 * math.sin(2 * math.pi * 0.55 * t + seed) + 2.0 * math.sin(2 * math.pi * 1.35 * t + seed * 0.7)
        return rest * (1 - up) + sway * math.copysign(1.0, A['delta']) * up * -1

    def kit_param(self, who, t, K, seed, a):
        """arm kit timing (reference): the hand comes up in ~0.3 s as a line starts, beats a little while talking,
        goes back to rest ~0.3 s after the speaker stops. Returns (t_kit, extra_deg)."""
        D = 0.3; v = 0.0
        for s0, s1 in self.arm_spans(who):
            if s0 <= t < s1 + D:
                u = min(1.0, (t - s0) / D) if t < s1 else 1.0 - min(1.0, (t - s1) / D)
                w = u * u * (3 - 2 * u)
                if s1 - s0 > 6.0:                                    # long speech: the hand drops briefly every ~6 s
                    for k in range(int((s1 - s0 - 3) // 6)):
                        c = s0 + 4.5 + 6.0 * k + (seed % 5) * 0.3; d = abs(t - c)
                        if d < 0.7: w *= 1 - 0.8 * (0.5 + 0.5 * math.cos(math.pi * d / 0.7))
                v = max(v, w)
        if a.get('arm_hold') is not None: v = max(v, a['arm_hold'])
        beat = math.sin(2 * math.pi * 0.9 * t + seed) * 0.6 + math.sin(2 * math.pi * 1.7 * t + seed * 0.7) * 0.4
        if 'lift' in K: extra = abs(K['lift']) * 0.22 * beat * v * math.copysign(1.0, K['lift'])
        else: extra = 3.0 * beat * v
        return v, extra

    def draw_actor(self, canvas, a, f, t, x0, y0, Z):
        C = self.char(a['id']); who = a['role']
        mouth = self.mouths.get(who, ['REST'] * self.n)[f]
        seed = zlib.crc32(who.encode()) % 57
        eye = blink_state(f, seed)
        pose = a['pose']; arm_t = 0.0
        if 'gesture' in a:                                            # (t_raise, t_lower): neutral -> raise -> hold -> lower
            gr, gl = a['gesture']
            if t < gr or t >= gl + 6 / FPS: pose = 'stand_neutral'
            else:
                pose = 'stand_talk'
                if t < gr + 7 / FPS: arm_t = (1 - (t - gr) * FPS / 7) ** 2
                elif t >= gl: arm_t = min(1.0, ((t - gl) * FPS / 6) ** 2)
        if pose == 'stand_talk' and mouth == 'REST': mouth = 'REST'
        P = C.poses[pose]
        speaking = any(t0 <= t < t1 for t0, t1 in self.turns.get(who, []))
        gz = self.gaze_at(who, f, speaking) if a.get('gaze', True) else 0.0
        img = self.face(a['id'], pose, mouth, eye, gz).astype(np.float32)
        if pose == 'stand_talk' and arm_t > 0: img = C.gesture_arm(img, arm_t)
        if C.kits.get(pose) is not None and a.get('arm', True):
            img = C.kit_pose(pose, img, *self.kit_param(who, t, C.kits[pose], seed, a))
        elif 'gesture' not in a and C.arms.get(pose) is not None and a.get('arm', True):
            img = C.arm_pose(pose, img, self.arm_deg(who, t, C.arms[pose], pose, seed))
        plan = self.hold_plan(a['id'], pose, a['hold']) if a.get('hold') else None
        head = 1.5 * math.sin(2 * math.pi * (f + seed * 7) / 180)
        breath = P['H'] * 0.006 * (0.5 - 0.5 * math.cos(2 * math.pi * (f + seed * 5) / 90))
        img = C.warp(pose, img, head_deg=head, breath=breath)
        ax, ay = Character.feet_anchor(P['img'])
        im = Image.fromarray(img.clip(0, 255).astype(np.uint8), 'RGBA')
        r = C.rig['stand_neutral']; native = 'left' if (r['eyeL']['x1'] - r['eyeL']['x0']) < (r['eyeR']['x1'] - r['eyeR']['x0']) else 'right'
        mirror = (a['face'] != native) if 'face' in a else a.get('mirror', False)
        if mirror: im = im.transpose(Image.FLIP_LEFT_RIGHT); ax = im.width - ax
        pad = 8; padded = Image.new('RGBA', (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0)); padded.paste(im, (pad, pad)); im = padded
        ax += pad; ay += pad
        s = a['scale']; X, Yf = a['x'], a['floor']
        # output rectangle covering the character
        L = (X - ax * s - x0) * Z; T = (Yf - ay * s - y0) * Z
        R = L + im.width * s * Z; B = T + im.height * s * Z
        ox0, oy0, ox1, oy1 = math.ceil(L), math.ceil(T), math.floor(R), math.floor(B)   # inside the padded sprite
        if ox1 <= 0 or oy1 <= 0 or ox0 >= OW or oy0 >= OH: return
        k = 1 / (s * Z)
        box = ((ox0 - L) * k, (oy0 - T) * k, (ox1 - L) * k, (oy1 - T) * k)
        spr = im.convert('RGBa').resize((ox1 - ox0, oy1 - oy0), Image.LANCZOS, box=box).convert('RGBA')
        if 'clip_y' in a:                                             # occluder (window sill): hide below world y
            cut = int(round((a['clip_y'] - y0) * Z)) - oy0
            if cut < spr.height:
                al = np.array(spr.getchannel('A')); al[max(0, cut):] = 0; spr.putalpha(Image.fromarray(al))
        if a.get('shadow', True):
            sh = Image.new('L', (OW, OH), 0); d = ImageDraw.Draw(sh)
            sx, sy = (X - x0) * Z, (Yf - y0) * Z; rx = a.get('shadow_w', 260) * s * Z
            d.ellipse([sx - rx, sy - rx * 0.16, sx + rx, sy + rx * 0.16], fill=80)
            canvas.paste((40, 25, 12), (0, 0), sh.filter(ImageFilter.GaussianBlur(max(2, 10 * s * Z))))
        if a.get('stool'):                                              # woven cane mudha under a seated pose
            sx_, sy_, sw_ = a['stool']                                  # in pose-fraction coords: x, seat y, width
            W0, H0 = im.width - 2 * pad, im.height - 2 * pad
            px_ = (1 - sx_) * W0 if mirror else sx_ * W0
            wpx = sw_ * W0 * s * Z
            mud = props.mudha(max(16, int(round(wpx / 4)) * 4))
            ML = (X + (px_ + pad - ax) * s - x0) * Z - mud.width / 2; MT = (Yf + (sy_ * H0 + pad - ay) * s - y0) * Z
            self._paste(canvas, mud, int(round(ML)), int(round(MT)))
        self._paste(canvas, spr, ox0, oy0)
        if mouth != 'REST' and a.get('breath', True) and self.cfg.__dict__.get('BREATH_PUFFS', False):
            P_ = C.poses[pose]; mcx, mcy = P_['mc']; W0 = P_['W']
            mcx = (W0 - mcx) if mirror else mcx
            wx = X + (mcx + pad - ax) * s; wy = Yf + (mcy + pad - ay) * s
            self.puffs.append((wx, wy, s, -1 if a.get('face') == 'left' else 1, who))
        if plan is not None:
            # prop at OUTPUT resolution (stays sharp in close-ups), then the hands again on top of its handles
            kind, (px, py, pw), hmask, rim = plan
            W0 = im.width - 2 * pad
            if mirror: px = W0 - px - pw
            ow = max(8, int(round(pw * s * Z / 4)) * 4)
            pim, rimxy = self.prop_out(kind, ow)
            PL = (X + (px + pad - ax) * s - x0) * Z; PT = (Yf + (py + pad - ay) * s - y0) * Z
            self._paste(canvas, pim, int(round(PL)), int(round(PT)))
            hm = Image.fromarray((hmask * 255).astype(np.uint8))
            if mirror: hm = hm.transpose(Image.FLIP_LEFT_RIGHT)
            hp = Image.new('L', (hm.width + 2 * pad, hm.height + 2 * pad), 0); hp.paste(hm, (pad, pad))
            hm = hp.resize((ox1 - ox0, oy1 - oy0), Image.BILINEAR, box=box)
            hand_layer = spr.copy(); hand_layer.putalpha(Image.fromarray(np.minimum(np.array(spr.getchannel('A')), np.array(hm))))
            self._paste(canvas, hand_layer, ox0, oy0)
            if rimxy is not None:
                self.emitters.append((x0 + (PL + rimxy[0]) / Z, y0 + (PT + rimxy[1]) / Z, s))

    @staticmethod
    def _paste(canvas, spr, ox0, oy0):
        if ox0 >= canvas.width or oy0 >= canvas.height or ox0 + spr.width <= 0 or oy0 + spr.height <= 0: return
        canvas.alpha_composite(spr.crop((max(0, -ox0), max(0, -oy0), spr.width, spr.height)), dest=(max(0, ox0), max(0, oy0)))

    @functools.lru_cache(maxsize=32)
    def prop_out(self, kind, w):
        if kind == 'kadhai':
            im, rim, _ = props.kadhai(w); return im, rim
        return props.dibbi(w, 1.0), None

    @functools.lru_cache(maxsize=16)
    def hold_plan(self, cid, pose, kind):
        """where the held prop sits in pose pixels: (kind, (x, y, w), hands_mask, None)"""
        hs = self.hands(cid, pose)
        if len(hs) < 2: return None
        (lx, ly, lm), (rx, ry, rm) = hs
        span = rx - lx
        if kind == 'kadhai':
            pw = span / 0.88; ref, (rcx, rcy), _ = props.kadhai(400); k = pw / 400
            px = (lx + rx) / 2 - rcx * k; py = (ly + ry) / 2 - rcy * k - ref.height * k * 0.06
            hmask = lm | rm
        else:   # dibbi held in the (lower) hand on the lap
            hx, hy, hm = max(hs, key=lambda h: h[1]); pw = span * 0.5
            ref = props.dibbi(400, 1.0); k = pw / 400
            px = hx - pw * 0.42; py = hy - ref.height * k * 0.7
            hmask = hm & (np.mgrid[0:hm.shape[0], 0:hm.shape[1]][0] > hy)    # fingers below/around the tin
        return (kind, (px, py, pw), hmask, None)

    @functools.lru_cache(maxsize=16)
    def hands(self, cid, pose):
        """the two hands (skin blobs at the lower ends of the arms) in pose pixels: [(cx, cy, mask)]"""
        C = self.char(cid); P = C.poses[pose]; img = P['img']; H, W = img.shape[:2]
        skin = np.array(C.rig[pose].get('skin', [240, 180, 140]), np.float32)
        sk = (np.sqrt(((img[..., :3] - skin) ** 2).sum(-1)) < 70) & (img[..., 3] > 200)
        yy = np.mgrid[0:H, 0:W][0]
        lo, hi = (0.33, 0.70) if pose.startswith('stand') else (0.40, 0.86)
        sk &= (yy > H * lo) & (yy < H * hi)
        from scipy import ndimage
        lab, n = ndimage.label(ndimage.binary_opening(sk, iterations=2))
        if n < 2: return []
        sizes = ndimage.sum(np.ones(lab.shape), lab, range(1, n + 1)); big = sizes.max()
        cxm = Character.feet_anchor(img)[0]
        cands = []
        for k in range(1, n + 1):
            if sizes[k - 1] < big * 0.12: continue
            ys, xs = np.where(lab == k); cands.append((ys.mean(), xs.mean(), k))
        out = []
        for side in (-1, 1):                                             # lowest skin blob on each side = the hand
            sc = [c for c in cands if (c[1] - cxm) * side > 0]
            if not sc: continue
            _, _, k = max(sc)
            m = lab == k; ys, xs = np.where(m)
            out.append((float(xs.mean()), float(ys.mean()), ndimage.binary_dilation(m, iterations=3)))
        return sorted(out, key=lambda h: h[0])

    @functools.lru_cache(maxsize=8)
    def prop_img(self, kind, w):
        if kind == 'kadhai': return props.kadhai(int(w))
        if kind == 'dibbi': return (props.dibbi(int(w), 1.0), None, None)
        if kind == 'thali': return (props.thali_spices(int(w)), None, None)
        if kind == 'kadhai_static': return (props.kadhai(int(w))[0], None, None)
        if kind == 'tiffin': return (props_tb.tiffin(int(w)), None, None)
        if kind == 'bucket': return (props_tb.bucket(int(w)), None, None)

    # ---------------- inserts ----------------
    def insert(self, canvas, shot, t):
        ins = shot['insert']; u = smooth((t - shot['t0']) / max(1e-6, shot['t1'] - shot['t0'])); lt = t - shot['t0']
        z = 1.0 + 0.08 * u; k = ins['kind']; base_w = ins.get('w', 1250)
        cx, cy = OW / 2 + ins.get('dx', 0), OH / 2 + ins.get('dy', 60)
        if k == 'tadka':
            if 'flame' not in self.__dict__.get('_skip', ()):
                canvas = self.add_flame(canvas, t, (cx / 1 + 0, cy + 300, 520), 0, 0, 1.0)
            pim = props.tadka_pan(int(base_w * z), lt, ins['events'])
        elif k == 'dibbi':
            lid = min(1.0, max(0.0, (lt - ins.get('close', 99)) / 0.7)); pim = props.dibbi(int(base_w * z), lid)
        else:
            big = self.prop_img(k, int(base_w * 1.08))[0]; pim = big.resize((int(base_w * z), int(big.height * base_w * z / big.width)), Image.LANCZOS)
        sh = Image.new('RGBA', canvas.size, (0, 0, 0, 0)); d = ImageDraw.Draw(sh)
        d.ellipse([cx - pim.width * 0.42, cy + pim.height * 0.38, cx + pim.width * 0.42, cy + pim.height * 0.56], fill=(0, 0, 0, 110))
        canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(30)))
        canvas.alpha_composite(pim, dest=(int(cx - pim.width / 2), int(cy - pim.height / 2)))
        if ins.get('steam'): canvas = self.add_steam(canvas, t, [(cx, cy - pim.height * 0.25, pim.width * 0.25)], 0, 0, 1.0)
        return canvas

    # ---------------- effects ----------------
    def add_fog(self, canvas, t, x0, y0, Z):
        if self.fog is None:
            rng = np.random.default_rng(3); n = rng.random((90, 160)).astype(np.float32)
            n = np.array(Image.fromarray((n * 255).astype(np.uint8)).resize((OW * 2, OH), Image.BICUBIC).filter(ImageFilter.GaussianBlur(40)), np.float32) / 255
            self.fog = np.clip((n - 0.35) * 2.2, 0, 1)
        off = int(t * 22) % OW
        a = self.fog[:, off:off + OW] * 0.22
        yy = np.linspace(0.6, 1.0, OH)[:, None]; a = a * yy
        lay = np.dstack([np.full((OH, OW, 3), 240, np.uint8), (a * 255).astype(np.uint8)])
        canvas.alpha_composite(Image.fromarray(lay, 'RGBA')); return canvas

    def add_breath(self, canvas, f, x0, y0, Z):
        """winter breath: a soft white puff at the start of each spoken phrase, drifting forward and fading (reference)"""
        lay = Image.new('RGBA', canvas.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        for wx, wy, s, dirn, who in self.puffs:
            m = self.mouths.get(who, [])
            k = f; start = None
            while k > 0 and f - k < 30 and m[k] != 'REST': k -= 1
            if f - k >= 30: continue
            start = k + 1; age = f - start
            if age > 26: continue
            u = age / 26
            for j in range(3):
                r = (18 + 55 * u + j * 9) * s * Z * 1.6
                cx = (wx - x0) * Z + dirn * (25 + 120 * u + j * 18) * s * Z * 1.6
                cy = (wy - y0) * Z - (10 + 40 * u + j * 6) * s * Z * 1.6
                al = int(130 * (1 - u) * (1 - j * 0.25))
                d.ellipse([cx - r, cy - r * 0.7, cx + r, cy + r * 0.7], fill=(250, 252, 255, al))
        canvas.alpha_composite(lay.filter(ImageFilter.GaussianBlur(max(3, 10 * Z)))); return canvas

    def add_steam(self, canvas, t, srcs, x0, y0, Z):
        lay = Image.new('RGBA', (OW, OH), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        for si, (wx, wy, spread) in enumerate(srcs):
            for k in range(14):
                ph = ((t * 0.35 + k / 14 + si * 0.37) % 1.0)
                px = wx + spread * math.sin(k * 2.3 + t * 0.9 + si) * (0.3 + ph)
                py = wy - ph * 520
                r = (40 + ph * 140) * Z; al = int(70 * math.sin(math.pi * ph))
                ox, oy = (px - x0) * Z, (py - y0) * Z
                d.ellipse([ox - r, oy - r, ox + r, oy + r], fill=(255, 255, 255, al))
        canvas.alpha_composite(lay.filter(ImageFilter.GaussianBlur(max(6, 28 * Z)))); return canvas

    def add_flame(self, canvas, t, src, x0, y0, Z):
        """wood fire: flickering teardrop tongues (red -> orange -> yellow core) over a warm glow"""
        wx, wy, w = src; ox, oy = (wx - x0) * Z, (wy - y0) * Z; W = w * Z
        pad = int(W * 1.2); size = (int(W * 2.4), int(W * 2.2))
        lay = Image.new('RGBA', size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay); bx, by = size[0] / 2, size[1] * 0.85
        glow = Image.new('RGBA', size, (0, 0, 0, 0)); ImageDraw.Draw(glow).ellipse([bx - W * 0.7, by - W * 0.55, bx + W * 0.7, by + W * 0.15], fill=(255, 140, 40, 120))
        lay.alpha_composite(glow.filter(ImageFilter.GaussianBlur(W * 0.18)))
        def tongue(cx, h, wd, col):
            pts = []
            for k in range(25):
                u = k / 24; yy = by - h * u
                half = wd * (math.sin(math.pi * min(1, u * 1.15)) ** 0.8) * (1 - u) ** 0.35 * 0.5
                sway = math.sin(t * 9 + cx * 0.05 + u * 4) * wd * 0.18 * u
                pts.append((cx + sway - half, yy))
            for k in range(24, -1, -1):
                u = k / 24; yy = by - h * u
                half = wd * (math.sin(math.pi * min(1, u * 1.15)) ** 0.8) * (1 - u) ** 0.35 * 0.5
                sway = math.sin(t * 9 + cx * 0.05 + u * 4) * wd * 0.18 * u
                pts.append((cx + sway + half, yy))
            d.polygon(pts, fill=col)
        for i, (dx, hk) in enumerate([(-0.32, 0.65), (0.30, 0.7), (-0.12, 0.95), (0.12, 0.9), (0.0, 1.15)]):
            fl = 0.8 + 0.2 * math.sin(t * (11 + i * 2.3) + i * 1.7) * math.sin(t * (5.3 + i) + i)
            h = W * 0.9 * hk * fl; cx = bx + dx * W
            tongue(cx, h, W * 0.42, (232, 74, 20, 230))
            tongue(cx, h * 0.78, W * 0.30, (255, 150, 30, 240))
            tongue(cx, h * 0.5, W * 0.17, (255, 226, 120, 250))
        lay = lay.filter(ImageFilter.GaussianBlur(max(0.6, W * 0.012)))
        canvas.alpha_composite(lay, dest=(int(ox - size[0] / 2), int(oy - by)))
        return canvas

    @functools.lru_cache(maxsize=1)
    def _vignette(self):
        yy, xx = np.mgrid[0:OH, 0:OW]; r = np.sqrt(((xx - OW / 2) / (OW * 0.62)) ** 2 + ((yy - OH / 2) / (OH * 0.62)) ** 2)
        return np.clip(1 - (r - 0.55) * 0.9, 0.55, 1.0)[..., None]

    def flashback(self, img):
        a = np.asarray(img, np.float32)
        a = a * np.array([1.06, 1.0, 0.88]) + np.array([10, 6, 0])        # warm memory tint
        a = a * self._vignette()
        return Image.fromarray(a.clip(0, 255).astype(np.uint8))

def render(cfg, out, frames, jobs):
    st = Story(cfg)
    if frames is None: frames = (0, st.n)
    a, b = frames
    if jobs > 1:
        chunks = np.linspace(a, b, jobs + 1).astype(int); procs = []; parts = []
        for i in range(jobs):
            p = f'{out}.part{i}.mp4'; parts.append(p)
            procs.append(subprocess.Popen([sys.executable, __file__, cfg.__name__, p, '--frames', f'{chunks[i]}:{chunks[i + 1]}', '--jobs', '1']))
        for p in procs: assert p.wait() == 0
        with open(out + '.list', 'w') as fh: fh.writelines(f"file '{os.path.abspath(p)}'\n" for p in parts)
        silent = out + '.silent.mp4'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', out + '.list', '-c', 'copy', silent], check=True)
        dur = (b - a) / FPS
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', silent, '-ss', str(cfg.T0 + a / FPS), '-t', str(dur), '-i', cfg.AUDIO,
                        '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k',
                        '-af', f'afade=t=out:st={max(0, dur - 0.6):.2f}:d=0.6', '-movflags', '+faststart', out], check=True)
        for p in parts + [silent, out + '.list']: os.remove(p)
        return
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{OW}x{OH}', '-r', str(FPS), '-i', '-',
                            '-c:v', 'libx264', '-preset', 'slow', '-crf', '14', '-pix_fmt', 'yuv420p', '-threads', '2', out], stdin=subprocess.PIPE)
    for f in range(a, b): enc.stdin.write(st.frame(f).tobytes())
    enc.stdin.close(); enc.wait()

if __name__ == '__main__':
    cfg = importlib.import_module(sys.argv[1]); out = sys.argv[2]; args = sys.argv[3:]
    frames = None; jobs = 4; stills = None
    if '--frames' in args: a, b = args[args.index('--frames') + 1].split(':'); frames = (int(a), int(b))
    if '--jobs' in args: jobs = int(args[args.index('--jobs') + 1])
    if '--still' in args: stills = [float(x) for x in args[args.index('--still') + 1].split(',')]
    if stills:
        st = Story(cfg); ims = [st.frame(int(round((t - cfg.T0) * FPS))) for t in stills]
        cols = 3; w, h = 640, 360; sheet = Image.new('RGB', (cols * w, ((len(ims) + cols - 1) // cols) * h))
        for i, im in enumerate(ims): sheet.paste(im.resize((w, h), Image.LANCZOS), ((i % cols) * w, (i // cols) * h))
        sheet.save(out); [im.save(out.replace('.jpg', f'_{i}.png')) for i, im in enumerate(ims)]
    else:
        render(cfg, out, frames, jobs)
