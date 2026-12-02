"""Build the 60 s soundtrack + timeline for the Meera character showcase.

Hindi voices come from Kokoro TTS (kokoro-onnx, voices hf_alpha / hm_omega). Each line is synthesised, laid out on
a timeline with the gaps below, then mixed with a synthetic ringtone, footsteps and a soft outdoor ambience.
Mouth shapes per frame come from the khichdi-story lipsync module (syllable onsets + loudness + brightness).

Usage: python3 make_audio.py <kokoro_model_dir> <out_dir>
Writes <out_dir>/soundtrack.wav and timeline.json (next to this script).
"""
import sys, os, json
import numpy as np, soundfile as sf
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'khichdi-story'))
import lipsync

FPS, SR, TOTAL_S = 30, 24000, 60.0
MODEL_DIR, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)

# (id, speaker, voice, text, gap_before_s)  -- gaps are tuned so the whole piece lands on 60 s
LINES = [
    ('hello',   'M', 'hf_alpha', 'नमस्ते! मेरा नाम मीरा है।', 7.0),
    ('village', 'M', 'hf_alpha', 'मैं रामपुर गाँव में रहती हूँ।', 0.6),
    ('tour',    'M', 'hf_alpha', 'आज मैं आपको अपने गाँव की सैर कराऊँगी।', 0.6),
    ('stall',   'M', 'hf_alpha', 'वो देखिए! वो है रवि भैया की चाय की दुकान। यहाँ की चाय पूरे गाँव में मशहूर है।', 1.0),
    ('ravi',    'R', 'hm_omega', 'राम राम मीरा! चाय पियोगी?', 0.5),
    ('later',   'M', 'hf_alpha', 'अभी नहीं भैया, बाद में!', 0.4),
    ('phone',   'M', 'hf_alpha', 'अरे! मेरा फ़ोन बज रहा है।', 2.9),   # ringtone plays in this gap
    ('call',    'M', 'hf_alpha', 'हाँ माँ... मैं चाय की दुकान पर हूँ। बस दस मिनट में घर आ रही हूँ।', 1.4),
    ('go',      'M', 'hf_alpha', 'माँ बुला रही हैं, मुझे जाना होगा।', 0.9),
    ('bye',     'M', 'hf_alpha', 'तो दोस्तों, फिर मिलेंगे अगली कहानी में। नमस्ते!', 0.6),
]

from kokoro_onnx import Kokoro
k = Kokoro(os.path.join(MODEL_DIR, 'kokoro-v1.0.onnx'), os.path.join(MODEL_DIR, 'voices-v1.0.bin'))

def trim(y, thr=0.01):
    idx = np.where(np.abs(y) > thr)[0]
    return y[max(0, idx[0] - 240): idx[-1] + 480] if len(idx) else y

n = int(TOTAL_S * SR)
tracks = {'M': np.zeros(n, np.float32), 'R': np.zeros(n, np.float32)}
t, timeline = 0.0, []
for lid, who, voice, text, gap in LINES:
    y, sr = k.create(text, voice=voice, speed=0.92 if who == 'M' else 0.95, lang='hi'); assert sr == SR
    y = trim(np.asarray(y, np.float32)); y *= 0.6 / max(1e-6, np.abs(y).max())
    t += gap; a = int(t * SR); tracks[who][a:a + len(y)] += y[:n - a]
    timeline.append({'id': lid, 'who': who, 'text': text, 't0': round(t, 3), 't1': round(t + len(y) / SR, 3)})
    t += len(y) / SR
print('speech ends at %.2f s' % t)
assert t < TOTAL_S - 6.5, 'not enough room for the walk-out + title'

# ---------- sound effects ----------
rng = np.random.default_rng(3)
def tone(freq, dur, decay=6.0, vol=0.25):
    tt = np.arange(int(dur * SR)) / SR
    return (vol * np.exp(-decay * tt) * (np.sin(2 * np.pi * freq * tt) + 0.3 * np.sin(4 * np.pi * freq * tt))).astype(np.float32)
fx = np.zeros(n, np.float32)
def put(sig, t0):
    a = int(t0 * SR); b = min(n, a + len(sig)); fx[a:b] += sig[:b - a]

L = {d['id']: d for d in timeline}
ring_t0 = L['later']['t1'] + 0.5
for rep in range(2):                                    # marimba-style ringtone, two phrases
    for i, f in enumerate([1046.5, 1318.5, 1568.0, 1318.5, 1568.0, 2093.0]):
        put(tone(f, 0.35, 9, 0.18), ring_t0 + rep * 1.05 + i * 0.13)
WALK_IN_END, WALK_OUT_T0 = 6.2, L['bye']['t1'] + 0.9
WALK_OUT_T1 = WALK_OUT_T0 + 3.6
def steps(t0, t1):                                      # soft footstep every 15 frames (one step = half a cycle)
    s = np.arange(int(0.07 * SR)) / SR
    thump = (np.sin(2 * np.pi * 95 * s) * np.exp(-55 * s) + rng.normal(0, 0.25, len(s)) * np.exp(-90 * s)).astype(np.float32) * 0.09
    tt = t0 + 0.25
    while tt < t1: put(thump, tt); tt += 0.5
steps(0.0, WALK_IN_END); steps(WALK_OUT_T0 + 0.3, WALK_OUT_T1)

# outdoor ambience: brown-ish noise bed + occasional bird chirps
bed = np.cumsum(rng.normal(0, 1, n)).astype(np.float32); bed -= np.convolve(bed, np.ones(4801) / 4801, 'same')
bed *= 0.012 / (np.abs(bed).max() + 1e-9) * 4
for tb in np.sort(rng.uniform(0.5, TOTAL_S - 3, 16)):
    dur = 0.09; s = np.arange(int(dur * SR)) / SR; f0 = rng.uniform(2600, 3600)
    chirp = 0.035 * np.sin(2 * np.pi * (f0 * s + rng.uniform(800, 1800) * s * s / dur)) * np.sin(np.pi * s / dur)
    for r in range(int(rng.integers(2, 4))): put(chirp.astype(np.float32), tb + r * 0.14)
voice = tracks['M'] + tracks['R']
mix = voice + fx + bed
fade = int(1.5 * SR); mix[-fade:] *= np.linspace(1, 0, fade)
mix *= 0.89 / np.abs(mix).max()
sf.write(os.path.join(OUT, 'soundtrack.wav'), mix, SR)

# ---------- per-frame mouths ----------
NF = int(TOTAL_S * FPS)
MAP = {'REST': 'closed', 'MBP': 'closed', 'U': 'U', 'O': 'O', 'E': 'teeth'}
mouths = {}
for who in 'MR':
    y = tracks[who]
    rms, cen = lipsync.frame_features(y, SR, FPS, NF); ons = lipsync.onsets(y, SR, FPS, NF)
    vis = lipsync.visemes(rms, cen, [(d['t0'], d['t1']) for d in timeline if d['who'] == who], FPS, ons)
    out, flip = [], 0
    for i, v in enumerate(vis):
        if v == 'A':
            if i == 0 or vis[i - 1] != 'A': flip ^= 1
            out.append('open' if flip else 'wide')
        else: out.append(MAP[v])
    mouths[who] = out
json.dump({'fps': FPS, 'total': NF, 'lines': timeline, 'ring': [ring_t0, ring_t0 + 2.0],
           'walkIn': [0.0, WALK_IN_END], 'walkOut': [WALK_OUT_T0, WALK_OUT_T1], 'mouths': mouths},
          open(os.path.join(HERE, 'timeline.json'), 'w'), ensure_ascii=False)
for d in timeline: print('%-8s %s %6.2f-%6.2f  %s' % (d['id'], d['who'], d['t0'], d['t1'], d['text']))
print('ring %.2f, walk-out %.2f-%.2f' % (ring_t0, WALK_OUT_T0, WALK_OUT_T1))
