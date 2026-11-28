"""Render animation clips for one character at full sheet quality.

Default: 3840x2160 (4K), 30 fps, character at the 8K sheet's native pixel scale (no upscaling),
#00FF00 backdrop, H.264 4:4:4 (full-colour, no chroma blur on red lips), CRF 10.
--alpha : ProRes 4444 .mov with real transparency instead of green (best for compositing, no keying).

Usage: python3 render_clips.py <parts8k_dir> <out_dir> [--alpha] [clip ...]
Clips: {standing,gesture,floor_sit,sofa_sit}_{idle,talking} (matched pairs), walk_cycle_inplace, walk_across
"""
import sys, os, math, subprocess, zlib
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from rig import Character, blink_state, lip_track

OW, OH, FPS, SCALE, FLOOR = 3840, 2160, 30, 1.0, 2110
GREEN = (0, 255, 0)
ALPHA = False

class Writer:
    def __init__(self, path):
        if ALPHA:
            path = path[:-4] + '.mov'
            enc = ['-c:v', 'prores_ks', '-profile:v', '4444', '-pix_fmt', 'yuva444p10le', '-vendor', 'apl0']
            fmt = 'rgba'
        else:
            enc = ['-c:v', 'libx264', '-profile:v', 'high444', '-pix_fmt', 'yuv444p', '-crf', '10', '-preset', 'slow', '-threads', '3', '-x264-params', 'rc-lookahead=20', '-movflags', '+faststart']
            fmt = 'rgb24'
        self.p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', fmt, '-s', f'{OW}x{OH}', '-r', str(FPS), '-i', '-']
                                  + enc + [path], stdin=subprocess.PIPE)
    def put(self, rgba, cx, bottom, anchor_x=None):
        """anchor_x: x (pose pixels) placed at cx; default = image centre. Feet anchoring keeps poses aligned on swaps."""
        canvas = Image.new('RGBA', (OW, OH), (0, 0, 0, 0)) if ALPHA else Image.new('RGB', (OW, OH), GREEN)
        im = Image.fromarray(rgba.clip(0, 255).astype(np.uint8), 'RGBA')
        ax = (anchor_x if anchor_x is not None else im.width / 2) * SCALE
        if SCALE != 1.0: im = im.resize((int(im.width * SCALE), int(im.height * SCALE)), Image.LANCZOS)
        pos = (int(round(cx - ax)), int(round(bottom - im.height)))
        if ALPHA: canvas.alpha_composite(im, dest=pos)
        else: canvas.paste(im, pos, im)
        self.p.stdin.write(canvas.tobytes())
    def close(self): self.p.stdin.close(); self.p.wait()

def bottom_of(rgba):
    rows = np.where(rgba[..., 3].max(1) > 20)[0]; return rows.max() + 1

def main(parts, out, clips):
    os.makedirs(out, exist_ok=True)
    cid = os.path.basename(parts.rstrip('/')); seed = zlib.crc32(cid.encode()) % 1000
    ch = Character(parts); boff = seed % 57
    cache = {}
    def face(p, m, e):
        k = (p, m, e)
        if k not in cache: cache[k] = ch.face(p, m, e)
        return cache[k]
    anchors = {p: ch.feet_anchor(ch.poses[p]['img'])[0] for p in ch.poses}
    def put_pose(w, p, img, cx=OW / 2):
        P = ch.poses[p]; w.put(img, cx, FLOOR + (P['H'] - bottom_of(P['img'])) * SCALE, anchors[p])

    # ---- matched idle / talking pairs: identical body motion, only the lips differ ----
    POSITIONS = {'standing': 'stand_neutral', 'gesture': 'stand_talk', 'floor_sit': 'sit_floor', 'sofa_sit': 'sit_sofa'}
    N = 180                                    # 6 s seamless loop: breath 3 s, head drift 6 s, blink every 2 s
    lips_loop = lip_track(N, seed, start=6, end=N - 6)   # starts and ends on REST so the talking loop is seamless too
    RAISE, LOWER = 24, 150                     # gesture clip: arm rises at 0:00.8, lowers at 0:05.0
    gest_lips = lip_track(N, seed + 1, start=RAISE + 5, end=LOWER)
    easeout = lambda u: 1 - (1 - max(0, min(1, u))) ** 2
    easein = lambda u: max(0, min(1, u)) ** 2
    for name, p in POSITIONS.items():
        want = [k for k in (f'{name}_idle', f'{name}_talking') if k in clips]
        if not want: continue
        writers = {k: Writer(f'{out}/{cid}_{k}.mp4') for k in want}
        for f in range(N):
            eye = blink_state(f, boff)
            head = 1.5 * math.sin(2 * math.pi * f / 180)
            breath = ch.poses[p]['H'] * 0.006 * (0.5 - 0.5 * math.cos(2 * math.pi * f / 90))
            for k, w in writers.items():
                mouth = lips_loop[f] if k.endswith('_talking') else 'REST'
                if name == 'gesture':
                    # arm down (neutral pose) -> raise (7 f) -> gesture while talking -> lower (6 f) -> arm down
                    if f < RAISE or f >= LOWER + 6:
                        put_pose(w, 'stand_neutral', ch.warp('stand_neutral', face('stand_neutral', 'REST', eye), head_deg=head, breath=breath))
                        continue
                    if f < RAISE + 7: t = 1 - easeout((f - RAISE + 1) / 7)
                    elif f >= LOWER: t = easein((f - LOWER + 1) / 6)
                    else: t = 0.0
                    mouth = gest_lips[f] if k.endswith('_talking') else 'REST'
                    img = ch.gesture_arm(face(p, mouth, eye), t)
                    put_pose(w, p, ch.warp(p, img, head_deg=head, breath=breath))
                    continue
                put_pose(w, p, ch.warp(p, face(p, mouth, eye), head_deg=head, breath=breath))
        for w in writers.values(): w.close()

    if 'walk_cycle_inplace' in clips or 'walk_across' in clips:
        P = ch.poses['stand_neutral']; H = P['H']
        step = 2 * 0.45 * H * math.sin(math.radians(14)) * SCALE      # stride length in output pixels
        speed = step / 15
        for name, n, moving in (('walk_cycle_inplace', 60, False), ('walk_across', 180, True)):
            if name not in clips: continue
            w = Writer(f'{out}/{cid}_{name}.mp4'); x0 = OW + 150
            for f in range(n):
                img = face('stand_neutral', 'REST', blink_state(f, boff))
                img = ch.walk_frame(2 * math.pi * f / 30, img)
                cx = (x0 - speed * f) if moving else OW / 2
                put_pose(w, 'stand_neutral', img, cx)
            w.close()
    print(cid, 'done', ch.walk['mode'])

if __name__ == '__main__':
    allc = [f'{p}_{k}' for p in ('standing', 'gesture', 'floor_sit', 'sofa_sit') for k in ('idle', 'talking')] + ['walk_cycle_inplace', 'walk_across']
    args = sys.argv[3:]
    if '--alpha' in args: ALPHA = True; args = [a for a in args if a != '--alpha']
    main(sys.argv[1], sys.argv[2], args or allc)
