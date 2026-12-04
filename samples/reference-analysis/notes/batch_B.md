# Batch B notes: S13-S20 (+ D05, D06 used to refine S15)

Source range 06:05.799-10:42.642 (365.799-642.642 s), 276.8 s, **38 verified shots** (ledger_B.csv).
Times are written as `clip local s / source s`. Frame numbers are clip-local at 29.97 fps.
D05 frame N = S15 frame 610+N. D06 frame N = S15 frame 950+N. D06 runs one frame past S15: its f200 is S16 f0.
I verified the mapping by mean absolute difference against S15 (best match at the expected frame, diff 2.3-4.4).

How I measured:
- Shot boundaries: per-frame diff and luma from out/*_shots.json, with every dark run checked frame by frame.
- Camera: ORB plus RANSAC similarity between the first and last clean frame of each shot, stepped every 30-110 frames to check linearity (tmp_B/meas.py).
- Where characters dominate the feature matches: a centre mask or a colour mask for ORB (tmp_B/d05bg.py), or phase correlation on background strips (tmp_B/strip.py).
- Framing: grid.py frames (tmp_B/frames/*_g1.jpg).
- Speaker/listener: 10-24 sampled face crops per shot (tmp_B/frames/*_m.jpg).
- Gesture timing: frame-difference runs in the arm region (tmp_B/act.py). Run boundaries are about ±1 frame.
- Head positions: template tracking (tmp_B/track.py).

Audio: UNVERIFIED (not listened) throughout.

## Corrections to the automatic split
| clip | auto | verified | evidence |
|---|---|---|---|
| S13 | 4 shots | 4 (unchanged) | Shot #3's MOVE flag is false. Stepped ORB stays at scale 1.000 and tx/ty within 1.4/4.4 px. The json ty -8.9 came from features on the king's bobbing body. |
| S14 | 4 | 3 | Auto #2 (f793-796) is the black frame plus the start of the fade-in. Merged into the kitchen shot. |
| S15 | 6 | 7 | **Missed dip-to-black inside auto #4.** The man's reaction close-up (f708-775) and the "wife lying on bed" wide (f776-942) are different shots: fade-out f762-775 (25.43-25.89 / 470.84-471.30), black f776, fade-in f777-791. Auto #4's camera values (0.0318 scale, 5 inliers) are meaningless. |
| S17 | 5 | 5 | Boundary moved from f476 to f477, the black frame. The camera values for auto #3 are invalid because the fade is included. |
| S19 | 3 | 4 | **Missed dip-to-black inside auto #0**: fade-out f127-140 (4.24-4.67 / 586.02-586.45), black f141, fade-in f142-156. Close-up of the green husband, then the village two-shot. This explains the json's 7/403 inliers. |
| S20 | 4 | 4 | **Missed dip-to-black inside auto #1**: fade-out f398-411 (13.28-13.75 / 631.93-632.40), black f412, fade-in f413-427. Sage single, then the kitchen two-shot. Auto #2 (f627-629) was the second black and is merged. |
| S16, S18 | 6, 5 | unchanged | All hard cuts (diff 39-80). No hidden cuts: no other diff peaks >13 and no dark frames. |

No false cuts from pose swaps were found in this batch. Every remaining diff peak >5 is either a tween (arm, body rotation), a fade ramp, or a background scroll.

## 1. Shot grammar
- **Speech is carried by static medium close-ups (MCU).** 24 of 38 shots are singles, and all 24 are static.
  - Single durations: median 7.1 s, mean 7.9 s, range 1.57 s (S18#1, 6.71-8.28 / 550.58-552.15) to 18.25 s (S19#3, 18.62-36.87 / 600.40-618.65).
  - Head top sits at 0.10-0.16 H and head height is 0.39-0.53 H. Two outliers:
    - S15#0 is a true close-up: head 0.66 H, top 0.065 (0-1.64 / 445.41-447.05).
    - S14#1 frames the king with the crown top lower, at 0.11-0.19.
  - The head centre is always at x ≈ 0.48-0.53. These are centred singles: about 0.5 W of "lead room" on the facing side and the same on the back. Rule-of-thirds placement is not used in this batch.
- **Reactions are the same MCU setup with closed lips.** Examples:
  - S15#4, husband: 23.62-25.89 / 469.04-471.30, blink at f732.
  - S16#0, neighbour: 0-3.07 / 483.78-486.85.
  The editors do not cut to a tighter or looser size for reactions.
- **Two-shots (knees or waist up) open or re-open scenes.** 10 in this batch, median 6.8 s. Every one of them moves (push, pull or drift).
  - S14#2 (26.46 / 437.44), S16#1 (3.07 / 486.85), S17#4 (19.39 / 540.87), S19#1 (4.70 / 586.49), S20#2 (13.75 / 632.40) and S20#3 (20.95 / 639.61) are all the first shot after a location change or fade.
- **Scenes close on a single that fades to black.** S14#1, S15#4, S19#0, S20#1 (all MCU) and S15#5 / S17#2 (wides).
- **Repeated setups are re-framed, not reused pixel-exact.** ORB between returns to the same setup:
  - S13 king #1 → #3: tx -6, ty +16 px.
  - S13 king → S14 king: scale 1.085.
  - S15 husband #1 → #4: scale 0.946.
  - S15 wife #0 → #2: scale 0.773.
  - S16 pink man #3 → #5: ty +22 px.
  - S18 pink #0 → #2: tx -15, ty +9.
  - S18#3 → S19#0: tx +10, ty -3.
  - S19#2 → S20#0: ty +33.
  - S19#3 → S20#1: ty -31.
  Only S13 minister #0 → #2 is near-identical (-2, -1.6 px). Treat each return as a new crop of the same background plate.
- Inserts: one, S17#1 (4.67-9.18 / 526.16-530.66). The sage's hand holds a blue object at the unconscious wife's temple. It sits between the establishing wide and the "recovered" three-shot. That cut replaces the whole healing action: no transition animation is shown.

## 2. Camera
24 shots are static: all singles, plus the edge cases S16#0 (1.1 % creep) and S19#2 (0.95 % creep), which I count as static. 14 shots move:

| shot | local / source | move | measured | rate |
|---|---|---|---|---|
| S14#0 | 0-17.68 / 410.98-428.66 | pull-out + drift | s 0.8918, tx +32.6, ty +11.0 | **linear** −0.61 %/s (0.9842 at 2.5 s, 0.9683 at 5 s … equal steps) |
| S14#2 | 26.46-34.43 / 437.44-445.41 | push-in | s 1.1514, tx -44.3, ty -30.6 (f809→1031) | ≈1.9 %/s, linear |
| S15#3 = D05 | 20.35-23.62 / 465.77-469.04 | push-in + pan left + tilt down, following the fall | s 1.491, tx +37.8, ty -246 (wife colour-masked, chained frame-to-frame) | ≈13 %/s push (0.4-0.6 % per frame, constant). Pan from f0. The tilt starts at D05 f41 (1.37 s). |
| S15#5 | 25.89-31.43 / 471.30-476.84 | push-in | s 1.0973, tx -16.1, ty -20.5 | 2.1 %/s |
| S15#6 = D06 | 31.47-38.37 / 476.88-483.78 | **background scroll / truck** with the carried pair | BG moves +7.7 px/frame to the right (phase correlation on the top band, r 0.6-1.0). About 1420 px in total, about 2.2 frame widths. Scale ≈1. | Static until about S15 f962-968, then constant speed with no ease-in. |
| S16#1 | 3.07-5.11 / 486.85-488.89 | push-in | s 1.0863, tx -18, ty -8 | 4.1 %/s (fastest), linear |
| S17#0 | 0-4.67 / 521.49-526.16 | push-in | s 1.1452, tx -49.5, ty -30.9 | 2.9 %/s |
| S17#1 | 4.67-9.18 / 526.16-530.66 | diagonal drift on the insert | s 0.997, tx +37.9, ty -29.5 (masked, 78-117 inliers; top and bottom halves agree) | ≈8 px/s right, 6.5 px/s up |
| S17#2 | 9.18-15.88 / 530.66-537.37 | very slow push | s 1.0383 (f275→462) | 0.6 %/s |
| S17#3 | 15.92-19.39 / 537.40-540.87 | diagonal drift | s 1.005, tx +32, ty -24 (masked, 173-289 inliers) | ≈11 px/s |
| S17#4 | 19.39-22.39 / 540.87-543.88 | push-in | s 1.1248, tx -39 | 4.0 %/s |
| S19#1 | 4.70-16.28 / 586.49-598.06 | push-in | s 1.1499, tx -44, ty -10 (f157→487) | 1.3 %/s, linear |
| S20#2 | 13.75-20.95 / 632.40-639.61 | push-in | s 1.0648 | 1.0 %/s |
| S20#3 | 20.95-23.99 / 639.61-642.64 | push-in | s 1.0313 | 1.25 %/s |

- Every stepped measurement shows **constant-rate (un-eased) moves**: equal scale increments per interval. Moves start at the first clean frame and are still running at the cut or fade.
- No real move happens inside a dialogue single.
- The S14#0 pull-out is the only pull-out. All other moves on a wide or two-shot are push-ins.
- The S15#3 tilt and the S15#6 scroll are the only moves motivated by action.
- **Parallax: none measured.** In D06 the left strip and the top band of the background both move 7.6-7.8 px/frame. The background is one flat plate scrolled behind a character layer.
- **Background blur:**
  - Strong depth-of-field blur in the exterior carry shot S15#6 / D06 and on the doorway behind S16#0 (visual check, not measured).
  - Interior single backgrounds (palace, blue kitchen, neighbour kitchen) look only mildly soft.
  - S15#0 and S15#2 use a plain blue wall with no detail.
- Unreliable values: D05's last 12 frames (f85-97) show a −0.6 to −1.0° per frame roll, −12° in total, with only 34-68 inliers after masking. I do not trust it.
  Before the masking, ORB locked onto the rotating body and reported −33° of rotation and ty +476. The json value for this shot is wrong for the same reason.

## 3. Important framing checks
- **Over-the-shoulder / foreground listener: none seen.** Every single is clean. The listener is never in frame.
- **Dirty single / edge intrusion:**
  - In the green husband's door single, a **palm-up hand enters from the RIGHT frame edge**:
    - S18#3: f677-733 and f832-888 (22.6-24.5 / 566.5-568.4 and 27.8-29.6 / 571.6-573.5).
    - S19#0: f42-109 (1.40-3.64 / 583.18-585.42).
  - The forearm is bare (his kurta has long green sleeves) and it does not connect to his visible left shoulder, which is at x≈0.65. It reads as an off-screen person's hand or a rig/arm placement artefact. I cannot tell which: low confidence on ownership.
  - Other edge hands in this batch are the speaker's own, with the sleeve cuff visible: S15#1 at 5.0 s / 450.4; S19#2; S20#0.
- **Dutch / overhead / low angle:**
  - No designed Dutch angle in the singles.
  - The S15#3 fall ends with a possible camera roll (about −12°, unreliable, see above). Visually, the floor planks run diagonal at 3.1-3.2 s.
  - S17#1 is a "higher" angle insert, looking down at the lying face.
  - No low angles.
- **Split screen / picture-in-picture: none seen.**
- **Frame-edge slivers:** the neighbour's pink sari appears as a sliver at the left edge from D06 f136 (S15 36.24 / 481.65). It widens to x 0.00-0.30 by D06 f158, then moves right at about 7.6 px/frame, i.e. it moves with the background.
- **Headless bodies:**
  - The neighbour's head stays above the top frame edge while her torso crosses behind the carried pair. Her sari top is at y 0.04 from D06 f150 to f198 (S15 36.7-38.37 / 482.1-483.78), about 1.6 s.
  - S17#1 shows a disembodied arm, which is acceptable for an insert.
  - In the S15#3 fall the husband is cut off at the right edge, leaving only a leg and sandal at 2.3-2.5 s of D05 (468.1-468.3).
- **Eyeline check (reverse cuts):**
  - Minister singles (S13#0, #2): head 3/4 to frame-right, pupils right. Consistent with his position on the left in the S14#0 wide.
  - King singles (S13#1, #3, S14#1): **head 3/4 to frame-LEFT but pupils pointed frame-RIGHT** in every sampled frame (f184, 200, 358, 420, 1080, 1300). The head direction is correct (minister on his left), but his gaze runs away from the partner.
  - All other pairs are consistent:
    - Pink man faces left and the green husband faces right (S17#4 → S18).
    - Neighbour woman right, pink man left (S16).
    - Husband left, sage right (S19/S20).

## 4. Transitions
- Hard cuts: 31, counting the 8 clip-start boundaries. I did not check the S12 → S13 boundary from S12's side. Dip-to-black: 7, all with the same structure.

| dip | fade-out | black | fade-in | source (black frame) |
|---|---|---|---|---|
| S14 | f779-792 | f793 | f794-808 | 437.44 |
| S15 (a) | f762-775 | f776 | f777-791 | 471.30 |
| S15 (b) | f929-942 | f943 | f944-958 | 476.88 |
| S17 | f463-476 | f477 | f478-492 | 537.40 |
| S19 | f127-140 | f141 | f142-156 | 586.49 |
| S20 (a) | f398-411 | f412 | f413-427 | 632.40 |
| S20 (b) | f614-627 | f628 | f629-643 | 639.61 |

- **Every dip is 14 frames of linear luma ramp down, exactly 1 black frame (luma 0-1), then 15 frames of linear ramp up: 30 frames, 1.0 s, with no black hold.** The luma step is about 7-11 units per frame.
- A dip marks a change of location or time: palace → home, collapse → bed, bed → carry, healer → village walk, home → sage, sage → home, home → neighbour.
- Camera moves continue through the fades (S14#2, S19#1, S20#2 push from the fade-in).
- No white flash, no dissolve between two images, no character opacity fade in this batch.

## 5. Acting
**Pose library candidates**
| pose | where (local / source) | how it is animated |
|---|---|---|
| neutral talking MCU | all singles | Held body. Mouth cycles. Head tilts and turns are small tweens. Body bob of 1-9 px (S13 king). |
| palm-up / palm-out | S13#1 5.41-10.81 / 371.21-376.61; S13#3 30.00-35.37 / 395.80-401.17; S18#0 0.57-2.67 / 544.45-546.55; S20#0 1.84-3.80 / 620.49-622.45; S20#1 6.04-13.18 / 624.69-631.83; S19#1 sage 8.48-15.78 / 590.26-597.56 | **Tweened arm rotation** (every frame differs). In S13 f160-177 the arm arcs up past shoulder height, then settles into the extended palm. |
| index raise | S13#1 8.71-10.34 / 374.51-376.14; S14#1 ≈24.5 / 435.48 | tween from palm pose |
| hand to chest | S15#2 12.1-14.1 / 457.5-459.5; S14#1 19.6 / 430.6; S20#2 19.5 / 638.2; S14#0 minister 0.5 / 411.5 | tween |
| raised "stop" palm | S16#5 32.3 / 516.1 | tween |
| laughing (eyes squeezed shut, open grin) | S15#1 1.64-8.48 / 447.05-453.89 | drawing swaps of eyes and mouth |
| shocked / still reaction | S15#4 23.62-25.43 / 469.04-470.84 | held head, one blink |
| faint / drowsy | S15#2 17.7-20.3 / 463.1-465.7 | lids half closed, mouth open |
| falling (standing → lying) | S15#3 / D05 | **Single rigid rotation** of the whole figure (section 6) |
| lying | S15#5 (on bed, 25.9-31.4 / 471.3-476.8); S17#0 (on floor, 0-4.67 / 521.5-526.2); S17#1 (face insert) | held drawing |
| carrying | S15#6 / D06 | Held two-character pose group, translated as one piece, with a walk bob |
| walking (no feet visible) | S17#3 15.9-19.4 / 537.4-540.9 | Waist-up. Head bob period about 15 frames, amplitude ±0.01 H. Background drift. No legs shown. |
| seated cross-legged | S17#0 sage | held |

**Gesture timing (frame-difference runs in the arm region)**
- Tween lengths are 8-19 frames (0.27-0.63 s). Holds are 31-49 frames (1.0-1.6 s).
- **Identical gesture blocks are reused.** S13#1 and S13#3 both run raise 13 / hold 31 / re-pose 18 / hold 37 / re-pose 18 / hold 31 / lower 13 frames (S13 f162-324 and f899-1060).
- The pink man's palm-up is raise 8 / hold 49 / lower 8 frames, used 4 times: S18 f17-80, f267-330, f935-998, and f511-576 with 11-frame tweens.
- The green husband's edge-hand block is in 8 / hold 31 / out 18 frames, used twice in S18#3 and again in S19#0 (13 / 41 / 13).
- Typical full gesture from raise start to lower end: 2.1 s (S18) to 5.4 s (S13).

**Listener behaviour**
- Closed lips with only blinks or eye shifts:
  - S14#0 king.
  - S15#4 husband (blink f732).
  - S16#0 neighbour (eyes shift left f30-40, blink f81).
  - S17#2 couple (wife blink f404).
  - S19#1 husband (blinks f231, f351, f472).
  - S20#2 husband (blink f542).
- Speakers also blink mid-line: S13#2 f600, S13#3 f1256, S15#0 f9, S15#2 f362.

**Facing:** consistent across reverse cuts except the king's gaze (section 3).

## 6. Motion & contact events (D05, D06), stepped at the original frame rate
**D05 / S15#3, upright → lying (S15 f610-707, 20.35-23.62 / 465.77-469.04)**
- I measured the body angle as the principal axis of the teal-sari mask, every frame (tmp_B/d05body2.py):
  - f0-1: −1.7°.
  - Rotation starts at **f2** (0.07 s / 465.83).
  - f12: 9.5°. f26: 24.1°. f33: 31.5°.
  - f47: 45.5°. f61: 53.7°. f75: 64.1°. f90: 77.4°. f97: 83.8°.
  - Average 0.9° per frame (≈27°/s), roughly linear. It is somewhat faster at the start (1.04° per frame for f2-33) than at f47-61 (0.6° per frame), then 0.84° per frame to the end.
  - No ease-out and no settle. Frames where the mask split were excluded (f34-46 outliers).
- **The figure rotates as one rigid piece.** There is no bend at hips or knees, the arms stay at the sides, and the head does not lag.
- The pivot is below the bottom frame edge. **The feet and the support point are never visible.**
- The camera pushes and tilts down with the fall, so on screen she slides from x≈0.35 to 0.6 and the floor rises into view.
- Approach → contact → hold → release:
  - Approach is f2-97.
  - **The contact (impact) is not shown.** The shot cuts to the husband's close-up at S15 f708 while she is still about 6° short of horizontal, and the background floor is diagonal under her.
  - After the next dip (S15 f777) she is shown **lying on the bed with a pillow**, not on the floor where she fell. The fade is a time skip.
  - In S17#0 she lies on the floor of a different room.
- Contact mistakes (honest):
  - In D05 f85-97 the body hovers in front of the bed with no ground contact or shadow.
  - The husband stands still beside her (f0-60) and does not react bodily during the fall.
- Faces: her eyes are half closed by about D05 f15 (0.5 s) and fully closed for the rest of the fall.

**D06 / S15#6, carrying (S15 f943-1149, 31.47-38.37 / 476.88-483.78)**
- Pose:
  - The wife's torso drapes diagonally across the front of the husband's body. Her chest is over his left shoulder (screen-right), her head hangs beyond it on screen-right with her face to camera and eyes closed.
  - His right forearm wraps horizontally round her hips at y≈0.88-0.93.
  - Her right hand (bangles) rests on his forearm at about (0.45, 0.78). Her left arm hangs straight down at screen-right (0.64, 0.95).
- Support points: his forearm under her hips, and her chest against his shoulder. Both characters' legs are cropped by the bottom frame edge, so foot contacts and walking legs are never shown.
- Layering: she is in front of his torso and he is in front of her lower body at the hand. It is coherent at a glance.
  - Physically this is unusual: a shoulder carry would put her torso behind his back. Here it hangs in front, so the upper body has no real support.
- **The pair is one rigid group**, measured with template tracking at D06 f0-198 (similar results on his face, her face and his hand):
  - Face drift: dx −0.072 W, dy +0.05 H over 6.6 s.
  - Common bob: ±0.007 H (±2.5 px), period about 15 frames. Low points at f23, 39, 54, 68, 80.
  - No secondary motion of her hanging head or arms.
- Events:
  - Fade-in ends at S15 f958 (D06 f8).
  - The background scroll starts around S15 f962-968 (D06 f12-18) at a constant 7.7 px/frame. The pair walks frame-left.
  - The neighbour's sari enters the left edge at D06 f136 (S15 f1086, 36.24 / 481.65). She travels with the background, so she is effectively standing in her doorway.
  - She passes **behind** the husband's head at about D06 f185 and behind the wife's head at about f196-198.
  - Cut at D06 f200 to S16 f0, her close-up at the same doorway.
- Contact mistakes: her head is cropped off the top of the frame for about 1.6 s (headless torso, D06 f150-198). No hold or release events exist: the carry is held from fade-in to cut.

## 7. Contradictions / refinements to REFERENCE_NOTES.md
- "S12-S14 … closer king/partner views carry dialogue": confirmed. S13 has **no two-shot**: all 4 shots are singles, despite the clip name "Palace_TwoShot". The palace two-shot is S14#0, and it is a slow linear pull-out (−0.61 %/s), not static.
- "Upright to lying, D05/S15 … inspect the support/pivot and contact frame":
  - The transition is a **single rigid-body rotation of about 86° over 3.2 s**, combined with a camera push of about 1.49× plus pan and tilt.
  - There is no pivot or contact frame on screen. The feet are below the frame, the impact is cut away, and she later lies on the bed rather than the floor.
- "Carrying, D06 … support points must remain coherent":
  - The carry is a held, rigid two-character pose. Walking is implied only by a background scroll (7.7 px/frame) and a ±2.5 px bob every 15 frames. Legs are cropped.
  - The D06 metadata says 6.683 s, but the file holds 201 frames (6.707 s), and its last frame is already S16 f0.
- "Most sampled shots are steady": refined for this batch. **Every single is static, and every wide or two-shot moves.** Moves are linear pushes of 0.6-4.1 %/s, plus one pull-out and two diagonal drifts.
- "Darkening separates locations": every fade here is a 30-frame dip (14 out, 1 black, 15 in) with no black hold.
- "S19 Village_Sage_TwoShot" and "S20 Sage_Reverse_and_Kitchen_Return": each clip also contains a hidden dip-to-black that the cut-candidate list misses:
  - S19 at 4.70 / 586.49.
  - S20 at 13.75 / 632.40.
  - S15 at 25.89 / 471.30 is also missing from Detected_Cut_Candidates.csv. That file lists 469.035, but nothing between 469.035 and 483.783.
- Detected_Cut_Candidates.csv also has no entries for the black frames at 437.44, 476.88 (listed only as 476.94 via the auto split), 537.40 and 639.61. Use luma, not the change score, to find dips.
