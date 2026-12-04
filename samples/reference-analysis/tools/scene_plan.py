import csv, sys, math
import render_full as R
out, a0, a1 = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
cuts = [a + 15 / 30 for a, b, k in R.FADES if k == 'out']
F = ['shot_id','t0','t1','dur_s','in_animatic','transition_in','set','background','shot_size','subjects','speaker','listener','camera_motion',
     'zoom_pct_per_s','head_h','head_top_y','head_x','seat_support','faces_addressee','feet_grounded','hand_grip','blink','lip_sync','reject_checks']
rows = []
for i, s in enumerate(R.SHOTS):
    d = s['t1'] - s['t0']; c0, c1 = s['cam0'], s['cam1']; z = (c0[2] / c1[2] - 1) / d * 100
    mv = 'static' if abs(z) < 0.05 and abs(c0[0] - c1[0]) < 2 and abs(c0[1] - c1[1]) < 2 else ('push-in' if z > 0.05 else ('pull-out' if z < -0.05 else 'pan'))
    people = [a for a in s.get('actors', []) if R.is_person(a)]
    x0, y0, x1, y1 = R.view_rect(c0); vw, vh = x1 - x0, y1 - y0
    inview = [a for a in people if R.boxes(a)[1][2] > x0 and R.boxes(a)[1][0] < x1]
    spk = s['who'] if any(a['role'] == s['who'] for a in inview) else ('narrator (VO)' if s['who'] == 'Narrator' else f"{s['who']} (off)")
    lst = [a for a in inview if a['role'] != s['who'] and a.get('role') in R.CAST]
    hh = ht = hx = ''
    foc = [a for a in people if a['role'] in s['focus']]
    if foc and s['type'] not in ('wide', 'insert'):
        h = R.boxes(foc[0])[0]; hh, ht, hx = f'{(h[3]-h[1])/vh:.2f}', f'{(h[1]-y0)/vh:.2f}', f'{((h[0]+h[2])/2-x0)/vw:.2f}'
    seat, faces, feet, grip, rej = [], [], [], [], []
    me = next((a for a in inview if a['role'] == s['who']), None)
    for a in inview:
        m = a['mode']
        if m in ('seat', 'chair'): seat.append(f"{a['role']}:{'mudha/stool' if a.get('stool', True) and m == 'seat' else ('chair' if m == 'chair' else 'bed/charpai')}")
        elif m == 'tablesit': seat.append(f"{a['role']}:chair at the dining table")
        elif m in ('sit', 'floorsit', 'cook'): seat.append(f"{a['role']}:floor")
        elif m == 'lie': seat.append(f"{a['role']}:bed")
        if m in ('stand', 'walk', 'dig', 'sow', 'cycle'): feet.append(f"{a['role']}:{'on floor line' if not a.get('clip_y') else 'behind sill'}")
        if a.get('hold'): grip.append(f"{a['role']}:{(a['hold'] or {}).get('kind', 'object') if isinstance(a['hold'], dict) else a['hold']} on hold pose")
    if me and me['mode'] != 'lie':                       # the addressee: the turn's listener (on or off screen), else anyone in view
        tgt = [a for a in people if a['role'] == s.get('listener')] or lst
        res = [(a['role'], (a['x'] > me['x']) == (R.facing(me) == 'right')) for a in tgt]
        faces = [f"{me['role']}->{r}:{'yes' if ok else 'no'}" for r, ok in res]
        if res and not any(ok for _, ok in res): rej.append('speaker turned away from the addressee')
    if s['type'] in ('cu', 'mcu', 'ms') and mv != 'static': rej.append('moving single')
    if abs(z) > 5.7: rej.append('zoom too fast')
    if R.cut_heads(c0, people, False): rej.append('head cut by frame')
    if s['type'] in R.HEAD_TOP and R.head_top(s, c0) > R.HEAD_TOP[s['type']] + 0.10: rej.append('head low in the frame')
    rows.append(dict(shot_id=f'K{i+1:03d}', t0=f"{s['t0']:.2f}", t1=f"{s['t1']:.2f}", dur_s=f'{d:.2f}', in_animatic='yes' if a0 <= s['t0'] < a1 else '',
        transition_in='dip to black (14+1+14 f)' if any(abs(s['t0'] - c) < 0.06 for c in cuts) else ('fade in from black' if i == 0 else 'hard cut'),
        set=s['setname'], background=s['bg'], shot_size=s['type'], subjects=' '.join(a['role'] for a in inview), speaker=spk,
        listener=' '.join(a['role'] for a in lst), camera_motion=mv, zoom_pct_per_s=f'{z:+.1f}', head_h=hh, head_top_y=ht, head_x=hx,
        seat_support='; '.join(seat), faces_addressee='; '.join(faces), feet_grounded='; '.join(feet), hand_grip='; '.join(grip),
        blink='40-frame cycle' + (' (Riya: rig has no blink)' if any(a['role'] == 'Riya' for a in inview) else '') if inview else '',
        lip_sync='mouth from VO turn' if me else '', reject_checks='; '.join(rej) or 'pass'))
with open(out, 'w', newline='') as fh:
    w = csv.DictWriter(fh, F); w.writeheader(); w.writerows(rows)
print(len(rows), sum(r['reject_checks'] != 'pass' for r in rows))
for r in rows:
    if r['reject_checks'] != 'pass': print(r['shot_id'], r['t0'], r['set'], r['shot_size'], r['reject_checks'], r['faces_addressee'])
