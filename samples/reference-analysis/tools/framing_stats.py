import collections, numpy as np
import render_full as R
st = collections.defaultdict(list); moves = collections.Counter(); fades = len(R.FADES)
for s in R.SHOTS:
    k = s['type']; c0, c1 = s['cam0'], s['cam1']; dur = s['t1'] - s['t0']
    rate = (c0[2] / c1[2] - 1) / dur * 100 if dur > 0 else 0
    moves[(k, 'static' if abs(rate) < 0.05 and abs(c0[0]-c1[0]) < 2 else ('push' if rate > 0 else 'pull'))] += 1
    if k in ('cu', 'mcu', 'ms') and s['focus']:
        acts = [a for a in s['actors'] if a['role'] in s['focus']]
        if not acts: continue
        h = R.boxes(acts[0])[0]; x0, y0, x1, y1 = R.view_rect(c0); vh = y1 - y0
        st[k].append(((h[3]-h[1])/vh, (h[1]-y0)/vh, ((h[0]+h[2])/2-x0)/(x1-x0)))
for k, v in st.items():
    a = np.array(v); print(k, len(v), 'head_h med %.2f [%.2f-%.2f]' % (np.median(a[:,0]), a[:,0].min(), a[:,0].max()), 'top med %.2f' % np.median(a[:,1]), 'x med %.2f [%.2f-%.2f]' % (np.median(a[:,2]), a[:,2].min(), a[:,2].max()))
print(sorted(moves.items())); print('dips', (fades - 2) // 2)
