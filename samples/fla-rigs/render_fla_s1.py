"""1-minute Khichdi story (Scene 1 hook + start of Scene 2) with the RIGGED Adobe Animate characters from Drive,
the supplied 4K backgrounds and the recorded voiceover (Bajra_Khichdi_Full_Voiceover_v2.mp3, 0:00-1:00).

Cast (from the "20 Animated Character" Drive folder):
  Shanti = village lady 1.fla (turquoise saree)  idle 'Symbol 16', talk 'Symbol 16 copy' (artist's palm gesture)
  Neelam = village lady.fla   (pink saree)       idle 'Symbol 1',  talk 'Symbol 1 copy 6' (palm + point gestures)
  Meera  = village lady 2.fla (green saree)      cooking at the chulha 'Symbol 14 copy' (stirring loop),
                                                  sitting 'Symbol 34' in the flashback
Every frame is rendered from the vector rig (fla_rig.py): the pose timeline plays with its motion tweens
interpolated, the mouth set is driven by the voiceover (lip-sync), the blink symbol by a ~2 s blink timer.
Backgrounds / camera / fog / wisps / fades / flashback grade come from ../khichdi-story/render_story.py.

Usage: VO=<vo_0_60.wav> SCR=<scratch> python3 render_fla_s1.py <out.mp4> [--at=t1,t2,...] [--jobs N]
"""
import sys, os, json, math, zlib, types, hashlib, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); SAMPLES = os.path.dirname(HERE)
for p in (os.path.join(SAMPLES, 'khichdi-story'), os.path.join(SAMPLES, 'green-screen-animation', 'tools'), HERE):
    sys.path.insert(0, p)
import render_story as RS
from render_story import Story, OW, OH, FPS, smooth
from rig import blink_state

SCR = os.environ['SCR']; VO = os.environ['VO']
FLA = os.path.join(SCR, 'fla'); CACHE = os.path.join(SCR, 'fla_cache'); os.makedirs(CACHE, exist_ok=True)
TJ = json.load(open(os.path.join(SAMPLES, 'khichdi-trio', 'turns_vo.json')))
lines = TJ['lines']; T = lambda i: lines[i][1]; E = lambda i: lines[i][2]

# ---------------- cast ----------------
CAST = {
    'Shanti': dict(rig='village_lady_1', idle='Symbol 16', talk='Duplicate Items Folder/Symbol 16 copy', px_h=2000),
    'Neelam': dict(rig='village_lady', idle='Symbol 1', talk='Duplicate Items Folder/Symbol 1 copy 6', px_h=2000),
    'Meera': dict(rig='village_lady_2', idle='Duplicate Items Folder/Symbol 14 copy', talk=None, px_h=2600),
    'MeeraFB': dict(rig='village_lady_2', idle='Symbol 34', talk=None, px_h=1600),
}
VIS = {'REST': 0, 'MBP': 3, 'U': 2, 'O': 2, 'E': 4}          # Lhugueny-style mapping onto the rig's 6-shape mouth set
def mouth_key(seq, f):
    v = seq[f]
    if v == 'A':                                          # alternate the two open shapes per syllable
        k = f
        while k > 0 and seq[k - 1] == 'A': k -= 1
        return 1 if (k // 3) % 2 == 0 else 5
    return VIS.get(v, 0)

def pose_state(role, t, f):
    """(pose, pose_frame) for an actor at time t: talk timeline plays once from the start of each of the actor's
    lines (the artist's own gesture), otherwise the idle timeline loops."""
    c = CAST[role]
    for a, b in TJ['turns'].get(role, []):
        if c['talk'] and a - 0.15 <= t:
            k = int((t - (a - 0.15)) * FPS)
            if k < INFO[(c['rig'], c['talk'])]['frames'] and (t < b + 1.2 or k < 40): return c['talk'], k
    n = INFO[(c['rig'], c['idle'])]['frames']; return c['idle'], f % max(1, n)

# ---------------- rig metadata (fit + feet anchor per pose), shared with render workers ----------------
META = os.path.join(CACHE, 'meta.json')
def build_meta():
    from fla_rig import Rig, pose_box, render_pngs
    meta = {}
    for role, c in CAST.items():
        rig = Rig(os.path.join(FLA, c['rig'])); idle_box = pose_box(rig, c['idle'], tmpdir=CACHE)
        sc = c['px_h'] / (idle_box[3] - idle_box[1])
        for pose in [c['idle']] + ([c['talk']] if c['talk'] else []):
            x0, y0, x1, y1 = pose_box(rig, pose, nsamp=8, tmpdir=CACHE); pad = 40
            size = (int((x1 - x0) * sc + 2 * pad), int((y1 - y0) * sc + 2 * pad)); origin = (pad - x0 * sc, pad - y0 * sc)
            out = os.path.join(CACHE, f'anchor_{role}_{abs(hash(pose)) % 10**8}.png')
            render_pngs([(rig.svg(pose, 0, scale=sc, size=size, origin=origin), out)], *size)
            a = np.array(Image.open(out).getchannel('A')) > 128; rows = np.where(a.any(1))[0]; yb = rows.max()
            band = a[int(yb - (yb - rows.min()) * 0.04):yb + 1]; ax = float(np.where(band.any(0))[0].mean())
            meta[f"{c['rig']}|{pose}"] = dict(scale=sc, size=size, origin=origin, anchor=(ax, float(yb + 1)), frames=rig.info[pose]['frames'],
                                               idle_h=(idle_box[3] - idle_box[1]) * sc)
    json.dump(meta, open(META, 'w'), indent=1)
if not os.path.exists(META): build_meta()
MET = json.load(open(META))
INFO = {(k.split('|')[0], k.split('|')[1]): v for k, v in MET.items()}

def state_png(rig, pose, frame, mouth, eye):
    h = hashlib.md5(f'{rig}|{pose}|{frame}|{mouth}|{eye}'.encode()).hexdigest()[:16]
    return os.path.join(CACHE, f'{h}.png')

# ---------------- staging (same shots as the sheet version, retimed to the recorded voiceover) ----------------
LANE_WISP = (3330, 1000); WIN_WISP = (2350, 1150)
shanti = dict(role='Shanti', x=1000, floor=2190, height=1650, clip_y=1112, shadow=False, z=0)
neelam = dict(role='Neelam', x=2550, floor=2080, height=1500, z=1)
meera = dict(role='Meera', x=2500, floor=2060, height=1250, z=1)
meera_fb = dict(role='MeeraFB', x=2350, floor=1990, height=900, z=1)
KIT = dict(bg='BG01_Family_Kitchen_Day', actors=[meera], fx=['steam'], steam=[(3170, 1110, 40), (3400, 1110, 40)])
SHOTS = [
    dict(t0=0.0, t1=T(1), bg='BG03_Winter_Mohalla_Lane', cam0=(1920, 1080, 3840), cam1=(2000, 1000, 3300), fx=['fog'], dof=False, title=(0.4, T(1) - 0.2)),
    dict(t0=T(1), t1=T(1) + 4.6, bg='BG03_Winter_Mohalla_Lane', cam0=(2500, 980, 2700), cam1=(2750, 980, 2250), fx=['fog', 'wisps'], wisps=LANE_WISP, dof=False),
    dict(t0=T(1) + 4.6, t1=T(2), bg='BG03_Winter_Mohalla_Lane', cam0=(3000, 960, 2000), cam1=(3080, 950, 1750), fx=['fog', 'wisps'], wisps=LANE_WISP, dof=False),
    dict(t0=T(2), t1=E(2) + 0.25, bg='BG04_Neighbor_Window_Exterior', cam0=(1850, 1150, 3400), cam1=(1820, 1110, 3150), actors=[shanti, neelam], fx=['fog', 'wisps'], wisps=WIN_WISP),
    dict(t0=E(2) + 0.25, t1=E(3) + 0.2, bg='BG04_Neighbor_Window_Exterior', cam0=(2300, 1000, 2000), cam1=(2330, 980, 1850), actors=[shanti, neelam], fx=['wisps'], wisps=WIN_WISP),
    dict(t0=E(3) + 0.2, t1=E(4) + 0.4, bg='BG04_Neighbor_Window_Exterior', cam0=(1850, 1100, 3000), cam1=(1900, 1080, 2750), actors=[shanti, neelam], fx=['wisps'], wisps=WIN_WISP),
    dict(KIT, t0=E(4) + 0.4, t1=40.0, cam0=(1920, 1080, 3840), cam1=(2200, 1150, 3100)),
    dict(KIT, t0=40.0, t1=T(7), cam0=(2350, 1450, 2000), cam1=(2330, 1430, 1750)),
    dict(KIT, t0=T(7), t1=E(8) + 0.05, cam0=(2450, 1250, 1700), cam1=(2520, 1080, 1150), dark=(T(7) + 0.3, 0.42), shake=(E(7) - 0.75, E(7) - 0.1, 9)),
    dict(bg='BG05_Maa_Village_Kitchen', t0=E(8) + 0.05, t1=TJ['total'], cam0=(1920, 1080, 3840), cam1=(2050, 1180, 3200), actors=[meera_fb], fx=['flame'],
         flame=(3395, 1470, 150), grade='flashback'),
]
FADES = [(0.0, 0.5, 'in'), (E(4) + 0.1, E(4) + 0.4, 'out'), (E(4) + 0.4, E(4) + 0.8, 'in'), (E(8) - 0.3, E(8) + 0.05, 'out'), (E(8) + 0.05, E(8) + 0.5, 'in'),
         (TJ['total'] - 1.0, TJ['total'], 'out')]
cfg = types.ModuleType('fla_s1')
cfg.AUDIO = VO; cfg.MIX = VO; cfg.T0, cfg.T1 = 0.0, TJ['total']; cfg.PARTS = FLA; cfg.BGS = os.path.join(SCR, 'story', 'bgs')
cfg.TURNS = {r: v for r, v in TJ['turns'].items()}; cfg.SHOTS = SHOTS; cfg.FADES = FADES

def actor_state(story, a, f, t):
    role = a['role']; c = CAST[role]; pose, pf = pose_state(role, t, f)
    seq = story.mouths.get(role); mouth = mouth_key(seq, f) if seq else 0
    b = blink_state(f, zlib.crc32(role.encode()) % 57); eye = 'closed' if b == 'closed' else ('half' if b in ('lid45', 'lid80') else 'open')
    return c['rig'], pose, pf, mouth, eye

class FlaScene(Story):
    def __init__(self):
        super().__init__(cfg); self.cache = {}

    def shot_at(self, t): return next(s for s in SHOTS if s['t0'] <= t < s['t1'] or s is SHOTS[-1])

    def needed_states(self, frames):
        out = set()
        for f in frames:
            t = f / FPS
            for a in self.shot_at(t).get('actors', []): out.add(actor_state(self, a, f, t))
        return sorted(out)

    def draw_actor(self, canvas, a, f, t, x0, y0, Z):
        rig, pose, pf, mouth, eye = actor_state(self, a, f, t)
        m = MET[f'{rig}|{pose}']; path = state_png(rig, pose, pf, mouth, eye)
        if path not in self.cache:
            if len(self.cache) > 24: self.cache.clear()
            self.cache[path] = Image.open(path).convert('RGBA')
        im = self.cache[path]
        k = a['height'] / m['idle_h']                         # world px per rendered px
        ax, ay = m['anchor']; X, Yf = a['x'], a['floor']
        if a.get('shadow', True):
            sh = Image.new('L', (OW, OH), 0); d = ImageDraw.Draw(sh); sx, sy = (X - x0) * Z, (Yf - y0) * Z; rx = a['height'] * 0.2 * Z
            d.ellipse([sx - rx, sy - rx * 0.16, sx + rx, sy + rx * 0.16], fill=80)
            canvas.paste((40, 25, 12), (0, 0), sh.filter(ImageFilter.GaussianBlur(max(2, 10 * Z))))
        s = k * Z; L = (X - x0) * Z - ax * s; Tt = (Yf - y0) * Z - ay * s; R = L + im.width * s; B = Tt + im.height * s
        ox0, oy0, ox1, oy1 = max(0, math.ceil(L)), max(0, math.ceil(Tt)), min(OW, math.floor(R)), min(OH, math.floor(B))
        if ox1 <= ox0 or oy1 <= oy0: return
        box = ((ox0 - L) / s, (oy0 - Tt) / s, (ox1 - L) / s, (oy1 - Tt) / s)
        spr = im.convert('RGBa').resize((ox1 - ox0, oy1 - oy0), Image.LANCZOS, box=box).convert('RGBA')
        if 'clip_y' in a:
            cut = int(round((a['clip_y'] - y0) * Z)) - oy0
            if cut < spr.height:
                al = np.array(spr.getchannel('A')); al[max(0, cut):] = 0; spr.putalpha(Image.fromarray(al))
        self._paste(canvas, spr, ox0, oy0)

    def frame(self, f):
        t = f / FPS; shot = self.shot_at(t); img = super().frame(f)
        if 'shake' in shot and shot['shake'][0] <= t < shot['shake'][1]:
            rng = np.random.default_rng(f); I = shot['shake'][2]; dr = 1 if f % 2 == 0 else -1
            dx, dy = dr * I * rng.uniform(-1, 3), I * rng.uniform(-2, 2); z = 1.03; big = img.resize((int(OW * z), int(OH * z)), Image.BICUBIC)
            ox, oy = int((big.width - OW) / 2 + dx), int((big.height - OH) / 2 + dy); img = big.crop((ox, oy, ox + OW, oy + OH))
        if 'dark' in shot and t >= shot['dark'][0]:
            kk = shot['dark'][1] * smooth((t - shot['dark'][0]) / 1.2)
            yy, xx = np.mgrid[0:OH, 0:OW]; r = np.sqrt(((xx - OW / 2) / (OW * 0.55)) ** 2 + ((yy - OH * 0.42) / (OH * 0.55)) ** 2)
            img = Image.fromarray((np.asarray(img, np.float32) * (1 - kk * np.clip(r * 1.1, 0, 1) ** 1.6)[..., None]).clip(0, 255).astype(np.uint8))
        if 'title' in shot:
            a0, a1 = shot['title']; al = min(1, max(0, (t - a0) / 0.5)) * min(1, max(0, (a1 - t) / 0.5))
            if al > 0: img = title(img, 'ठंड में ग़रीब बहू की सीक्रेट खिचड़ी', al)
        return img

def title(img, txt, alpha):
    from PIL import ImageFont
    ft = ImageFont.truetype(os.path.join(SAMPLES, 'khichdi-trio', 'fonts', 'noto-sans-devanagari-devanagari-700-normal.woff2'), 92)
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay); w = d.textlength(txt, font=ft); x = (OW - w) / 2
    for dx, dy in [(-4, 0), (4, 0), (0, -4), (0, 4), (-3, -3), (3, 3), (-3, 3), (3, -3)]: d.text((x + dx, 120 + dy), txt, font=ft, fill=(60, 20, 5, int(255 * alpha)))
    d.text((x, 120), txt, font=ft, fill=(255, 214, 90, int(255 * alpha))); out = img.convert('RGBA'); out.alpha_composite(lay); return out.convert('RGB')

# ---------------- render the needed rig states (parallel workers) ----------------
def render_states(states, jobs=3):
    todo = [s for s in states if not os.path.exists(state_png(s[0], s[1], s[2], s[3], s[4]))]
    if not todo: return
    lst = os.path.join(CACHE, 'todo.json'); json.dump(todo, open(lst, 'w'))
    procs = [subprocess.Popen([sys.executable, __file__, '--worker', lst, str(i), str(jobs)]) for i in range(jobs)]
    for p in procs: assert p.wait() == 0

def worker(lst, i, n):
    from fla_rig import Rig, render_pngs
    todo = json.load(open(lst))[i::n]; rigs = {}; batch = []
    for rig, pose, pf, mouth, eye in todo:
        if rig not in rigs: rigs[rig] = Rig(os.path.join(FLA, rig))
        m = MET[f'{rig}|{pose}']; batch.append((rigs[rig].svg(pose, pf, mouth=mouth, eye=eye, scale=m['scale'], size=tuple(m['size']), origin=tuple(m['origin'])),
                                                state_png(rig, pose, pf, mouth, eye), tuple(m['size'])))
        if len(batch) >= 40: _flush(batch); batch = []
    if batch: _flush(batch)

def _flush(batch):
    from fla_rig import render_pngs
    W = max(b[2][0] for b in batch); H = max(b[2][1] for b in batch)
    by = {}
    for s, out, size in batch: by.setdefault(size, []).append((s, out))
    for size, jobs in by.items(): render_pngs(jobs, *size)

def main():
    if sys.argv[1] == '--worker': worker(sys.argv[2], int(sys.argv[3]), int(sys.argv[4])); return
    out = sys.argv[1]; args = sys.argv[2:]
    at = next((a.split('=')[1] for a in args if a.startswith('--at=')), None)
    jobs = int(args[args.index('--jobs') + 1]) if '--jobs' in args else 3
    st = FlaScene()
    frames = [int(round(float(s) * FPS)) for s in at.split(',')] if at else list(range(st.n))
    render_states(st.needed_states(frames), jobs)
    if at:
        for s, f in zip(at.split(','), frames): st.frame(f).save(f'{out}_{float(s):05.1f}.png')
        return
    w = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{OW}x{OH}', '-r', str(FPS), '-i', '-', '-i', VO,
                          '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '17', '-preset', 'medium', '-c:a', 'aac', '-b:a', '192k',
                          '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for f in frames: w.stdin.write(st.frame(f).tobytes())
    w.stdin.close(); w.wait(); print('done', out)

if __name__ == '__main__':
    main()
