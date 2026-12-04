# Batch A notes: S05-S12 + D04 (source 02:10.597-06:05.799)

Ledger: `W/ledger_A.csv`, 28 verified shots. Times are given as clip-local seconds and source seconds (src). Frame numbers are clip-local
at 29.97 fps (src = clip start + f/29.97).

**How I measured.**
- Every out/<ID>_sheet.jpg and Frame_Sheets/<ID>_Frames.jpg was checked by eye, plus dense tiles (0.2-0.4 s steps) for every clip.
- Framing was measured on grid.py frames for every dialogue single and two-shot. Values are read from the 10 % grid, so allow about ±0.02.
- Camera motion comes from three sources: the json ORB transforms; my own ORB transforms between fade-free frames, plus region-masked transforms; and phase correlation on background strips for pans and scrolls.
- Speaker and gesture timing come from region frame-differences after background stabilisation (`tmp_A/events.py`), checked against zoomed crops.
- Helper scripts and images are in `W/tmp_A/`.
- Nobody has listened to the audio, so every speaker call is based only on what is visible.

## Corrections to the automatic split

- **S06 #0 (0-10.34 s): one shot, kept as one.** It contains 3 beats: the wife exits, a fast push-in, then a hold and fade. The sheet makes the push look like a cut-in, but frame stepping shows a continuous zoom.
- **S06 #1 (0.17 s fragment) is merged.** The boundary is set at the black frame f310 (src 180.213).
- **S09 #1: missed fade added.** The json row 18.12-26.09 s contains two shots: the woman's reaction single and the rich-room wide, joined by a dip to black at f641 (local 21.388, src 256.523). The json transform for that row is invalid (6 inliers).
- **S11 #3 (0.13 s fragment) is merged.** The boundary is set at the black frame f1106 (local 36.904, src 334.034).
- **S07 boundary moved.** It is set at the black frame f280 (9.343 s) rather than json f278.
- **S12 #5 starts at the near-black frame f556.** This is a hard cut to black, then a fade-in.
- **All clip boundaries S05→S12 are hard cuts.** I checked the last and first frames, and they match the pack's cut-candidate times.
- **No cut is hidden inside a long single.** I checked S05 #3, S10 #1 and S11 #1 for jump-cuts with diff peaks, all below 8 against cuts at 40-85, and with tiles.
- **Automatic MOVE flags that are false**, caused by a hand or body moving rather than the camera:
  - S05 #0 (ty -23)
  - S10 #0 (s 1.009): background strips give s=1.0000
  - S05 #3 and S09 #0 (json s≈0.99): background phase correlation is 0.0 px
- **S12 #3: the MOVE flag is right but the json value is wrong.** It is a horizontal pan, not ty 35.

## 1. Shot-grammar observations

**Speech singles**
- Size: medium close-up / close-up. Head height is 0.44-0.56 H, head top 0.08-0.17 H (typically 0.10-0.14), chin about 0.55-0.66 H.
- Heads are centred, at x≈0.49-0.55, in every single of the batch. There is no rule-of-thirds offset, unlike S04 #3 where the wife sits at x≈0.77. Lead room on the facing side is therefore about 0.35-0.45 W, often filled by a gesturing hand or a prop (plant, lantern).
  - Examples: S05 #0 (wife, 0.11/0.45), S05 #3 (husband, 0.14/0.54), S08 #0 (0.14/0.45), S10 #0 (0.10/0.51), S12 #2 (king, 0.08/0.48 incl. crown).
- Durations: 5.2-27.8 s, median about 9 s.
  - S10 #1 lasts 27.8 s (src 269.37-297.13).
  - S11 #1 lasts 23.8 s (src 306.37-330.16).
  - S09 #0 lasts 18.1 s.
  - S05 #3 lasts 15.4 s.
  - A long speech is held in one static single rather than broken up by cutaways.

**Reaction singles**
- They use the same setup as that character's speaking single and are short, 2.8-4.3 s:
  - S05 #1 (2.8 s)
  - S09 #1 (3.3 s)
  - S11 #2 (3.9 s)
  - S12 #2 (4.3 s)
- The listener's lips stay closed and only idle movement and blinks show.

**Two-shots**
- Used for the exchange and for gesture-heavy speech: S08 #2 (17.7 s, knees up, slow pull-out), S07 #0/#1 (full figure, slow push-in), and the S12 #5 treasury room.
- Two people facing each other sit at x≈0.24-0.32 and x≈0.66-0.75. Each head is about 0.19-0.27 H.
- Side-by-side "watching" two-shot: S06 #2, at x 0.29 and 0.68, both looking frame-left.

**Establishing shots (3.6-5.5 s)**
- Always slow push-ins:
  - S06 #1 cremation ground: 5.5 s, src 180.21
  - S09 #2 rich room: 4.7 s, src 256.52
  - S12 #1 court: 3.6 s, src 339.51
- Full figures are about 0.63 H tall (S06 #1) or heads about 0.13 H (S09 #2).

**Repeated setups**

The same crop is reused each time, with identical head position within ±0.03:
- S05: wife #0/#2/#4, husband #1/#3. The pattern is A-B-A-B-A.
- Woman: S08 #0 = S09 #1. Man: S08 #1 = S09 #0.
- Visitor: S10 #0 = S11 #0 = S11 #2. Host: S10 #1 = S11 #1. The pattern is V-H-V-H-V.
- King: S12 #2 = S12 #4.

**How scenes open and close**
- **Closing pattern (3 of 4 scene ends):** a silent reaction single, then a dip to black.
  - S06 #0: husband hold
  - S09 #1: woman
  - S11 #2: visitor
  - The exception is S07 #0, which fades out on the bedroom wide while the husband is still gesturing.
- **Opening pattern after black:** a wide shot or two-shot with a slow push (S06 #1, S07 #1, S09 #2), or a walking bridge (S11 #3, src 334.03).
- **S12 opens with a 1.6 s calendar card** (src 337.90-339.51, highlighted dates growing over 17→18→19), giving "time passes". It is followed by court wide → king CU → minister → king. S12 ends with a hard cut to black and a fade-in to a new room.

**Geography is consistent across reverses**
- S05: the wife looks frame-left and the husband frame-right.
- S08/S09: the woman looks right and the man left, matching the S08 #2 two-shot (woman left, man right).
- S10/S11: the visitor looks right and the host left, matching the S09 #2 wide (visitor x 0.28, host x 0.69).
- **Exception, S12:** the king (#2 and #4) and the minister (#3) both face and look frame-right. These are not matched reverses.

## 2. Camera

**Real moves (10 of 28 shots)**

| Shot | Local / src | Move | Rate and duration | Measurement |
|---|---|---|---|---|
| S06 #0 | f100-197, 3.34-6.57 s / 173.21-176.44 | Fast push-in | ×1.96 in 3.2 s (about +23 %/s geometric) | Per-5-frame scale goes 1.010 → 1.051 → about 1.03 → stops abruptly (1.002 at f195-200). The zoom is anchored near the top-left (fixed point about x 0, y 0.12 H), so the husband slides from x 0.27 to the centre. It starts the moment the exiting wife clears frame (about f100-105). Reliable: chained 5-frame steps have 500-900 inliers; the direct f100→205 check gives s 1.958 with 126 inliers. The json shows only 41 inliers. |
| S06 #1 | 10.8-15.9 s / 180.7-185.8 | Slow push-in | Linear about 1.5 %/s over 5 s | s 1.0754, tx -27.6, ty -11.5 (582 inliers). The two halves are equal (1.0377 / 1.0350). |
| S07 #0 | 0-9.3 s / 189.12-198.47 | Slow push-in | Linear about 1.6 %/s over 9.3 s, continuing through the fade-out | Steps of 1.006-1.013 per 20 frames; s 1.1471 overall (420 inliers). |
| S07 #1 | 9.8-15.2 s / 198.9-204.3 | Slow push-in | Linear about 2.0 %/s over 5.3 s, continuing through the fade-in | s 1.1090 (562 inliers). The json value (0.6958, 5 inliers) is invalid. |
| S08 #2 | 13.1-30.8 s / 217.42-235.14 | Slow pull-out | Linear about -1.0 %/s over the whole 17.7 s | 0.989-0.992 per 30 frames, total 0.8447 (509 inliers). |
| S09 #2 | 21.9-26.1 s / 257.0-261.2 | Slow push-in | Linear about 1.8 %/s | 1.5 % per 25 frames, total 1.0804 (664 inliers). |
| S11 #3 | f1122-1221, 37.44-40.77 s / 334.57-337.90 | Tracking walk (background scroll) | Constant +8.0 px/frame to the right (240 px/s ≈ 0.375 W/s) | Phase correlation; left and right strips agree. The character stays centred. |
| S12 #1 | 1.6-5.2 s / 339.51-343.11 | Slow push-in | About 1.6 %/s over 3.6 s | s 1.0592 (764 inliers). |
| S12 #3 | f285-342, 9.51-11.41 s / 347.41-349.31 | Pan right | Background slides left at a constant 4.75 px/frame, about 271 px = 0.42 W in 1.9 s | The pan is already moving on the first frame after the cut, and stops abruptly. |
| S12 #5 | 19.0-27.9 s / 356.9-365.8 | Slow pull-out | Linear about -1.3 %/s over 8.9 s | Halves 0.9453 / 0.9416, total 0.8908 (438 inliers). The json value (0.8168, 4 inliers) is invalid. Framing goes from knees-up to full body. |

**Easing**
- Slow pushes and pulls are linear, with no visible ease (equal halves).
- The one fast push (S06) eases out (decelerates) and stops abruptly.

**Static shots: 18.**
- S05 #0-#4
- S06 #2
- S08 #0, #1
- S09 #0, #1
- S10 #0, #1
- S11 #0-#2
- S12 #0, #2, #4
- S12 #3 is counted as a moving shot, although it is static after its 1.9 s entry pan.
- Every dialogue single is locked off except that entry pan. All the other moves are on wides, two-shots and bridges.

**Parallax: none found.**
- S07 #1: features on the characters and on the background scale identically (1.108-1.110 against 1.104-1.110), so it is a flat 2D zoom.
- S07 #0: the wife scales 1.148 against the background's 1.149.
- S11 #3: the background scroll is a single plane (both strips at 8.0 px/frame) under a fixed character layer.

**Background softness on close shots**
- There is no strong depth-of-field blur like S01/S02. Measured as Laplacian variance of background patches:
  - S01 parrot CU (blurred, for comparison): 4
  - Interior singles: 127-180
  - Wides: S09 #2 909, S12 #5 1108, S12 #1 391
- Close-up backgrounds look enlarged and slightly soft, not deliberately blurred (estimate).
- The softest backgrounds in batch A are the outdoor shots: S06 #2 (41) and S11 #3 (127, visibly soft).

## 3. Important framing checks

- **Over-the-shoulder / foreground listener framing:** none seen in S05-S12. Every single is clean, with only one person.
- **Dirty single: yes, once.** In S09 #1 (local 19.29-20.39, src 254.42-255.52, f578-611) the off-screen man's palm-up hand slides into the woman's single at the right frame edge (x≈0.93-1.0, y≈0.83-0.95, fingers pointing left, no bangle). It enters at f578, settles at f581, holds to f611, then leaves. This suggests the singles are crops of one shared layout (an estimate).
- **Own-hand slivers at frame edges** (the speaker's own hand, partly out of frame):
  - S05 #0, 5.84-7.94 s (src 136.44-138.54): wife's bangle and hand rest at the bottom-left edge.
  - S05 #4, 32.03-34.13 s (src 162.63-164.73): same.
  - S08 #0: the extended palm reaches x≈0.99 (src 204.3-212.2).
  - S09 #0: the palm sits in the bottom-left corner (x≈0.05-0.15, y≈0.95).
- **Partial people at frame edges:** in S12 #1 (src 339.51-343.11) seated courtiers are cut by the left (x 0-0.07) and right (x 0.93-1.0) frame edges.
- **Headless bodies:** none.
- **Dutch, overhead or low angles:** none. All shots are eye-level and level-horizon.
- **Split screen or picture-in-picture:** none.
- **Full-frame graphic:** S12 #0 calendar card.
- **Occlusion:** in S06 #0, f48-63 (local 1.60-2.10, src 171.47-171.97), the wife walks behind the husband. Her saree pixel count drops from about 21,000 to about 1,100, so she is drawn on a layer behind him.

## 4. Transitions

- **Dip to black, identical in all four cases:** 14-frame linear fade-out, 1 black frame (luma 0), 14-frame linear fade-in. That is 29 frames (0.97 s) in total. Luma steps are about 8-10 per frame.

| Scene change | Fade-out | Black frame | Fade-in |
|---|---|---|---|
| S06 | f296-309 (local 9.88-10.31, src 179.75-180.18) | f310 (src 180.213) | f311-324 (src 180.25-180.68) |
| S07 | f266-279 (src 198.00-198.43) | f280 (src 198.465) | f281-294 (src 198.50-198.93) |
| S09 | f627-640 (src 256.06-256.49) | f641 (src 256.523) | f642-655 (src 256.56-256.99) |
| S11 | f1092-1105 (src 333.57-334.00) | f1106 (src 334.034) | f1107-1120 (src 334.07-334.50) |

- **Cut to black, then fade-in:** S12, from the king CU to luma 9 at f556 (src 356.456), followed by a 14-frame fade-in f556-569 (src 356.46-356.89). There is no fade-out.
- **Camera moves continue through fades:** S07 #0 pushes into its fade-out, and S06 #1 / S07 #1 / S09 #2 / S12 #5 move during their fade-ins.
- **All other transitions are hard cuts,** including the cut to and from the calendar card (S12 0/1.602 s). No white flash, no dissolve, and no character opacity fade were seen in batch A.

## 5. Acting

### Mouth and listener behaviour

- **Mouth cadence:** lip drawings change every 4-5 frames (about 6-7 per second) throughout speech. Measured in S05 #2/#3, S08 #0 (f19, 24, 28, 40, 45, 50…), S08 #1 (f242, 247, 252…), S09 #0, S10 #0/#1, S11 #0/#1 and S12 #3/#4.
- **Listeners keep their lips closed.** Zero or isolated mouth-area changes in S05 #1, S06 #0 hold, S09 #1, S11 #2, S12 #2, and S06 #2 (both men).
- **Listener idle:** a continuous slow head sway of about ±2-3.5 px with a period of about 36-42 frames (about 1.2-1.4 s), plus blinks every 1.2-1.4 s. Measured by phase correlation on the face region with the background at 0.0.
  - S05 #1: sway period 36 frames; blinks 9.0 and 10.4 s
  - S06 #0: blinks 7.2, 8.4 and 9.8 s (src 177.1/178.3/179.7)
  - S09 #1: period about 40 frames; blinks 18.3, 19.7 and 21.1 s
  - S12 #2: period about 42 frames; blinks 6.4 and 9.0 s
  - S06 #2: green man blinks 16.0, 17.4 and 18.7 s
- **Speakers turn their heads** between 3/4 and frontal, with holds (S05 #3, S05 #4 at 31.2 and 36.4 s, S10 #0). The listener's sway is smaller and does not stop.

### Gesture timing

Measured from stabilised region diffs, given as raise / hold / lower.

| Shot | Gesture | Timing | Technique |
|---|---|---|---|
| S09 #0 (src 237.14 onward) | Man, palm-up toward frame-left | Raise f60-67 (8 frames), hold 30 frames, lower f98-116 (19 frames). Repeated identically at f215, f370 and f524: a period of 155 frames (5.17 s, src 237.1 / 242.3 / 247.5 / 252.6). | A looped gesture cycle |
| S08 #1, f294-350 (src 214.11-215.98) | Same man, same gesture | 8 / 30 / 19 frames | Tweened |
| S08 #0 / S08 #2 (src 204.3-212.2, 217.4-235.1) | Woman, right arm palm out toward the man | Arm changes take 12-13 frames, with holds of 38-62 frames (S08 #0: transitions f1, 60, 110, 170, 225; S08 #2: f395, 452, 502, 562, 617, 691, 750, 800, 860) | Tweened; the head turns with each arm change |
| S10 #1 / S11 #1 (src 269.5-296.2, 306.4-330.2) | Host, quick lean plus left-hand flick toward frame-left, eyes often closing | About 14 frames out-and-back, every ≈80 frames (2.67 s), 11 times in S10 #1 (f249…1048) and 9 in S11 #1 (f279…912) | A periodic loop |
| S07 #0 = D04 | Husband, hand to chest / arm folded | f9→30 (21-frame tween), hold f30-69 (40 frames, src 190.12-191.42), palm out to wife f72-80, neutral at f89 | Smooth frame-by-frame increase in the diff, so a tweened rotation, not a pose swap |
|  | Body turned 3/4 toward the wife | f135-153, hold f153-194 (42 frames), return f195-213 | Same |
|  | Raised open palm | f255-265 (src 197.63-197.97), shoulder height, x≈0.42, at the moment of the fade | Same |
| S05 #0 / #4 | Wife, hand flicks from bottom-left | Very short, 6-9 frames up-and-down (3.77-3.97 s, src 134.37; 29.96-30.16 s; 35.87-36.17 s; 37.54-37.74 s) | Close to a pose swap: hand frames appear for about 6 frames |
| S12 #3 (src 349.65-350.28, 351.48-352.12) | Minister, hand to chest | About 20-frame moves | Tweened |
| S12 #4 (src 353.49-354.05, 355.25-355.85) | King, palm-up | About 18-frame moves | Tweened |
| S12 #5 | King in the treasury | Arm changes of about 18 frames at f580, 651, 700, 771, 820 | Tweened |

### Pose library candidates

| Pose | Where | Notes |
|---|---|---|
| Neutral standing | S07 #0 husband f89-134 and f214-254; S07 #1 both | |
| Talking with palm-up | S08 #1 / S09 #0 man; S08 #0 / #2 woman; S12 #4 king | |
| Hand-to-chest | S08 #2 woman at 17.2-18.2 s (src 221.5-222.5); S07 #0 husband f30-69; S12 #3 minister | |
| Pointing / arm extended | S11 #1 host at the start (src 306.4) | |
| Concerned | S05 wife, S06 husband hold | |
| Smiling, explaining | S08 #1, S09 #0 man; S05 #4 wife's soft smile at 37 s | |
| Stern | S10 #1 host; S12 king | |
| Seated cross-legged on bed | S07 #0 / D04 wife | Held drawing |
| Seated on sofa | S09 #2 host; S10/S11 host chest-up | |
| Walking, upper body | S11 #3, background scroll plus bob | Feet not shown |
| Walking off frame | S06 #0 wife, about 0.24 W/s | |
| Lying | S06 #1 body on pyre | Held |

## 6. Motion and contact events

D04 is byte-identical to S07: the frame-md5 lists of the two files match exactly. Frame numbers below therefore apply to both (src = 189.122 + f/29.97).

### Seated wife: hip and bed contact

- **No sit-down transition.** She is already seated cross-legged on the mattress at f0 and stays seated until the fade (f266-279) and black (f280). There is no approach or release event to measure.
- **Held drawing.** After stabilising each frame to f0 by the background transform, her torso and leg regions show only warp-level residual (mean absolute 5-10, against 6-8 on the background picture region).
- **Contact geometry**, measured on grids at t=0.5 s and 8.0 s:
  - The bottom of the sari mound sits at y≈0.92 and y≈0.96.
  - The front edge of the mattress is at y≈0.93 and 0.95.
  - The yellow hem drapes just over the front edge of the mattress, so she reads as sitting at the very lip of the bed. The overlap is slight; whether it is intended or a small depth error cannot be told.
  - Her left hand's fingertips rest on the mattress top at x≈0.55-0.58, y≈0.85-0.88, and stay fixed for the whole shot with no sliding.
  - Her right hand rests on her knee at x≈0.77.
  - A bolster pillow sits behind her right hip (x≈0.85).
- **Scaling.** The push-in scales her and the bed together (1.148 against 1.149), so the contact stays locked.

### Standing husband

- His feet are never visible (cut at the shins), so there is no floor contact to check. He stands in front of the left end of the bed, and the layering is correct.
- **No contact between the two.** His arm moves are:
  - f9-30: up to chest and across
  - f72-80: palm toward her
  - f255-265: raised open palm
- At the closest point his hand is about 0.2-0.25 W away from the wife.

### Other motion events in batch A

- **S06 #0 wife exit:**
  - Centroid moves from 0.74 to 0.50 W in f0-30 (5 px/frame).
  - Passes behind the husband f48-63.
  - Back in view at x≈0.10 at f69-78.
  - Leaves at the left edge by about f105 (src 173.37).
  - The camera push starts at f100, as she clears frame.
  - Her legs are cut by the bottom of the frame, so her feet cannot be checked.
- **S11 #3 walk:**
  - The character's root is fixed while the background scrolls at 8.0 px/frame.
  - Vertical bob of 1.6-1.9 px/frame, reversing every 7 frames (about ±11 px, a 14-frame bob cycle).
  - The feet are out of frame, so the stride cannot be checked and there are no foot contacts to evaluate. The upper body bobs without a visible stride.
- **S12 #3 minister entry:**
  - The minister moves from x≈0.20 to 0.49 during the pan (f285-342), with a vertical bob of about 3.8 px/frame.
  - The shot opens mid-movement, cutting into an already moving pan.

## 7. Contradictions and refinements to REFERENCE_NOTES.md

1. **D04 adds nothing beyond S07.** It is the same 455 frames, byte-identical. As the notes already say, it is a held seated pose, not a sit-down transition, and it contains no hip-to-bed contact change.
2. **S10's description is wrong for this batch.** REFERENCE_NOTES describes "S10-S11: standing visitor and seated man establish relative status", and the S10 file name says "Standing_and_Seated". In fact S10 contains only two chest-up singles. The status-establishing wide (visitor standing x 0.28, host seated x 0.69) is S09 #2, at local 21.39-26.09 (src 256.52-261.23).
3. **"Framing changes mainly through edits/crops"** holds for dialogue: all 17 singles are static except the entry pan in S12 #3. But 10 of 28 shots do have real camera moves, mostly slow linear push/pull at 1-2 %/s on wides and two-shots.
4. **A real in-shot fast zoom exists.** S06 #0 is a ×1.96 push at src 173.21-176.44, and on frame sheets it looks like a cut-in. The note's warning against "turning edits into smooth zooms" also applies in reverse.
5. **Detected_Cut_Candidates.csv misses all four dip-to-black transitions in this range** (src ≈180.21, 198.47, 256.52 and 334.03). It lists only hard cuts. The json split also missed the S09 fade.
6. **"A tighter framing is not proof of a different 3D camera orientation" is supported.** In S09 #1, the partner's hand intrudes into the single, which suggests the singles are crops of a shared layout.
7. **Background blur.** The forest close-ups in S01/S02 are strongly blurred, but the interior close-ups in S05-S12 are not. They are only softer, enlarged plates. Do not apply heavy depth-of-field blur to interior singles.
8. **Measured timing the notes do not give:**
   - Mouth swaps every 4-5 frames.
   - The fade recipe is 14 + 1 + 14 frames.
   - Gestures are tweened over 8-21 frames, with holds of 30-62 frames. Recurring loops have periods of 155 frames (green man's palm-up) and about 80 frames (host's lean-flick).
   - The listener's head sway has a period of about 36-42 frames.
9. **Audio:** not listened to. Every speaker call is visual only. Shots where nobody visibly speaks (S06 #1, S06 #2, S09 #2, S12 #1) may carry narration; this is unverified.
