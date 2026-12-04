# Batch D notes: S29-S37 plus D09, D10, D11 (source 14:45.618-19:11.017)

Method. I looked at every `out/<ID>_sheet.jpg` and the pack's `Frame_Sheets/<ID>_Frames.jpg`, and checked them against dense contact sheets made at 0.2-0.7 s steps (`tmp_D/ov_*.jpg`). I stepped every original frame around each contact, using a frame-index decode at 29.97 fps (`tmp_D/fs.py`). Framing was measured on the 10 % grid with `grid.py` and with `tmp_D/mg.py`, which is the same grid with 5 % ticks. I checked camera moves again in two ways:
(a) ORB similarity using only keypoints in the outer 25 % margins (`tmp_D/bgsim.py`, labelled "margin ORB" below), so a moving centre character cannot pass as a camera move;
(b) phase correlation on a background strip, summed frame by frame (`tmp_D/bgpan.py`), for pans.

Speakers were judged from mouth crops sampled every 6-22 frames, with 8-20 samples per shot (`tmp_D/sp_*.jpg`, `c*.jpg`, `k*.jpg`). Times are given as clip-local seconds / source seconds. Nobody has listened to the audio, and every audio_events field reads UNVERIFIED.

Verified split: 48 S shots totalling 265.4 s, which equals the clip lengths, plus 6 D overlap rows that must not be added to runtime. Changes to the automatic split:
- S31 #4 (3-frame dark run) merged into the dip-to-black. The black frame is f581.
- S32 #4 merged into the dip-to-black; black frame f482.
- S34 #2 and #3 (0.1 s each) were false cuts inside a fast follow pan and are merged into one insert, f202-382.
- S36 #1 merged into the dip-to-black; black frame f92.
- S37 has a 4th auto shot, a single black frame f932, which the summary loop missed. It is kept as the end row.
- No missed cuts were found. Every in-shot "event" with a diff spike was checked and turned out to be a pose swap, a tween or a colour swap. Examples: S35 f96->97 white->gold swap; D09 gold ramp; S36 courtier opacity fade.

## 1. Shot grammar

- **Speech uses singles, not wides.** All 15 MCU singles (median 5.1 s, range 2.8-20.5 s) carry one speaker each: hero, king, courtier, pink-kurta man. The one exception is S30 #2 (11.88-30.80 / 922.69-941.61). It is an 18.9 s full-body wide where the parrot talks (beak opens at f390, f690, f720, f870) and the hero listens with a closed mouth. Bird dialogue is covered in the wide, and human dialogue in singles.
- **Couple two-shot as the "speaking from the floor" setup.** The couple (S34 #0/#4, S35 #2, S37 #2) is always one locked setup: wife x≈0.25, hero x≈0.63-0.71, both 3/4 to screen-right. The hero talks (S34 #4, S35 #2) while the wife listens with closed lips and staggered blinks. The same setup is also used silent as a reaction shot (S34 #0, S37 #2, the closing shot).
- **King single, two setups.**
  - Setup A (S33 #1, #3) is tight: crown top 0.12-0.15, chin ≈0.72, head about 0.57 H.
  - Setup B (S33 #5, S34 #3, S35 #3, S36 #3/#5, S37 #0) is a little wider: crown top 0.10-0.11, chin 0.57-0.62, head (crown to chin) 0.46-0.52 H. The king is always centred at x≈0.50 and near frontal, so his gaze sets the direction, not head placement.
- **Establishing.** The court opens with a very wide shot and a slow push-in, about 1.8 %/s (S33 #0, 0.00-3.24 / 1000.87-1004.10). The identical wide and the identical move are reused 7 s later (S33 #2). After every dip to black the court wide returns with new staging (S33 #4, S36 #1, S35 #1). Village scenes open with a very wide shot and a slow push (S32 #1, 2.07-7.94 / 967.80-973.67, 2.4 %/s).
- **Scene bridges.**
  - A calendar card with a growing red highlight (dates 17->21) shows time passing (S32 #0, 0.00-2.07 / 965.73-967.80). It is hard-cut in and out. This is the index's "white transition": a white graphic card, not a white flash.
  - A walking shot is another bridge (S31 #2, S31 #4, S36 #0 guards).
- **Repeated setups:** S30 #0 = S31 #0 (hero at the arch); S33 #0 = #2; couple setup ×4; king setup B ×6; courtier MCU ×2 (S36 #4/#7); onlooker pan S36 #6 = S37 #1.
- **Typical durations:** inserts 1.1-9.7 s, of which the hold on a frozen hand is 4-5.5 s; very wide shots 3.2-5.9 s; reaction singles 2.8-3.8 s; speaking singles 5-8 s, with one 20.5 s single (S37 #0); couple two-shots 3.7-7.8 s.
- **Endings.** The last shot (S37 #2) is a silent couple two-shot with a slow pull-out, followed by a hard cut to one black frame (S37 31.098 / 1150.98). There is no fade at the end.

## 2. Camera

Real moves (scale measured on background margins):

| Shot | Move | Duration | Rate | Inliers / confidence |
|---|---|---|---|---|
| S29 #1 (6.64 / 892.26), gem on ground | push-in 1.113 | 4.0 s | 2.8 %/s | 531 |
| S30 #2 (11.88 / 922.69) | pull-out 0.911 | 18.9 s | 0.47 %/s | 442 |
| S31 #5 (21.05 / 962.66) | push-in 1.079 | 3.07 s | 2.6 %/s | 626 |
| S32 #1 (2.07 / 967.80) | push-in 1.142 | 5.87 s | 2.4 %/s | 297 |
| S32 #2 (7.94 / 973.67) | push-in 1.127 | 3.77 s | 3.4 %/s | 172 |
| S32 #3 (11.71 / 977.44) | push-in 1.075 | ≈3.8 s before the fade | 2 %/s | 732 |
| S32 #4 (16.08 / 981.81) | pull-out 0.968 | 10.4 s | 0.3 %/s | 299 |
| S32 #5 (26.53 / 992.26) | push-in 1.118 | 3.8 s | 3.1 %/s | 95 |
| S33 #0 and #2 | push-in 1.057 | 3.2 s | 1.8 %/s | ≈830 |
| S33 #4 (18.65 / 1019.52) | push-in 1.028 | 3.5 s | 0.8 %/s | 819 |
| S35 #1 (7.44 / 1062.90) | pull-out 0.931 | 4.07 s | 1.7 %/s | 772 |
| S36 #1 (3.07 / 1080.95) | pull-out 0.943 | 4.7 s | 1.2 %/s | 834 |
| S36 #2 (7.84 / 1085.72) | **push-in 1.256** | 4.9 s | **≈5 %/s** | 149 (medium) |
| S37 #2 (24.93 / 1144.81) | pull-out 0.923 | 6.2 s | 1.25 %/s | 300 |

S36 #2 is the fastest push in the batch and runs while the courtier fades in.

Pans and truck moves:
- **Onlooker pan, S36 #6** (31.06-36.87 / 1108.94-1114.75): the background slides left at a constant 3.81 px per frame (≈114 px/s, 0.18 W/s), 660 px (1.03 W) in total, with no ease. The json value tx -324 (11 inliers) is wrong. The reuse in S37 #1 runs at ≈3.4 px per frame.
- **Tracking walks (background scroll, character held at frame centre):**
  - S29 #2: ≈5.4 px per frame (0.25 W/s).
  - S31 #2: ≈4.2 px per frame.
  - S31 #4: ≈7.7 px per frame.
  - S36 #0, guards: ≈3.7 px per frame.
  - The json transforms for these walks are unreliable (7-132 inliers).
- **Follow pans on props:**
  - S30 #1, parrot flight: diagonal, ≈ -5.6 / -3.3 px per frame. This is an estimate; phase-correlation response was only 0.1-0.5.
  - S29 #4 / D09: the pan follows the tossed gem for ≈3 s and changes direction. Unreliable (57 inliers).
  - S34 #2: a fast diagonal follow pan, f202-210 (6.74-7.04 / 1037.97-1038.27). It moves ≈28.5 px x and 25 px y per frame for 9 frames, 228×201 px in total, with no ease-in and a hard stop.
  - S35 #0: a slight eased tilt down while the hand lowers.

**Static shots: 22 of 48.** Seven auto-flagged MOVEs were actually character motion; margin ORB gave scale 1.0000 and phase-correlation shift 0. They are: S30 #0, S33 #1, S34 #1 (D10 hands), S36 #4, S36 #7, S31 #1, S37 #0. Pans and tracking are the only translations; every push and pull is a pure slow scale on a flat plate.

**Parallax:** none seen. Every move scales or translates the plate as a whole.

**Background blur on close shots:**
- Clearly blurred: the D10 hand-off insert, couple two-shots and courtier MCUs (lilac wall blurred), S32 #6 (pink man) and the gem inserts.
- King MCUs are sharp, because the throne itself is the background.
- Forest MCUs (S29 #0, S30 #0, S31 #0) are mildly soft.

## 3. Important checks

- **Over-the-shoulder or foreground-listener shot:** none seen.
- **Dirty single:** yes. Courtier MCU S36 #4 (20.32-28.26 / 1098.20-1106.14) and #7 (36.87-42.01 / 1114.75-1119.89). A sliver of the hero's face and shoulder (green kurta) sits at the left edge, x≈0.00-0.08. In S36 #2 the push leaves the hero half cut by the left edge (x≈0.04 at 12.6 s).
- **Frame-edge slivers of people:**
  - A guard's bare arm and spear sit at the left edge (x≈0-0.12, y≈0.7) in every couple two-shot: S34 #0, S34 #4, S35 #2, S37 #2. The rest of the body is never seen.
  - In S36 #6 and S37 #1 the turbaned minister enters and leaves half cut by the frame edges during the pan.
- **Headless bodies:** none, apart from the hand and arm inserts, which are deliberate prop inserts.
- **Dutch, overhead or low angle:** none. All shots are eye-level. The D10 and S34 #2 hand inserts are slightly high-angle detail views but not overhead.
- **Split screen or picture-in-picture:** none seen.
- **Eyeline in the S36 shot-reverse-shot does not mirror.** The king (S36 #3, 12.78-20.32 / 1090.66-1098.20) is near frontal with his pupils to screen-right, lead room ≈0.45 on the right. The courtier (S36 #4/#7) is 3/4 to screen-right, eyes right, lead room ≈0.45 on the right.
  - In the cut back and forth, both look the same way, so they do not appear to face each other.
  - By contrast, S35 does match: the couple look right (S35 #2) and the king looks left (S35 #3, 18.29-22.42 / 1073.74-1077.88).
  - The king's eyes switch between left and right within single shots (S33 #1, S37 #0), so his eyeline is not a reliable geography cue.

S36 framing, measured on grid frames:

| Shot | Time (clip / source) | head_top_y | head_h | Screen side | Facing / gaze | Lead room |
|---|---|---|---|---|---|---|
| King #3 | 13.0, 20.2 / 1090.9, 1098.1 | 0.11 (crown top); hairline ≈0.30 | 0.46 (crown to chin), chin 0.57 | x 0.50 | near frontal, gaze right | ≈0.45 right |
| King #5 | 29.0-30.9 / 1106.9-1108.8 | 0.11 | ≈0.50 | x 0.50 | eyes lowered / closed | reaction |
| Courtier #4 | 20.5, 28.1 / 1098.4, 1106.0 | 0.17 (hair) | 0.38 (chin 0.55) | x 0.49 | 3/4 right | ≈0.45 right |
| Courtier #7 | 37.0, 41.9 / 1114.9, 1119.8 | 0.14 | 0.41 | x 0.49 | 3/4 right | ≈0.45 right |
| Two-shot #2, start | 8.2 / 1086.1 | hero 0.08, courtier 0.14 | hero 0.30, courtier 0.26 | hero x 0.12, courtier x 0.50 | both right | — |
| Two-shot #2, end | 12.6 / 1090.5 | hero 0.05, courtier 0.12 | hero ≈0.40, courtier 0.33 | hero x 0.04, courtier x 0.45 | both right | — |

## 4. Transitions

- **Hard cuts:** all other shot changes, including every location change into and out of the calendar card (S32 0.00 and 2.07) and the final cut to black.
- **Dip to black, four instances, all with the same timing:** 15 frames of linear fade-out to luma ≈0.5, one black frame, then 15 frames of fade-in (≈0.5 + 0.03 + 0.5 s).

  | Clip | Fade-out | Black frame | Fade-in | Source of black frame |
  |---|---|---|---|---|
  | S31 | f566-580 | f581 | f582-596 | 961.0 |
  | S32 | f467-481 | f482 | f483-497 | 981.8 |
  | S33 | f544-558 | f559 | f560-574 | 1019.5 |
  | S36 | f77-91 | f92 | f93-107 | 1080.9 |

  Each one marks a time or location skip.
- **White flash:** none. The "white transition" in the index is the white calendar card.
- **Dissolve:** none between shots.
- **In-shot colour or opacity effects:**
  - Character opacity fade-in: the courtier "appears" in S36 #2, ≈f236-268 (7.88-8.94 / 1085.75-1086.82, ≈1.1 s), together with a push-in.
  - Prop colour ramp, gold reveal: the rock turns gold in S29 #4 (D09 f250-418, ≈5.6 s, linear luma 91.6 -> 121.6).
  - One-frame colour or drawing swap: the white blade/cloth becomes gold in S35 f96->f97 (3.20 / 1058.66). There is no transition frame.

## 5. Acting

Pose library candidates:
- **Talking, palm-up out to the side.** S29 #0 (0.50-5.14 / 886.12-890.76): the hero's screen-left arm is raised in a 10-frame tween (f15-24), held ≈121 frames (4.0 s) with small drawing changes, then lowered in 10 frames (f145-154).
- **Raised open hand.**
  - S30 #0: pose swaps at f25, f75 and f99 (single-frame changes), lowered by tween at f180-189.
  - S31 #0: tween at f96-105.
- **Courtier palm-up -> raised -> index point** (S36 #4): tweens at f613-626, f691-705 and f771-785, with holds of ≈65-80 frames (2.2-2.7 s).
- **King gesture cycle.** Throughout setup B and A there is a regular rhythm of a 19-frame tween every ≈52-54 frames:
  - S33 #3: f358, 412, 462, 516.
  - S33 #5: f676, 730, 780, 834, 884.
  - S36 #3: f473, 527, 573.
  - S37 #0: the hand is raised at f245-263, held ≈36 frames, lowered at f299-317; raised again at f349-367, lowered at f403-421; further tweens at f453-471 and f507-525.

  This looks like a looping raise / hold ≈1.2 s / lower / rest ≈1 s cycle laid under the dialogue (tween, not pose swap).
- **Head-tilt drawing swaps** appear in all MCUs: the king's crown or the courtier's hair suddenly sits at a different angle for a few frames.
- **Walking:** S29 #2, S31 #2, S31 #4, S36 #0. Walk in place with body bob over a scrolling background (cycle plus background scroll).
- **Seated:** the wife cross-legged on the bed in S31 #3 and #5 (held drawing). The king seated in all MCUs.
- **Hand-on-prop holds:** frozen held drawings for 1.1-5.5 s (S29 #3, S34 #2, S35 #0).

Listener behaviour:
- Closed lips, with blinks every ≈1.3-1.5 s. The king while listening (S36 #3 f383-480) blinks at f389, f431, f467 and f479.
- The couple's blinks are staggered rather than synchronised (S34 #0).
- The S36 #5 king reaction is almost frozen (activity 0.15), with eyes lowered.
- In S32 #2 and S32 #6 a silent single with only eye drift acts as a "thinking" beat.

Facing consistency: see section 3 for the S36 mismatch. The forest dialogue has a similar, milder one:
- In the wide S30 #2 the parrot is at screen-left facing right, and the hero is at screen-right facing left.
- The hero's singles (S30 #0, S31 #0) have him looking screen-right.
- The parrot's close-up (S31 #1) also faces screen-right.
- So hero and parrot look the same way across the reverse cut, and the hero's singles contradict the wide geography.
- This again suggests that character drawings are reused with a fixed facing rather than mirrored to match the geography.

## 6. Motion and contact events (frames at 29.97 fps)

### D09 = S29 local 10.644-25.192 (D09 frame + 319 = S29 frame). Gem pick-up and reveal

The pick-up is **never shown**.
- S29 #1 (6.64-10.64 / 892.26-896.26): the gem lies on the grass, untouched, with a slow push-in.
- Next comes the walk (D09 f0-111), with the hands below frame.
- Then D09 f112-145 (S29 f431-464, 14.38-15.52 / 900.00-901.13) cuts to the gem already in hand at the hip.
- Ownership changes across a cut.

At the hip, the gem is drawn **in front of the hand**. Only the fingertips and thumb peek out behind its upper edge, and no finger crosses the gem's front. It reads as "held" only by overlap, with no grip silhouette. It is a frozen held drawing for 34 frames.

Toss, D09 f146-149 (S29 f465-468, 4.872-4.972 / 901.13-901.23):
- f146: cut in. The gem sits in front of an upraised palm against the arch; thumb and fingertips are visible behind the top edges. This is a sits-near-open-palm pose, not a grip.
- f147: the fingers start opening.
- f148: the palm is fully open and the gem's right edge just touches the palm. This is the last contact.
- f149: first clear gap of ≈0.02 W, the release.
- Total from grip pose to release: 3 frames.
- The arm stays raised and drifts out of frame top-right by ≈f168 while the camera follows the gem.

Flight and rest:
- Flight lasts f149-238 (≈3.0 s, follow pan).
- f239-247: the gem slides to its rest at the right edge (x≈0.95, partly cut).
- f248: static.
- The gem **never touches the rock**; there is a gap of ≈0.1 W.
- Gold reveal: a linear colour ramp f250-418 (5.6 s), held f419-435.

### D10 = S34 local 0-6.74 (same frame numbers as S34). Hand-off, hero (green sleeve, left) to king (gold sleeve, right)

The camera is static; background strip shift 0.0 px. The json tx 349 is hand motion.

| Event | Frame | Time (local / source) | What happens |
|---|---|---|---|
| Approach | f111-132 | 3.70-4.40 / 1034.93-1035.63 | The king's hand tweens in from the right on every frame. At the same time the hero's arm extends right, carrying the gem at ≈0.0035 W per frame: gem x 0.33 -> 0.41. |
| Contact | f133 | 4.44 / 1035.67 | The fingertips meet at the gem's right edge. |
| Overlap ("grip") | f137-173 | 4.57-5.77 | The king's fingers slide over the gem face from f137 and lie over the hero's fingers by f144. Both hands lie **flat across the front of the gem**: the gem is layered behind both hands and no finger wraps an edge. It reads as a shared cupping rather than a grasp. |
| Transfer | f156-157 | 5.21-5.24 / 1036.44-1036.47 | Direction reverses. The hero's arm starts withdrawing left (green-sleeve area shrinks), and the gem starts moving right with the king's hand: gem x 0.475 at f155 -> 0.49 at f157 -> 0.53 at f165. |
| Release | f174 | 5.81 / 1037.04 | The hero's fingertips last touch the gem edge at f173. f174 is the first clear gap. |
| Carry | f174-201 | to 6.74 | The king's hand carries the gem right at ≈0.0085 W per frame: x 0.59 -> 0.82. Cut at f202. |

Both hands are on the gem for 41 frames (1.37 s), f133-173. The prop never teleports: it moves continuously and has a single visible owner on each side of the overlap window. One honest caveat: the gem slides under the hero's flat fingers without any grip change, so the hand-over is carried by layering, not hand shape.

### "D11" = set-down on the seat. The real footage is S34 #2, f202-382

D11 (17:24.010-17:27.613) actually contains the king's MCU, S34 #3. It shows no hand, gem or seat. The set-down is S34 6.740-12.779 / 1037.970-1044.010:
- f202: cut in. The king's hand **truly grips** the gem: fingers curl over the top and front facets, with the fingertips reaching the gem's middle.
- f202-210: a fast follow pan carries hand and gem down to his lap beside the gold lion armrest.
- f211: touch-down on the white dhoti/lap. The gem's bottom edge sits on the cloth line at y≈0.68.
- f211-218: the gem **slides ≈0.06 W left while in contact**, a skid easing into rest (gem x 0.545 -> 0.482).
- f219-382: a completely frozen held drawing for 5.5 s (diff ≈0.00). **No release in the shot**; the hand stays on the gem.

Layering: gem over the dhoti fold, hand over the gem, lion armrest behind. There is no interpenetration, but the 7-frame skid after contact is a minor contact flaw.

### S35 #0 (0.00-7.44 / 1055.45-1062.90). Gem and blade/cloth gold swap

A green-sleeved hand (the hero's?) holds the gem with a flat hand over its front, then lowers it ≈0.15 H over f0-96. A white curved object (a blade, or cloth with grey folds) slides in beneath it from the right. Contact begins around f90-96. At **f96->f97** the white object is replaced in a single frame by a yellow/gold copy, slightly offset. It settles over f97-99 and is frozen f100-222.

Continuity issue: S34 left the gem gripped on the king's lap, but here it is in a green-sleeve hand. The return is not shown.

### Other prop continuity

- S30 #2: the gem lies on the ground next to the gold pile.
- S31 #2 and #3: the hero carries it. The second pick-up is also off-screen.
- S31 #3: the gold bars on the bed and the gem in hand are both absent after the dip to black (S31 #5).

## 7. Corrections and refinements to REFERENCE_NOTES.md

1. **D11 is mislabelled.** "Hand sets gem down; stable seat contact and layering" is S34 local 6.74-12.78 (source 17:17.970-17:24.010), not 17:24.010-17:27.613. That range is the king's MCU (S34 #3).
2. **D09 / S29: "hand approaches gem; object contact" is not in the footage.** The approach and pick-up are skipped by cuts; the only on-screen contact is the open-palm toss and release. The gold reveal is a 5.6 s colour ramp on the rock, triggered at a distance.
3. **D10: "two hands meet around gem" is right, but they lie over the gem rather than around it.** The overlap is 41 frames, with transfer motion starting at f157 and release at f174. The camera is static; the automatic MOVE flag is wrong.
4. **S36-S37 "alternating king and courtier".** Confirmed as king MCU, courtier MCU, king, onlooker pan, courtier. But the king and courtier both gaze screen-right, so the reverse is not mirrored. The courtier singles are dirty singles with a sliver of the hero at the edge.
5. **"Mostly steady camera, framing via edits" holds.** 22 of 48 shots are static, and every move is a slow 0.3-3.4 %/s scale or a constant-speed lateral scroll. The exceptions are:
   - the 5 %/s push with the courtier's magic appearance (S36 #2);
   - a 9-frame whip-style follow pan in the seat insert (S34 #2).
6. **S32 "white transition"** is a white calendar card with an animated date highlight (time-skip graphic), hard-cut in and out. It is not a white flash or wipe.
7. **Dip-to-black timing is fixed:** 15 frames out, 1 black frame, 15 frames in, every time. The video ends with a hard cut to a single black frame, not a fade.
