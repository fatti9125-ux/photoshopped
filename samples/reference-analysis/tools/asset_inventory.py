import csv, sys, collections
import render_full as R
out = sys.argv[1]
rows = []
use = collections.defaultdict(set); bguse = collections.defaultdict(list); props = collections.defaultdict(set)
for name, s in R.SETS.items():
    bguse[s.get('bg')].append(name)
    for a in s.get('actors', []):
        if a['role'] == '_prop': props[a['kind']].add(name)
        elif a['role'] in R.CAST: use[a['role']].add(f"{name}:{a['mode']}")
        if a.get('hold'): props[a['hold'].get('kind', 'hold')].add(name)
        if a.get('table'): props[a['table']].add(name)
        if a['role'] == '_chulha': props['chulha'].add(name)
        if a['role'] == '_dtable': props['dining_table (tablecloth to the floor)'].add(name)
        if a['role'] == '_chair': props['dining_chair'].add(name)
for role, c in R.CAST.items():
    modes = [k for k in R.POSE_KINDS if c.get(k)] + (['hold'] if c.get('hold') else [])
    rows.append(dict(asset_type='character', asset_id=role, source=f"fla:{c['rig']}", native_facing=c['native'],
        capabilities=' '.join(modes), lip_sync='yes (talk pose mouth swap)' if c.get('stand', (0, 0))[1] else 'no talk pose',
        blink='yes' if role != 'Riya' else 'NO blink symbol (known gap)', limits='crowd only; never framed' if c.get('crowd') else '',
        used_in='; '.join(sorted(use[role]))[:300]))
for bg, sets in bguse.items():
    if bg: rows.append(dict(asset_type='background', asset_id=bg, source='story/bgs or drive_bgs (3840x2160)', horizon_y=R.HZ.get(bg, ''),
        used_in='; '.join(sets)))
for k, sets in props.items():
    rows.append(dict(asset_type='prop', asset_id=k, source='props2.py (drawn) / FLA library', used_in='; '.join(sorted(sets))))
f = ['asset_type','asset_id','source','native_facing','capabilities','lip_sync','blink','horizon_y','limits','used_in']
with open(out, 'w', newline='') as fh:
    w = csv.DictWriter(fh, f); w.writeheader(); [w.writerow({k: r.get(k, '') for k in f}) for r in rows]
print(len(rows))
