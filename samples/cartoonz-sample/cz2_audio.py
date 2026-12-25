"""Audio for the host-format sample: placed VO lines + synthesized SFX + simple original music (no third-party audio)."""
import sys, os, wave, math, numpy as np
sys.argv += [] 
S = sys.argv[1]
sys.path.insert(0, os.path.dirname(__file__))
import cz2_scene as sc
sc.S = S
SR = 48000; N = int(sc.DUR * SR)
vo, spans = sc.build_vo()
rng = np.random.RandomState(1)
sfx = np.zeros(N, np.float32); mus = np.zeros(N, np.float32)
T = lambda n: np.arange(n) / SR


def add(buf, t, sig, g=1.0):
    i = int(t * SR); j = min(N, i + len(sig))
    if i < N: buf[i:j] += g * sig[:j - i]


def env(n, a, d):
    t = T(n); return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)


def noise(n, smooth=1):
    x = rng.randn(n)
    return np.convolve(x, np.ones(smooth) / smooth, 'same') if smooth > 1 else x


def whoosh(d=0.35):
    n = int(d * SR); x = noise(n, 20) - noise(n, 200); return x * np.sin(np.pi * T(n) / d) ** 2


# ghost doubles the scream an octave down
s1 = sc.load('s1'); s1s = np.interp(np.arange(0, len(s1), 0.6), np.arange(len(s1)), s1)
add(vo, 20.15, np.interp(np.arange(0, len(s1s), 1.0), np.arange(len(s1s)), s1s) * 0.0)   # keep length ref
add(sfx, 20.12, np.repeat(s1, 2)[:int(1.2 * SR)] * 0.6)
for t in (8.6, 26.8, 41.3, 4.9, 17.9):
    add(sfx, t - 0.12, whoosh(0.32), 0.25)
for t in (8.62, 26.82, 41.32):    # chalk scratch
    n = int(0.5 * SR); add(sfx, t, (noise(n, 3) * (np.sin(2 * np.pi * 9 * T(n)) > 0)) * env(n, .01, .25), 0.12)
for k in range(3):                # snores
    n = int(1.1 * SR); t = T(n)
    sn = np.sin(2 * np.pi * (70 + 15 * np.sin(2 * np.pi * 30 * t)) * t) * np.sin(np.pi * t / 1.1) ** 2 * (0.6 + 0.4 * noise(n, 40))
    add(sfx, 11.6 + k * 1.45, sn, 0.22)
for t in (14.55, 15.15, 15.55):   # slurps
    n = int(0.28 * SR); tt = T(n)
    add(sfx, t, np.sin(2 * np.pi * np.cumsum(500 + 1800 * tt / 0.28) / SR) * noise(n, 6) * np.sin(np.pi * tt / 0.28), 0.18)
n = int(1.3 * SR); add(sfx, 20.1, noise(n) * env(n, .002, .45), 0.22)          # crash
for t in (30.3, 30.95, 31.6, 32.15):                                             # footsteps
    n = int(0.25 * SR); add(sfx, t, (np.sin(2 * np.pi * 60 * T(n)) + 0.4 * noise(n, 8)) * env(n, .002, .05), 0.55)
n = int(1.2 * SR); tt = T(n)                                                     # horror sting
st = sum(np.sin(2 * np.pi * fq * tt) for fq in (55, 58.3, 82.4, 116.5)) / 4 + 0.3 * noise(n, 30)
add(sfx, 32.4, st * np.minimum(1, tt / 0.05) * np.exp(-tt / 0.9), 0.55)
n = int(0.06 * SR); add(sfx, 33.42, noise(n, 2) * env(n, .001, .01), 0.5)      # torch click
add(sfx, 36.7, whoosh(0.45), 0.5)                                                 # zip away
# music: plucky host loop (C major pentatonic, 112 bpm) and a dark drone for the skits
beat = 60 / 112
notes = [523.25, 659.25, 783.99, 659.25, 587.33, 783.99, 880.0, 783.99]
def pluck(fq, d=0.3):
    n = int(d * SR); t = T(n); return (np.sin(2 * np.pi * fq * t) + 0.3 * np.sin(4 * np.pi * fq * t)) * env(n, .003, .09)
for a, b in ((0.0, 8.6), (21.5, 26.8), (37.8, 41.3)):
    t = a; k = 0
    while t < b - 0.1:
        add(mus, t, pluck(notes[k % 8]), 0.08)
        if k % 2 == 0: add(mus, t, pluck(notes[k % 8] / 4, 0.4), 0.10)
        t += beat / 2; k += 1
for a, b in ((11.4, 20.1), (30.0, 36.6)):
    n = int((b - a) * SR); t = T(n)
    dr = (np.sin(2 * np.pi * 55 * t) + 0.5 * np.sin(2 * np.pi * 82.4 * t * (1 + 0.003 * np.sin(t)))) * np.minimum(1, t / 0.6) * np.minimum(1, (b - a - t) / 0.4)
    add(mus, a, dr, 0.06)
    for k in np.arange(a + 0.5, b - 0.3, 2.3):
        add(mus, k, pluck(987.77, 0.8), 0.03)
mix = vo * 1.0 + sfx + mus
mix = mix / max(1.0, np.abs(mix).max() / 0.95)
w = wave.open(os.path.join(S, 'mix.wav'), 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((mix * 32767).astype(np.int16).tobytes()); w.close()
print('ok', len(mix) / SR)
