"""Scene 1 (HOOK) of 'Thand Mein Gareeb Bahu Ki Secret Bajra Khichdi' v2: Hindi voices + soundtrack.

Voices: Kokoro TTS (kokoro-onnx, lang hi). Narrator hf_alpha, Shanti hf_beta, Neelam hf_alpha pitched down 7 %
(older neighbour). Lines are the v2 script, written in Devanagari so the Hindi phonemizer reads them correctly.
Soundtrack: voices + soft tanpura drone (Sa-Pa) + winter wind. Also writes voice_only.wav for lip-sync, and
turns.json (speaker turns, seconds).
Usage: python3 make_audio.py <kokoro_model_dir> <out_dir>
"""
import sys, os, json, subprocess
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
MODEL, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
SR = 24000; LEAD = 2.0                      # 2 s title card before the first line

LINES = [  # (role, voice, pitch, text, gap_before)
    ('Narrator', 'hf_alpha', 1.0, 'दिसंबर की कड़क ठंड थी। पूरा मोहल्ला रज़ाई में डूबा हुआ था।', 0.0),
    ('Narrator', 'hf_alpha', 1.0, 'और इस घर में... इस घर में एक ख़ुशबू उठ रही थी। ऐसी ख़ुशबू उठ रही थी, जिसकी ख़ुशबू सूंघते ही ठंड भाग जाए।', 0.5),
    ('Shanti', 'hf_beta', 1.0, 'नीलम! ये ख़ुशबू... ये किस चीज़ की है? अदरक... गुड़... और कुछ गरम-गरम?', 0.7),
    ('Neelam', 'hf_alpha', 0.93, 'शांति, ये ख़ुशबू तो कमला देवी के घर से आ रही है।', 0.5),
    ('Neelam', 'hf_alpha', 0.93, 'पर कमला देवी के घर में तो आज तक सिर्फ़ डाँट और ताने सुनाई देते थे।', 0.35),
    ('Narrator', 'hf_alpha', 1.0, 'अंदर रसोई में खड़ी थी मीरा। ग़रीब बहू मीरा।', 0.8),
    ('Narrator', 'hf_alpha', 1.0, 'उसके हाथों में एक पुरानी कड़ाही थी, और कड़ाही में... बाजरे की खिचड़ी।', 0.4),
    ('Narrator', 'hf_alpha', 1.0, 'लेकिन ये कोई आम खिचड़ी नहीं थी। ये वही खिचड़ी थी, जिसने इस घर की क़िस्मत बदल दी थी।', 0.4),
    ('Narrator', 'hf_alpha', 1.0, 'पर आख़िर इस खिचड़ी में ऐसा क्या था? और मीरा को ये खिचड़ी बनाने से किसने रोका था?', 0.5),
    ('Narrator', 'hf_alpha', 1.0, 'कहानी के एंड तक बने रहिए।', 0.5),
]
k = Kokoro(os.path.join(MODEL, 'kokoro-v1.0.onnx'), os.path.join(MODEL, 'voices-v1.0.bin'))

def pitch(y, p):
    if p == 1.0: return y
    r = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af',
                        f'asetrate={int(SR * p)},aresample={SR},atempo={1 / p:.5f}', '-f', 'f32le', '-'], input=y.astype(np.float32).tobytes(), capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32)

def trim(y, thr=0.01):
    i = np.where(np.abs(y) > thr)[0]; return y[max(0, i[0] - 240): i[-1] + 480] if len(i) else y

segs, t = [], LEAD
for role, voice, p, text, gap in LINES:
    y, sr = k.create(text, voice=voice, speed=0.9, lang='hi'); assert sr == SR
    y = trim(pitch(np.asarray(y, np.float32), p)); y = y * (0.62 / max(1e-6, np.abs(y).max()))
    t += gap; segs.append((role, t, y, text)); t += len(y) / SR
total = t + 2.4                              # tail: hold + fade to black
n = int(total * SR); voice = np.zeros(n, np.float32)
for role, t0, y, _ in segs: a = int(t0 * SR); voice[a:a + len(y)] += y
turns = {}
for role, t0, y, text in segs: turns.setdefault(role, []).append([round(t0, 3), round(t0 + len(y) / SR, 3)])

# tanpura-style drone: Pa Sa' Sa' Sa (C#3 base) plucked every 1.1 s, rich harmonics, long decay
rng = np.random.default_rng(5); drone = np.zeros(n, np.float32)
base = 138.6; notes = [base * 1.5 / 2, base, base, base / 2]
def pluck(f0, dur=4.0):
    tt = np.arange(int(dur * SR)) / SR; env = np.exp(-tt * 0.9) * (1 - np.exp(-tt * 40))
    s = sum((0.6 / h) * np.sin(2 * np.pi * f0 * h * tt + rng.uniform(0, 6)) * (1 + 0.004 * np.sin(2 * np.pi * 0.5 * tt)) for h in range(1, 9))
    return (s * env).astype(np.float32)
i, tp = 0, 0.3
while tp < total - 1:
    s = pluck(notes[i % 4]); a = int(tp * SR); b = min(n, a + len(s)); drone[a:b] += s[:b - a]; i += 1; tp += 1.1
drone *= 0.045 / (np.abs(drone).max() + 1e-9)
# winter wind: low-passed noise with slow gusts
wind = rng.normal(0, 1, n).astype(np.float32)
for _ in range(3): wind = np.convolve(wind, np.ones(60) / 60, 'same')
gust = 0.6 + 0.4 * np.sin(2 * np.pi * np.arange(n) / SR / 7.0) ** 2
wind = wind / (np.abs(wind).max() + 1e-9) * 0.05 * gust
mix = voice + drone + wind
fi, fo = int(1.0 * SR), int(2.0 * SR)
mix[:fi] *= np.linspace(0, 1, fi); mix[-fo:] *= np.linspace(1, 0, fo)
mix *= 0.9 / np.abs(mix).max()
sf.write(os.path.join(OUT, 'scene1_mix.wav'), mix, SR); sf.write(os.path.join(OUT, 'voice_only.wav'), voice, SR)
json.dump({'total': round(total, 3), 'turns': turns, 'lines': [[r, round(t0, 3), round(t0 + len(y) / SR, 3), tx] for r, t0, y, tx in segs]},
          open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'turns.json'), 'w'), ensure_ascii=False, indent=1)
for r, t0, y, tx in segs: print(f'{r:9s} {t0:6.2f}-{t0 + len(y) / SR:6.2f}  {tx}')
print('total', round(total, 2))
