"""Staging checks over every talk shot of the full story (run with the same SCR / VO environment as render_full.py):
  * reach: the speaker's gesturing arm must stop short of the next person on the side they face (at the same depth):
    arm reach, measured from the rendered talk-pose frames, plus 0.2 x the neighbour's height;
  * facing: a speaker must face at least one other person on stage.
Prints one line per problem (shot, set, people, numbers) and a total."""
import numpy as np
from PIL import Image
import render_full as R
import export_fla as E

REACH = {}

def reach(rig, pose, native):
    """max horizontal extent (pose px, from the anchor) of a talk pose on its native side, over its frames"""
    k = (rig, pose)
    if k not in REACH:
        m = R.MET[f'{rig}|{pose}']; ax = m['anchor'][0]; best = 0
        for pf in range(0, m['frames'], max(1, m['frames'] // 12)):
            a = np.asarray(Image.open(E.ensure_state_png(rig, pose, pf)).getchannel('A')) > 100
            cols = np.where(a.any(0))[0]
            best = max(best, (ax - cols.min()) if native == 'left' else (cols.max() - ax))
        REACH[k] = best
    return REACH[k]

def speaking(sh):
    """(actor, time) for every person who talks during the shot"""
    acts = [a for a in sh.get('actors', []) if R.is_person(a)]
    for a0 in acts:
        for s, e in R.TURNS.get(a0['role'], []):
            if e < sh['t0'] or s > sh['t1']: continue
            yield a0, acts, max(sh['t0'], s) + 0.3
            break

def main():
    n = 0; seen = set()
    for i, sh in enumerate(R.SHOTS):
        if sh['type'] == 'insert': continue
        for a0, acts, t in speaking(sh):
            a = R.live(a0, t)
            if a is None or a['mode'] == 'lie' or a.get('_walking'): continue
            role = a['role']; c = R.CAST[role]; sgn = -1 if R.facing(a) == 'left' else 1
            others = [b for b in (R.live(b0, t) for b0 in acts if b0 is not a0) if b is not None]
            if others and not any((b['x'] - a['x']) * sgn > 0 for b in others) and (sh['setname'], role, 'face') not in seen:
                seen.add((sh['setname'], role, 'face')); n += 1
                print(f"FACING K{i + 1:03d} {sh['setname']} {role} faces {R.facing(a)}, away from {[b['role'] for b in others]}")
            _, talk_ = R.poses_of(a)
            if not talk_: continue
            r = reach(c['rig'], talk_, c['native']) * R.kpx(a, talk_); tip = a['x'] + a.get('dx', 0) + sgn * r
            for b in others:
                if abs(b['floor'] - a['floor']) > 0.25 * a['H']: continue
                bx = b['x'] + b.get('dx', 0); lo, hi = bx - 0.20 * b['H'], bx + 0.20 * b['H']
                if ((sgn > 0 and a['x'] < bx and tip > lo) or (sgn < 0 and a['x'] > bx and tip < hi)) and (sh['setname'], role, b['role']) not in seen:
                    seen.add((sh['setname'], role, b['role'])); n += 1
                    print(f"REACH  K{i + 1:03d} {sh['setname']} {role} -> {b['role']}: gap {abs(bx - a['x']):.0f}, arm {r / a['H']:.2f} H")
    print(n, 'staging problems')

if __name__ == '__main__':
    main()
