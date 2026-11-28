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
import lipsync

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
    def face(self, cid, pose, mouth, eye):
        return self.char(cid).face(pose, mouth, eye).clip(0, 255).astype(np.uint8)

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
        for a in sorted(shot.get('actors', []), key=lambda a: a.get('z', a['floor'])):
            self.draw_actor(canvas, a, f, t, x0, y0, Z)
        img = canvas.convert('RGB')
        if shot.get('grade') == 'flashback': img = self.flashback(img)
        # dips to black
        for (a, b, kind) in self.cfg.FADES:
            if a <= t < b:
                k = (t - a) / (b - a); k = k if kind == 'in' else 1 - k
                img = Image.blend(Image.new('RGB', img.size), img, max(0.0, min(1.0, k)))
        return img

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
        img = self.face(a['id'], pose, mouth, eye).astype(np.float32)
        if pose == 'stand_talk' and arm_t > 0: img = C.gesture_arm(img, arm_t)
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
        canvas.alpha_composite(spr, dest=(ox0, oy0)) if ox0 >= 0 and oy0 >= 0 else canvas.alpha_composite(
            spr.crop((max(0, -ox0), max(0, -oy0), spr.width, spr.height)), dest=(max(0, ox0), max(0, oy0)))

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
        wx, wy, w = src; lay = Image.new('RGBA', (OW, OH), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        fl = 0.85 + 0.15 * math.sin(t * 17) * math.sin(t * 7.3 + 1)
        for k, (col, rr) in enumerate([((255, 120, 20, 150), 1.0), ((255, 190, 60, 170), 0.7), ((255, 240, 160, 190), 0.4)]):
            rx = w * rr * Z * 0.5; ry = w * rr * Z * 0.75 * fl
            ox, oy = (wx - x0) * Z, (wy - y0) * Z
            d.ellipse([ox - rx, oy - ry * 1.6, ox + rx, oy + ry * 0.2], fill=col)
        glow = lay.filter(ImageFilter.GaussianBlur(max(3, 14 * Z)))
        canvas.alpha_composite(glow); canvas.alpha_composite(lay.filter(ImageFilter.GaussianBlur(max(1, 3 * Z)))); return canvas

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
