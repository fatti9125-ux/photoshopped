"""Audio-driven mouth shapes for the sheet's 6 mouth sprites.

For each video frame inside a speaker's turn, loudness (RMS) and brightness (spectral centroid) of the voiceover
choose the mouth: silence -> REST (original drawn lips), soft -> MBP / U, medium -> E / O, loud -> A.
Shapes hold at least MIN_HOLD frames (cutout rigs swap sprites every 3-6 frames; never flicker per frame).
"""
import numpy as np, subprocess

MIN_HOLD = 3

def load_audio(path, sr=24000, t0=0.0, dur=None):
    cmd = ['ffmpeg', '-v', 'error', '-ss', str(t0), '-i', path] + (['-t', str(dur)] if dur else []) + ['-ac', '1', '-ar', str(sr), '-f', 'f32le', '-']
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32), sr

def frame_features(y, sr, fps, n_frames):
    hop = sr / fps; win = int(sr * 0.045)
    rms = np.zeros(n_frames); cen = np.zeros(n_frames)
    freqs = np.fft.rfftfreq(win, 1 / sr); hann = np.hanning(win)
    for f in range(n_frames):
        c = int((f + 0.5) * hop); a = max(0, c - win // 2); seg = y[a:a + win]
        if len(seg) < win: seg = np.pad(seg, (0, win - len(seg)))
        rms[f] = np.sqrt(np.mean(seg ** 2))
        sp = np.abs(np.fft.rfft(seg * hann)); band = (freqs > 150) & (freqs < 5000)
        cen[f] = (sp[band] * freqs[band]).sum() / max(1e-9, sp[band].sum())
    return rms, cen

def onsets(y, sr, fps, n_frames):
    """Syllable onset strength per video frame (spectral flux), hop = one video frame."""
    import librosa
    hop = int(round(sr / fps))
    env = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop, n_fft=1024, aggregate=np.median)
    env = np.pad(env, (0, max(0, n_frames - len(env))))[:n_frames]
    return env

def visemes(rms, cen, turns, fps, onset_env=None):
    """turns: list of (t0, t1) seconds for ONE character -> per-frame mouth names ('REST' outside turns).
    Syllable-driven: every syllable onset opens the mouth (A / E / O by loudness + brightness) for ~3 frames,
    then it relaxes (E / U) until the next onset; silences close to the original drawn lips (REST)."""
    from scipy.ndimage import uniform_filter1d
    from scipy.signal import find_peaks
    n = len(rms); out = ['REST'] * n
    for t0, t1 in turns:
        a, b = int(t0 * fps), min(n, int(np.ceil(t1 * fps)))
        if b <= a: continue
        env = uniform_filter1d(rms[a:b], 2); ref = np.percentile(env, 92) + 1e-6; lv = env / ref
        c = cen[a:b]; voiced = lv > 0.13
        lo_c, hi_c = (np.percentile(c[voiced], 30), np.percentile(c[voiced], 70)) if voiced.any() else (0, 1)
        o = onset_env[a:b] if onset_env is not None else np.maximum(0, np.diff(env, prepend=env[0]))
        pk, _ = find_peaks(o, distance=4, height=np.percentile(o, 55))
        pk = [p for p in pk if voiced[min(len(voiced) - 1, p + 1)]]
        seq = ['REST' if not v else 'U' for v in voiced]
        for j, p in enumerate(pk):
            nxt = pk[j + 1] if j + 1 < len(pk) else b - a
            q = min(len(lv) - 1, p + 1)                           # vowel nucleus just after the onset
            if lv[q] > 0.7 and c[q] <= hi_c: op = 'A'
            elif c[q] > hi_c: op = 'E'
            elif c[q] < lo_c: op = 'O'
            else: op = 'A' if lv[q] > 0.45 else 'E'
            mid = 'E' if op == 'A' else ('U' if op == 'O' else 'MBP' if lv[q] < 0.4 else 'U')
            for i in range(p, nxt):
                if not voiced[i]: seq[i] = 'REST'; continue
                seq[i] = op if i - p < 3 else mid
        res = []; i = 0
        while i < len(seq):                                       # minimum hold: no 1-2 frame flicker
            m = seq[i]; j = i + 1
            while j < len(seq) and seq[j] == m: j += 1
            run = j - i
            res.extend(([res[-1]] if (run < MIN_HOLD and res) else [m]) * run)
            i = j
        out[a:b] = res
    return out
