"""Mix for the v2 sample: the user's own VO (0-64.6 s) + synthesized original SFX + a small original music bed.
usage: python3 cz3_audio.py <vo48.wav> <out.wav>"""
import sys, wave
import numpy as np

SR = 48000
DUR = 64.6
N = int(DUR * SR)
w = wave.open(sys.argv[1]); assert w.getframerate() == SR
vo = np.frombuffer(w.readframes(N), np.int16).astype(np.float32) / 32768.0
vo = np.pad(vo, (0, max(0, N - len(vo))))[:N]
sfx = np.zeros(N, np.float32); mus = np.zeros(N, np.float32)
rng = np.random.RandomState(7)
T = lambda n: np.arange(n) / SR


def add(buf, t, sig, g=1.0):
    i = int(t * SR); j = min(N, i + len(sig))
    if 0 <= i < N:
        buf[i:j] += g * sig[:j - i]


def env(n, a, d):
    t = T(n); return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)


def noise(n, sm=1):
    x = rng.randn(n)
    return np.convolve(x, np.ones(sm) / sm, 'same') if sm > 1 else x


def tone(fq, d, a=0.004, dec=0.12, h=0.3):
    n = int(d * SR); t = T(n); return (np.sin(2 * np.pi * fq * t) + h * np.sin(4 * np.pi * fq * t)) * env(n, a, dec)


def whoosh(d=0.35):
    n = int(d * SR); x = noise(n, 18) - noise(n, 160); return x * np.sin(np.pi * T(n) / d) ** 2


# cuts get soft whooshes
for t in (13.25, 16.15, 36.95, 42.3, 53.3):
    add(sfx, t - 0.15, whoosh(0.3), 0.18)
# 'left the group' notification: descending two-tone, then three message pops
add(sfx, 14.85, tone(880, 0.25) + 0.0, 0.25); add(sfx, 15.0, tone(587, 0.35), 0.25)
for t in (15.35, 15.7, 16.0):
    add(sfx, t, tone(1320, 0.12, dec=0.04), 0.22)
# court: fist slam on the bench (wood thud), and a gulp
n = int(0.5 * SR); tt = T(n)
add(sfx, 17.03, (np.sin(2 * np.pi * 95 * tt) * env(n, .001, .09) + 0.5 * noise(n, 6) * env(n, .001, .03)), 0.8)
add(sfx, 17.35, (np.sin(2 * np.pi * 95 * tt) * env(n, .001, .07)), 0.25)
n = int(0.18 * SR); add(sfx, 18.35, np.sin(2 * np.pi * np.cumsum(300 - 900 * T(n)) / SR) * env(n, .01, .06), 0.25)
# night: crickets
for t0, t1 in ((19.35, 37.0), (40.35, 42.35), (47.1, 53.35)):
    t = t0
    while t < t1 - 0.2:
        n = int(0.09 * SR); tt = T(n)
        ch = np.sin(2 * np.pi * 4300 * tt) * (np.sin(2 * np.pi * 45 * tt) > 0) * env(n, .005, .04)
        add(sfx, t, ch, 0.025); add(sfx, t + 0.11, ch, 0.02)
        t += rng.uniform(0.7, 1.3)
# clock ticks on the insert
for t in np.arange(23.05, 25.5, 0.5):
    n = int(0.03 * SR); add(sfx, t, noise(n, 2) * env(n, .0005, .006), 0.25)
# snores while asleep
for k, t in enumerate((20.2, 21.9, 25.7, 27.0)):
    n = int(1.0 * SR); tt = T(n)
    sn = np.sin(2 * np.pi * (75 + 18 * np.sin(2 * np.pi * 28 * tt)) * tt) * np.sin(np.pi * tt / 1.0) ** 2 * (0.6 + 0.4 * noise(n, 40))
    add(sfx, t, sn, 0.10)
# phone: vibration buzz + an original ringtone arpeggio, until the grab at 34.35
t = 27.5
mel = [988, 1319, 1175, 1568, 1319, 988]
k = 0
while t < 34.3:
    n = int(0.42 * SR); tt = T(n)
    bz = np.sign(np.sin(2 * np.pi * 150 * tt)) * (0.5 + 0.5 * noise(n, 30)) * np.sin(np.pi * tt / 0.42)
    add(sfx, t, bz, 0.035)
    for j in range(3):
        add(sfx, t + j * 0.12, tone(mel[(k + j) % 6], 0.12, dec=0.05), 0.07)
    t += 0.6; k += 1
# jolt sting
n = int(0.6 * SR); tt = T(n); add(sfx, 28.3, np.sin(2 * np.pi * (300 + 500 * tt) * tt) * env(n, .002, .15), 0.20)
# grab: small tap
n = int(0.05 * SR); add(sfx, 34.35, noise(n, 3) * env(n, .0005, .01), 0.35)
# sparkle chimes for the flower and the text
for t0 in (37.1, 43.62):
    for j, fq in enumerate((1568, 1976, 2349, 2637, 3136)):
        add(sfx, t0 + j * 0.05, tone(fq, 0.6, dec=0.25, h=0.1), 0.05)
# forwarder title stamp + pings + forward whooshes
n = int(0.3 * SR); tt = T(n); add(sfx, 54.25, np.sin(2 * np.pi * 70 * tt) * env(n, .001, .08) + 0.3 * noise(n, 4) * env(n, .001, .02), 0.6)
for k in range(5):
    add(sfx, 57.8 + k * 0.5, tone(1760, 0.15, dec=0.05), 0.12)
t = 62.7
while t < 64.0:
    add(sfx, t, whoosh(0.22), 0.12); t += 0.4
# music: light plucky host bed (original, 108 bpm) under the host + forwarder parts; soft pad at night
beat = 60 / 108
notes = [523.25, 659.25, 783.99, 659.25, 587.33, 783.99, 880.0, 783.99]
for a, b in ((0.0, 13.25), (53.35, 64.4)):
    t = a; k = 0
    while t < b - 0.1:
        add(mus, t, tone(notes[k % 8], 0.3, dec=0.09), 0.05)
        if k % 2 == 0:
            add(mus, t, tone(notes[k % 8] / 4, 0.4, dec=0.15), 0.06)
        t += beat / 2; k += 1
for a, b in ((19.35, 31.5),):
    n = int((b - a) * SR); tt = T(n)
    pad = (np.sin(2 * np.pi * 110 * tt) + 0.6 * np.sin(2 * np.pi * 164.8 * tt) + 0.4 * np.sin(2 * np.pi * 220 * tt * 1.002)) * np.minimum(1, tt / 1.0) * np.minimum(1, (b - a - tt) / 0.6)
    add(mus, a, pad / 2, 0.025)
# ---- v3 cutaway SFX
n = int(0.6 * SR); tt = T(n)
add(sfx, 2.32, (np.sin(2 * np.pi * 220 * tt) + 0.6 * np.sin(2 * np.pi * 331 * tt) + 0.4 * np.sin(2 * np.pi * 587 * tt)) * env(n, .001, .18), 0.22)   # cell clank
n = int(0.4 * SR); add(sfx, 4.5, np.sin(2 * np.pi * np.cumsum(900 - 700 * T(n) / 0.4) / SR) * env(n, .01, .2), 0.12)                         # squeeze
for t in np.arange(4.9, 7.35, 0.13):                                                                                                       # running feet
    n = int(0.06 * SR); add(sfx, t, (np.sin(2 * np.pi * 140 * T(n)) + 0.5 * noise(n, 5)) * env(n, .001, .02), 0.30)
add(sfx, 7.4, tone(1046, 0.15, dec=0.05), 0.08)
for t in np.arange(9.45, 11.15, 0.5):                                                                                                      # alarm siren
    n = int(0.5 * SR); tt = T(n)
    add(sfx, t, np.sign(np.sin(2 * np.pi * np.cumsum(650 + 450 * tt / 0.5) / SR)) * np.minimum(1, tt / 0.02), 0.035)
for t in (9.6, 9.95, 10.3, 10.6, 11.45):
    add(sfx, t, tone(1320, 0.12, dec=0.04), 0.18)
n = int(0.35 * SR); add(sfx, 11.6, np.sin(2 * np.pi * (500 + 900 * T(n)) * T(n)) * env(n, .002, .1), 0.15)                              # jolt
for t in np.arange(29.0, 31.55, 0.6):                                                                                                      # emergency wail
    n = int(0.6 * SR); tt = T(n)
    add(sfx, t, np.sin(2 * np.pi * np.cumsum(700 + 500 * np.sin(np.pi * tt / 0.6)) / SR) * np.minimum(1, tt / 0.03), 0.05)
for j, fq in enumerate((784, 988, 1175, 1568)):                                                                                            # sunrise + news sting
    add(sfx, 47.25 + j * 0.08, tone(fq, 0.5, dec=0.2), 0.06)
for j, fq in enumerate((523, 523, 784, 659)):
    add(sfx, 47.6 + j * 0.14, tone(fq, 0.2, dec=0.08, h=0.6), 0.10)
add(sfx, 57.6, whoosh(0.4), 0.15)
n = int(0.08 * SR); add(sfx, 61.25, noise(n, 3) * env(n, .0005, .02), 0.4)                                                                # FORWARD press
for k in range(14):
    add(sfx, 61.3 + k * 0.08, tone(1500 + 40 * k, 0.05, dec=0.02), 0.05)
mix = vo * 1.0 + sfx + mus
fade = np.ones(N); m = int(0.5 * SR); fade[-m:] = np.linspace(1, 0, m)
mix = mix * fade
mix = mix / max(1.0, np.abs(mix).max() / 0.95)
o = wave.open(sys.argv[2], 'wb'); o.setnchannels(1); o.setsampwidth(2); o.setframerate(SR)
o.writeframes((mix * 32767).astype(np.int16).tobytes()); o.close()
print('ok', N / SR)
