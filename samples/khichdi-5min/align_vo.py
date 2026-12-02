"""Align the v2 script's turns to the recorded voiceover (first N seconds).

Scene start/end times come from the script header (recorded v2 audio). Inside a scene, each turn gets a share of the
scene's speech time proportional to its word count; every boundary is then snapped to the nearest pause (silence
>= 0.3 s) found by ffmpeg silencedetect. Writes turns_5min.json: [{scene, who, text, t0, t1}].
Usage: python3 align_vo.py <script.md> <voiceover.mp3> <seconds>
"""
import sys, re, json, subprocess
md, mp3, LIMIT = sys.argv[1], sys.argv[2], float(sys.argv[3])
SCENES = [(1, 0.0, 55.5), (2, 56.0, 128.3), (3, 128.3, 216.0), (4, 216.0, 292.0), (5, 292.0, 371.0)]
turns, scene = [], 0
for line in open(md, encoding='utf-8'):
    m = re.match(r'## SCENE (\d+)', line)
    if m: scene = int(m.group(1)); continue
    m = re.match(r'\*\*([A-Z ]+):\*\*\s*(.*)', line.strip())
    if m and scene:
        who = m.group(1).strip().title().replace('Meera Ki Maa', 'Maa'); text = re.sub(r'\([^)]*\)|\[[^\]]*\]', '', m.group(2)).strip()
        turns.append(dict(scene=scene, who=who, text=text, words=len(text.split())))
out = subprocess.run(['ffmpeg', '-v', 'info', '-t', str(LIMIT + 75), '-i', mp3, '-af', 'silencedetect=noise=-35dB:d=0.3', '-f', 'null', '-'], capture_output=True, text=True).stderr
st = [float(x) for x in re.findall(r'silence_start: ([\d.]+)', out)]; en = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', out)]
gaps = list(zip(st, en))
res = []
for sc, a, b in SCENES:
    T = [t for t in turns if t['scene'] == sc]
    if not T or a >= LIMIT + 75: continue
    # dynamic programming: turn boundaries may only sit in pauses; minimise the relative error between each turn's
    # duration and its expected duration (words / scene speaking rate), preferring longer pauses (speaker changes)
    G = [g for g in gaps if a + 0.5 < (g[0] + g[1]) / 2 < b - 0.5]
    W = sum(t['words'] for t in T); rate = W / (b - a); K = len(T) - 1
    if K == 0 or len(G) < K: bounds = [a, b]
    else:
        mid = [(g[0] + g[1]) / 2 for g in G]; ln = [g[1] - g[0] for g in G]
        exp = [t['words'] / rate for t in T]
        def c(i, d): return ((d - exp[i]) / max(1.0, exp[i])) ** 2
        INF = 1e18; D = [[INF] * len(G) for _ in range(K)]; P = [[-1] * len(G) for _ in range(K)]
        for j in range(len(G)): D[0][j] = c(0, mid[j] - a) - 0.8 * ln[j]
        for k in range(1, K):
            for j in range(len(G)):
                for i in range(j):
                    v = D[k - 1][i] + c(k, mid[j] - mid[i]) - 0.8 * ln[j]
                    if v < D[k][j]: D[k][j], P[k][j] = v, i
        j = min(range(len(G)), key=lambda j: D[K - 1][j] + c(K, b - mid[j])); idx = [j]
        for k in range(K - 1, 0, -1): j = P[k][j]; idx.append(j)
        bounds = [a] + [mid[j] for j in reversed(idx)] + [b]
    for t, t0, t1 in zip(T, bounds, bounds[1:]):
        if t0 < LIMIT: res.append(dict(scene=sc, who=t['who'], text=t['text'], t0=round(t0, 2), t1=round(min(t1, LIMIT), 2)))
json.dump(res, open('turns_5min.json', 'w'), ensure_ascii=False, indent=1)
for r in res: print(f"S{r['scene']} {r['t0']:6.1f}-{r['t1']:6.1f} {r['who']:10s} {r['text'][:70]}")
