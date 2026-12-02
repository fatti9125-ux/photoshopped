"""Who is speaking when: align every script turn to the full voiceover by VOICE, not by word count.

Each character was recorded with a different TTS voice, so a per-speaker voice model separates them well:
1. Split the audio into speech chunks at pauses (>= 0.15 s).
2. MFCC + delta frames for every chunk.
3. Start from a word-count alignment, fit one GMM per speaker on the frames of its turns.
4. Dynamic programming per scene: turns stay in script order, every boundary sits in a pause, and each chunk pays the
   negative log-likelihood of its frames under the assigned speaker's model (plus a weak duration prior).
5. Refit the models on the new alignment and repeat until stable.
Writes turns_full.json: [{scene, who, text, t0, t1, conf}]. conf = share of the turn's chunks whose best voice is the
assigned speaker.
Usage: python3 align_full.py <script.md> <voiceover 16k mono wav>
"""
import sys, re, json, subprocess
import numpy as np, librosa
from sklearn.mixture import GaussianMixture

md, wav = sys.argv[1], sys.argv[2]
turns, scene = [], 0
for line in open(md, encoding='utf-8'):
    m = re.match(r'## SCENE (\d+)', line)
    if m: scene = int(m.group(1)); continue
    m = re.match(r'\*\*([A-Z ]+):\*\*\s*(.*)', line.strip())
    if m and scene:
        who = m.group(1).strip().title().replace('Meera Ki Maa', 'Maa'); text = re.sub(r'\([^)]*\)|\[[^\]]*\]', '', m.group(2)).strip()
        turns.append(dict(scene=scene, who=who, text=text, words=len(text.split())))
hdr = open(md, encoding='utf-8').read()
tc = re.findall(r'S(\d+) (\d+):(\d+)–(\d+):(\d+)', hdr)
SC = {int(s): (int(a) * 60 + int(b), int(c) * 60 + int(d)) for s, a, b, c, d in tc}

y, sr = librosa.load(wav, sr=16000); DUR = len(y) / sr
out = subprocess.run(['ffmpeg', '-v', 'info', '-i', wav, '-af', 'silencedetect=noise=-40dB:d=0.15', '-f', 'null', '-'], capture_output=True, text=True).stderr
st = [float(x) for x in re.findall(r'silence_start: ([\d.]+)', out)]; en = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', out)]
gaps = list(zip(st, en))
# scene boundaries: the longest pause within 2 s of each header timecode
bnd = {}
for s, (a, b) in SC.items():
    for t, key in ((a, (s, 0)), (b, (s, 1))):
        if t <= 0.5: bnd[key] = 0.0; continue
        if t >= DUR - 1: bnd[key] = DUR; continue
        near = [g for g in gaps if abs((g[0] + g[1]) / 2 - t) < 2.5] or [min(gaps, key=lambda g: abs((g[0] + g[1]) / 2 - t))]
        g = max(near, key=lambda g: g[1] - g[0]); bnd[key] = g[0] + 0.05 if key[1] == 1 else g[1] - 0.05
# speech chunks
chunks = []; prev = 0.0
for g0, g1 in gaps + [(DUR, DUR)]:
    if g0 - prev > 0.08: chunks.append((prev, g0))
    prev = g1
mf = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=20, hop_length=160, n_fft=400)
F = np.vstack([mf[1:], librosa.feature.delta(mf[1:])]).T; F = (F - F.mean(0)) / F.std(0)
frames = [F[int(a * 100):int(b * 100)] for a, b in chunks]
mid = np.array([(a + b) / 2 for a, b in chunks]); cdur = np.array([b - a for a, b in chunks])

speakers = sorted({t['who'] for t in turns})
per_scene = {}
for s in SC:
    a, b = bnd[(s, 0)], bnd[(s, 1)]
    idx = [i for i in range(len(chunks)) if a <= mid[i] < b]
    per_scene[s] = (idx, [k for k, t in enumerate(turns) if t['scene'] == s])

def init_assign():
    lab = {}
    for s, (idx, T) in per_scene.items():
        W = np.cumsum([turns[k]['words'] for k in T]); W = W / W[-1]
        tot = cdur[idx].sum(); c = np.cumsum(cdur[idx]) / tot
        for j, i in enumerate(idx): lab[i] = T[int(np.searchsorted(W, c[j] - 1e-6))]
    return lab

def fit(lab):
    models = {}
    for spk in speakers:
        X = np.vstack([frames[i] for i, k in lab.items() if turns[k]['who'] == spk and len(frames[i])])
        models[spk] = GaussianMixture(8, covariance_type='diag', random_state=0, reg_covar=1e-3).fit(X[::2])
    return models

def align(models):
    LL = {spk: np.array([m.score(f) * len(f) if len(f) else 0.0 for f in frames]) for spk, m in models.items()}
    lab, bounds = {}, {}
    for s, (idx, T) in per_scene.items():
        n, K = len(idx), len(T)
        rate = sum(turns[k]['words'] for k in T) / cdur[idx].sum()
        cs = {spk: np.concatenate([[0], np.cumsum(LL[spk][idx])]) for spk in speakers}
        dur = np.concatenate([[0], np.cumsum(cdur[idx])])
        INF = 1e18; D = np.full((K + 1, n + 1), INF); P = np.zeros((K + 1, n + 1), int); D[0][0] = 0
        for k in range(1, K + 1):
            spk = turns[T[k - 1]]['who']; exp = turns[T[k - 1]]['words'] / rate
            for j in range(k, n + 1):
                i0 = np.arange(k - 1, j); prevv = D[k - 1][i0]
                d = dur[j] - dur[i0]
                cost = prevv - (cs[spk][j] - cs[spk][i0]) + 400 * ((d - exp) / max(exp, 1.5)) ** 2
                q = int(np.argmin(cost)); D[k][j] = cost[q]; P[k][j] = i0[q]
        j = n; cuts = [n]
        for k in range(K, 0, -1): j = P[k][j]; cuts.append(j)
        cuts = cuts[::-1]
        for k in range(K):
            for jj in range(cuts[k], cuts[k + 1]): lab[idx[jj]] = T[k]
        bounds[s] = cuts
    return lab, bounds, LL

lab = init_assign()
for it in range(6):
    models = fit(lab); new, bounds, LL = align(models)
    ch = sum(new[i] != lab.get(i) for i in new); lab = new; print('iter', it, 'changed chunks', ch, flush=True)
    if ch == 0: break

res = []
for s, (idx, T) in per_scene.items():
    cuts = bounds[s]
    for k, tk in enumerate(T):
        ci = idx[cuts[k]:cuts[k + 1]]
        if not ci: continue
        t0 = chunks[ci[0]][0]; t1 = chunks[ci[-1]][1]
        best = [max(speakers, key=lambda spk: LL[spk][i] / max(1, len(frames[i]))) for i in ci]
        conf = float(np.mean([b == turns[tk]['who'] for b in best]))
        res.append(dict(scene=s, who=turns[tk]['who'], text=turns[tk]['text'], t0=round(t0, 2), t1=round(t1, 2), conf=round(conf, 2)))
json.dump(res, open('turns_full.json', 'w'), ensure_ascii=False, indent=1)
for r in res: print(f"S{r['scene']:<2} {r['t0']:6.1f}-{r['t1']:6.1f} {r['who']:10s} conf {r['conf']:.2f}  {r['text'][:55]}")
