"""Original synthesized SFX for the sample (no third-party audio): lid clank, tap air-sputter, single drip plink."""
import sys, wave, numpy as np
SR = 48000; DUR = 51.7
out = np.zeros(int(SR * DUR), np.float32)
rng = np.random.RandomState(3)


def add(t, sig, g=1.0):
    i = int(t * SR); out[i:i + len(sig)] += g * sig[:len(out) - i]


def env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-t / d)


# lid clank (16.70): a few inharmonic metal partials
n = int(0.5 * SR); t = np.arange(n) / SR
clank = sum(np.sin(2 * np.pi * f * t) * w for f, w in [(1230, 1), (1870, .6), (2710, .4), (3920, .25)]) * env(n, .001, .09)
add(16.70, clank, 0.18)
# air sputter (27.30-27.95): bursts of band-passed noise on twos
for k in range(8):
    n = int(0.06 * SR); nz = rng.randn(n)
    nz = np.convolve(nz, np.ones(12) / 12, 'same') - np.convolve(nz, np.ones(60) / 60, 'same')
    add(27.30 + k * 0.083, nz * env(n, .004, .025), 0.55 * (1 - k * 0.07))
# tiny gurgle before the drop
n = int(0.35 * SR); t = np.arange(n) / SR
add(28.35, np.sin(2 * np.pi * (180 + 60 * np.sin(2 * np.pi * 9 * t)) * t) * env(n, .02, .12), 0.08)
# drip plink (29.58): falling-pitch sine
n = int(0.4 * SR); t = np.arange(n) / SR
fr = 1600 * np.exp(-t * 9) + 700
add(29.58, np.sin(2 * np.pi * np.cumsum(fr) / SR) * env(n, .001, .06), 0.30)
out = np.clip(out, -1, 1)
w = wave.open(sys.argv[1], 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((out * 32767).astype(np.int16).tobytes()); w.close()
