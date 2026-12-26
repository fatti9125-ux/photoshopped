"""Pose bank + expression presets for the cz3 cast.

Arm 'w' = wrist target relative to the shoulder, in the chest frame, side-neutral (x>0 = away from the body,
y down, z forward), in units of full arm length.  'pole' = which way the elbow points.  'palm' = palm normal.
Legs: 'foot' = (outward, forward) ground placement in units, 'lift' = height above ground; 'drop' lowers the pelvis.
"""
import math

HANG = dict(w=(0.10, 0.93, 0.08), pole=(0.3, 0.0, -1.0), palm=(-1.0, 0.0, 0.2), hand='relax')


def arm(w, pole=(0.3, 0.2, -1.0), palm=(-1.0, 0.0, 0.2), hand='relax', **k):
    d = dict(w=w, pole=pole, palm=palm, hand=hand); d.update(k)
    return d


SEAT = 0.40     # chair seat height for Bunty (units)

POSES = {
    'neutral': dict(),
    'talk_palm': dict(armL=arm((0.32, 0.38, 0.48), pole=(0.3, 1.0, -0.4), palm=(0.0, -1.0, 0.25), hand='palmup'), head=(0, 0, 3)),
    'talk_two': dict(armL=arm((0.36, 0.40, 0.50), pole=(0.4, 1.0, -0.3), palm=(0.1, -1.0, 0.3), hand='palmup'),
                     armR=arm((0.30, 0.44, 0.48), pole=(0.4, 1.0, -0.3), palm=(0.1, -1.0, 0.3), hand='palmup'), lean=4),
    'chest_self': dict(armR=arm((-0.42, 0.46, 0.34), pole=(0.6, 0.8, -0.2), palm=(0.0, 0.0, -1.0), hand='flat'), head=(0, -6, -4), lean=-3),
    'pinch': dict(armL=arm((0.12, 0.22, 0.58), pole=(0.5, 1.0, -0.2), palm=(-0.6, 0.0, 0.6), hand='pinch'), head=(4, 4, 3)),
    'point_up': dict(armL=arm((0.20, -0.92, 0.18), pole=(1.0, 0.0, 0.0), palm=(-0.3, 0.0, 1.0), hand='point', fdir=(0.15, -1.0, 0.1)), head=(0, -18, 0)),
    'point_out': dict(armL=arm((0.95, 0.02, 0.22), pole=(0.0, 1.0, -0.3), palm=(0.0, 0.3, 1.0), hand='point'), head=(35, 0, 0)),
    'point_down': dict(armL=arm((0.42, 0.72, 0.50), pole=(0.3, 0.0, -1.0), palm=(-0.5, 0.0, 0.6), hand='point'), head=(0, 22, 0), lean=6),
    'fold_arms': dict(armL=arm((-0.52, 0.44, 0.36), pole=(1.0, 0.5, -0.2), palm=(0.0, 0.2, -1.0), hand='flat'),
                      armR=arm((-0.48, 0.38, 0.44), pole=(1.0, 0.6, -0.2), palm=(0.0, 0.2, -1.0), hand='flat'), head=(0, -5, -4)),
    'hands_hips': dict(armL=arm((0.36, 0.56, -0.04), pole=(1.0, -0.2, -0.3), palm=(-0.8, 0.0, -0.5), hand='fist'),
                       armR=arm((0.36, 0.56, -0.04), pole=(1.0, -0.2, -0.3), palm=(-0.8, 0.0, -0.5), hand='fist'), lean=-4),
    'clasp': dict(armL=arm((-0.16, 0.60, 0.46), pole=(0.6, 0.6, -0.4), palm=(-1.0, 0.0, 0.0), hand='grip'),
                  armR=arm((-0.12, 0.62, 0.42), pole=(0.6, 0.6, -0.4), palm=(-1.0, 0.0, 0.0), hand='grip'), head=(0, 6, -5)),
    'fear': dict(armL=arm((0.30, -0.10, 0.52), pole=(0.6, 1.0, -0.2), palm=(0.0, 0.0, 1.0), hand='open'),
                 armR=arm((0.26, -0.06, 0.50), pole=(0.6, 1.0, -0.2), palm=(0.0, 0.0, 1.0), hand='open'),
                 lean=-10, drop=0.05, legL=dict(foot=(0.16, 0.02)), legR=dict(foot=(0.16, -0.04)), head=(0, 6, 0)),
    'anger': dict(armL=arm((0.28, 0.02, 0.60), pole=(0.6, 1.0, -0.2), palm=(-0.5, 0.0, 0.8), hand='fist'),
                  armR=arm((0.20, 0.70, 0.18), pole=(0.6, 0.2, -1.0), palm=(-1.0, 0.0, 0.0), hand='fist'), lean=12, head=(0, -6, 0)),
    'sad': dict(armL=arm((0.02, 0.90, 0.20), pole=(0.3, 0.0, -1.0), palm=(-1.0, 0.0, 0.0)), armR=arm((0.02, 0.90, 0.20), pole=(0.3, 0.0, -1.0), palm=(-1.0, 0.0, 0.0)),
                lean=12, head=(0, 22, 0), drop=0.01),
    'laugh': dict(armR=arm((-0.22, 0.66, 0.36), pole=(0.7, 0.6, -0.3), palm=(0.0, 0.0, -1.0), hand='flat'),
                  armL=arm((0.38, 0.30, 0.40), pole=(0.5, 1.0, -0.2), palm=(0.0, -0.6, 0.6), hand='open'), lean=-10, head=(0, -14, 6)),
    'smug': dict(armR=arm((-0.36, 0.48, 0.30), pole=(0.6, 0.8, -0.2), palm=(0.0, 0.0, -1.0), hand='flat'),
                 armL=arm((0.36, 0.56, -0.04), pole=(1.0, -0.2, -0.3), palm=(-0.8, 0.0, -0.5), hand='fist'), head=(0, -12, -5), lean=-5),
    'sit': dict(drop=None, sit=True, legL=dict(foot=(0.13, 0.34)), legR=dict(foot=(0.13, 0.32)),
                armL=arm((0.02, 0.55, 0.52), pole=(0.3, 0.2, -1.0), palm=(-0.3, 1.0, 0.0), hand='relax'),
                armR=arm((0.02, 0.55, 0.52), pole=(0.3, 0.2, -1.0), palm=(-0.3, 1.0, 0.0), hand='relax')),
    'sit_talk': dict(drop=None, sit=True, legL=dict(foot=(0.13, 0.34)), legR=dict(foot=(0.15, 0.30)),
                     armL=arm((0.32, 0.36, 0.52), pole=(0.3, 1.0, -0.4), palm=(0.0, -1.0, 0.25), hand='palmup'),
                     armR=arm((0.02, 0.55, 0.52), pole=(0.3, 0.2, -1.0), palm=(-0.3, 1.0, 0.0)), lean=6, head=(-10, 0, 3)),
    'crouch': dict(drop=0.26, legL=dict(foot=(0.20, 0.10)), legR=dict(foot=(0.18, -0.05)), lean=28,
                   armL=arm((0.10, 0.55, 0.60), pole=(0.3, 0.6, -1.0), palm=(-0.6, 0.5, 0.4), hand='relax'),
                   armR=arm((0.10, 0.60, 0.55), pole=(0.3, 0.6, -1.0), palm=(-0.6, 0.5, 0.4), hand='relax'), head=(0, -20, 0)),
    'walk_a': dict(legL=dict(foot=(0.10, 0.20)), legR=dict(foot=(0.10, -0.20), lift=0.0), drop=0.035,
                   armL=arm((0.08, 0.88, -0.28), pole=(0.3, 0.0, -1.0)), armR=arm((0.08, 0.86, 0.32), pole=(0.3, 0.0, -1.0)), lean=4),
    'walk_b': dict(legL=dict(foot=(0.10, 0.0)), legR=dict(foot=(0.10, 0.02), lift=0.09), drop=-0.01,
                   armL=arm((0.08, 0.92, 0.02), pole=(0.3, 0.0, -1.0)), armR=arm((0.08, 0.92, 0.0), pole=(0.3, 0.0, -1.0)), lean=4),
    'run': dict(legL=dict(foot=(0.10, 0.28)), legR=dict(foot=(0.10, -0.30), lift=0.18), drop=0.06, lean=16,
                armL=arm((0.15, 0.35, -0.45), pole=(0.2, 1.0, 0.0), hand='fist'), armR=arm((0.10, 0.25, 0.55), pole=(0.2, 1.0, -0.5), hand='fist')),
    'phone': dict(armR=arm((-0.12, 0.28, 0.60), pole=(0.5, 1.0, -0.3), palm=(0.15, 0.25, -1.0), hand='grip', prop='phone', fdir=(0.15, -1.0, -0.2)),
                  head=(0, 20, 0)),
    'reach': dict(armL=arm((0.22, -0.18, 0.92), pole=(0.3, 1.0, 0.0), palm=(0.0, 0.6, 0.6), hand='open'), lean=10, head=(0, -6, 0)),
    'think': dict(armR=arm((-0.10, 0.05, 0.50), pole=(0.6, 1.0, -0.2), palm=(-0.2, 0.0, -1.0), hand='relax', fdir=(0.0, -1.0, 0.1)),
                  armL=arm((-0.30, 0.55, 0.40), pole=(0.8, 0.6, -0.3), palm=(0.0, -1.0, 0.0), hand='flat'), head=(-6, -10, 6)),
}

FACES = {
    'calm': dict(eyes='open', mouth='rest', brows=(0.1, 0, 0)),
    'happy': dict(eyes='open', mouth='smile', brows=(0.4, -0.2, 0), cheek=0.6),
    'smug': dict(eyes='half', mouth='smirk', brows=(0.0, 0.2, 1.0), look=(0.5, 0.0)),
    'confused': dict(eyes='open', mouth='frown', brows=(0.4, -0.8, 1.4), look=(-0.4, -0.3)),
    'skeptical': dict(eyes='squint', mouth='rest', brows=(0.0, 0.6, 1.6), look=(0.6, 0.0)),
    'embarrassed': dict(eyes='open', mouth='e', brows=(0.4, -0.8, 0), look=(-0.7, 0.2), blush=True),
    'furious': dict(eyes='angry', mouth='clench', brows=(-0.3, 1.4, 0), jaw=0.15),
    'terrified': dict(eyes='tiny', mouth='scream', brows=(1.2, -1.0, 0), jaw=0.8, sweat=True),
    'sobbing': dict(eyes='closed', mouth='frown', brows=(0.6, -1.2, 0)),
    'laughing': dict(eyes='happy', mouth='laugh', brows=(0.6, -0.2, 0), cheek=1.0, jaw=0.35),
    'sleepy': dict(eyes='sleepy', mouth='small', brows=(-0.2, 0.0, 0)),
    'surprise': dict(eyes='wide', mouth='o', brows=(1.0, -0.2, 0), jaw=0.3),
    'deadpan': dict(eyes='half', mouth='rest', brows=(-0.1, 0.0, 0)),
    # V4 additions: each changes lids/whites, brows, jaw/cheek and mouth together
    'panic': dict(eyes='tiny', mouth='grimace', brows=(1.3, -1.2, 0.4), jaw=0.25, eyek=(1.25, 0.95), sweat=True),
    'frustrated': dict(eyes='squeeze', mouth='grimace', brows=(-0.4, 1.4, 0), jaw=0.1, cheek=0.5, crease=True),
    'disgust': dict(eyes='squint', mouth='flat', brows=(-0.2, 0.8, -1.2), cheek=0.6, crease=True, eyek=(0.8, 1.0), look=(0.5, 0.1)),
    'annoyed': dict(eyes='half', mouth='flat', brows=(-0.3, 0.7, 0.0), look=(0.6, 0.0)),
    'sad': dict(eyes='sad', mouth='wobble', brows=(0.5, -1.3, 0), look=(0.0, 0.6)),
    'determined': dict(eyes='angry', mouth='smirk', brows=(-0.2, 1.0, 0), jaw=0.0),
    'suspicious': dict(eyes='squint', mouth='flat', brows=(-0.1, 0.5, 1.6), eyek=(0.85, 1.15), look=(0.8, 0.0)),
    'bored': dict(eyes='sleepy', mouth='flat', brows=(-0.3, 0.0, 0), look=(0.0, 0.3)),
    'proud': dict(eyes='happy', mouth='smirk', brows=(0.5, -0.2, 0.6), cheek=0.6),
    'sheepish': dict(eyes='open', mouth='grimace', brows=(0.6, -1.0, 0), blush=True, look=(-0.6, 0.3), eyek=(1.0, 0.9)),
    'yell': dict(eyes='angry', mouth='yell', brows=(-0.5, 1.5, 0), jaw=0.9, crease=True),
    'realize': dict(eyes='wide', mouth='small', brows=(1.2, -0.3, 0.8), jaw=0.15, eyek=(1.2, 0.9)),
    'dreamy': dict(eyes='half', mouth='smile', brows=(0.8, -0.6, 0), cheek=0.5, look=(-0.3, -0.8)),
}

VISEMES = ['rest', 'mbp', 'small', 'e', 'a', 'o', 'u', 'fv', 'clench', 'smirk', 'laugh', 'scream']
