# Batch C notes: S21–S28, D07, D08, D12

Clips: S21–S28 (source 642.642–885.618 s), D07 (735.0–741.24), D08 (714.414–718.785), D12 (179.0–189.122).
Times are given as clip-local time and source time. Frame numbers are original decoded frames at 29.97 fps (`f/29.97 = local s`).
Ledger: `W/ledger_C.csv`, 34 verified shots. The ledger has no D-clip rows because D07 and D08 repeat S24#1 and S23#1, and D12 belongs to S06 (another batch).
Working images and scripts: `W/tmp_C/`.

**Methods**
- **Cuts:** I re-scanned every frame of every clip with two measures. The first is the raw mean absolute difference. The second is a difference after normalising luma, which catches cuts hidden inside fades.
- **Fades:** per-frame mean luma, taken from the json and checked with my own decode.
- **Camera:** ORB features + RANSAC similarity, chained every 15–30 frames over the full-luma part of each shot (`tmp_C/camchain.py`). In the ledger, cam_tx/ty use the json's convention (the raw affine translation). In these notes, "centre shift" means the movement of the frame centre.
- **Framing:** `grid.py` frames, plus zoomed crops with 0.02-step rulers (`tmp_C/hgrid.py`).
- **Speaker:** face crops at 6–12 times per shot (`tmp_C/crops.py`), plus a mouth-box activity trace (`tmp_C/mouth.py`).
- **Gestures:** a frame-difference event detector on the arm region (`tmp_C/events.py`).
- **Feet and head (D07):** per-frame blob tracking (`tmp_C/feet_d07.py`, `tmp_C/track_d07.py`).
- **Audio:** none of this involved audio. Nobody listened to it.

## 0. Corrections to the automatic shot split

| Clip | Auto | Verified | Change |
|---|---|---|---|
| S21 | 4 | 4 | Kept. The shot-2/3 boundary moves to the black frame, f803 (26.793 s, src 669.435). |
| S22 | 5 | 5 | Kept. All four are hard cuts (diff ≈48). |
| S23 | 5 | 5 | Kept. The MOVE flag on #2 is a real pull-out. The MOVE flag on #4 is caused by the head moving, not the camera. |
| S24 | 8 | 7 | Merged auto #6 (f1020–1023, mid fade-in) into the next shot. Boundaries are at the black frames f66 and f1018. |
| S25 | 5 | 4 | Merged auto #2 (f431–433, a 0.1 s mid-fade fragment). The boundary is the black frame f432. |
| S26 | 4 | 3 | Merged auto #2 (f816–818, mid-fade). The boundary is the black frame f819. |
| S27 | 3 | 3 | Kept. #2 is a single 22.7 s two-shot. The speaker changes inside it, with no cut. |
| **S28** | **2** | **3** | **Added a missed dip to black: kitchen fades out f72–85, black f86 (2.870 s, src 869.502), rich room fades in f87–100.** The second dip has its black frame at f366 (12.212 s, src 878.845). |

S28 montage check: the structure-diff scan of all 569 frames found no peaks except the two dips. The luma trace shows exactly two V-shaped dips. Each location therefore plays as one held shot:
- kitchen tail: 2.9 s
- rich room: 9.3 s, push-in
- forest: 6.8 s, push-in

No dissolves, white flashes or extra cuts were found in any batch-C clip.

## 1. Shot-grammar observations

- **Sizes by purpose.**
  - Speech is carried by singles: 12 shots, 4.4–22.8 s, median ≈8 s. Medium close-ups dominate, with head_h 0.35–0.48 H and head top at 0.09–0.15. There are 3 close-ups with head_h 0.52–0.64: S23#4, S24#0 and S25#0.
  - Exchanges within one location use side-by-side two-shots: 8 shots, 2.9–22.7 s, head_h 0.17–0.40.
  - Silent reaction singles close scenes: S21#2 (3.8 s, src 665.632) and S24#0 (2.2 s, src 733.533).
- **Head size and lead room.** Singles are centred (head x 0.45–0.53), not placed on thirds. The facing side keeps ≈0.30–0.40 W of lead room, which gesture arms often fill (S22, S26).
- **Repeated setups.** The same framings are reused again and again. All of these were confirmed by ORB matching between the shots: scale ≈1.00, many inliers.
  - The S21#3 three-shot reappears at S23#0 (scale 0.988). The whole of S22 is cut-in material inside that master.
  - The S22 vest single is used 3×. The S22 green+pink two-shot is used 2×.
  - The pink single in S25#3 is reused at S26#1 (0.9995).
  - The vest+pink two-shot appears at S27#0 and S27#2 (0.9993).
  - The kitchen two-shot appears at S27#1 and S28#0 (0.987).
  - The S21 green single is used at #0 and #2: same scale, with a +13/+10 px offset.
- **Scale ladder at one location.** On the terrace, the vest man's head_h goes from 0.14 (S21#3 three-shot) to 0.35 (S22 single) to 0.48 (S26#0). The S26 single is 1.33× tighter than the S22 single (ORB).
- **How a scene closes and opens.** The pattern is very regular.
  - Close: a silent single, or the tail of a two-shot, then a dip to black. Examples: S21#2, S24#0, S24#5, S25#1, S26#1, S28#0, S28#1.
  - Open: a wide, two-shot, three-shot or group shot after the dip, almost always with a slow push-in. Examples: S21#3, S25#2, S26#2, S28#1, S28#2, and D12#1. S24#1 opens with a follow pan instead. S24#6 (static) is the only exception.
- **Inserts.** The two inserts sit back to back between the three-shot and the couple: S23#1 thumbprint (3.5 s) and S23#2 coins (3.9 s, pull-out). Both are filmed looking down on a table.
- **Intercutting.** S27 cuts terrace/home → kitchen → home. S27#1 is a 7.6 s intercut of the couple between two halves of the same vest+pink conversation.

## 2. Camera

**Totals: 34 shots. 23 static. 11 with real moves.** For every move listed below, the background landmarks move together, checked with chained ORB at hundreds to thousands of inliers per step.

| Shot | Local / source | Move | Rate |
|---|---|---|---|
| S21#3 | 26.79–36.57 / 669.44–679.21 | slow push-in, 1.1606 over 9.2 s (f819–1095), centre +14.6 px down | ≈1.7 %/s, already running during the fade-in (json incl. fade 1.1757) |
| S23#2 | 4.37–8.24 / 718.79–722.66 | slow **pull-out**, 0.8405 (json, 180 inl; chained 0.835) | ≈ −4.3 %/s, 3.9 s |
| S23#3 | 8.24–11.14 / 722.66–725.56 | push-in, 1.0677 (json; chained 1.0755) | ≈2.6 %/s, 2.9 s |
| S24#1 | 2.20–7.71 / 735.74–741.24 | **pan left following the walker**. The background translates +1.21 px/frame (36.2 px/s) to the right, scale 0.9994, ty 0 | 179 px over 4.9 s |
| S24#2 | 7.71–12.21 / 741.24–745.75 | push-in, 1.1093 (json; chained 1.1167, centre +15.8 px down) | ≈2.5 %/s, 4.5 s |
| S24#5 | 24.93–33.97 / 758.46–767.50 | **background scroll / tracking**. The plate translates +4.98 px/frame (149 px/s) to the right for 8.5 s (1270 px), with a slight upward drift (−0.1 px/f). The character is held on screen. | json invalid (5 inliers); chained 450–850 inliers/step |
| S25#1 | 6.81–14.41 / 781.05–788.66 | push-in, 1.160 over 7.1 s (centre +23.6 px down) | ≈2.2 %/s |
| S25#2 | 14.41–18.22 / 788.66–792.46 | push-in, 1.1146 (json, incl. fade-in; full-luma part 1.0988) | ≈3.0 %/s |
| S26#2 | 27.33–31.80 / 828.03–832.50 | push-in, 1.1206 over 3.9 s | ≈3.1 %/s |
| S28#1 | 2.87–12.21 / 869.50–878.85 | push-in, 1.0908 over 8.3 s | ≈1.1 %/s |
| S28#2 | 12.21–18.99 / 878.85–885.62 | push-in, 1.0802 over 6.2 s | ≈1.3 %/s |
| (D12#1, S06) | D12 1.27–6.74 / 180.27–185.74 | push-in, 1.0744 over 5.0 s (f52–201) | ≈1.5 %/s |

**Other camera observations**
- **Push shape.** All pushes are linear and steady: per-step scale is constant to ±0.001 (for example S21#3 is 1.0165–1.0172 per 30 f). There is no visible ease-in or ease-out within the shot. Pushes usually drift the centre down by a few px, which keeps the heads near the same y.
- **False move flags.** In the close-ups S21#0, S22#0, S23#4 and S26#0, the step jitter (±8 px, ±2 % scale) comes from the large moving head. The cumulative transform returns to ≈1.00, so these are static. The json's MOVE flag on S23#4 (424 inliers) is caused by this.
- **Parallax: none.** In S24#1, the foreground flowers move 1.13 px/f and the huts and tree move 1.18 px/f. That is one plate, measured from landmark x in grid frames 1.3 s → 6.0 s. In S24#5 the whole plate translates rigidly.
- **Background blur.** S23#4 (close-up, 11.14–19.12 / 725.56–733.53) has a soft, enlarged background door, while the character lines stay crisp. In the terrace and forest singles the painted background looks no softer than in the wides. That is a visual judgement; I did not measure it.

## 3. IMPORTANT checks

- **Over-the-shoulder / foreground-listener framing: none seen in S21–S28.**
  - **S22 "foreground speaker crop", in detail.** S22 has 5 shots that alternate between two clean setups:
    - Vest-man single, shots #0, #2, #4 (0–13.45, 19.15–23.59, 26.69–35.20 s; src 679.21–692.66, 698.36–702.80, 705.91–714.41). Head x≈0.51, head top 0.13, head_h 0.35, body cut at mid-torso. He faces 3/4 right, and his palm-up arm reaches into the empty right half (hand at x≈0.90–0.95, y≈0.72–0.78).
    - Green+pink two-shot, shots #1, #3 (13.45–19.15, 23.59–26.69 s; src 692.66–698.36, 702.80–705.91). Green x≈0.31, pink x≈0.66. Both face 3/4 left, both faces are fully visible, head_h 0.40/0.34.
  - **What I checked in S22.** I looked at grid frames at 2.0, 5.0, 7.0, 13.3, 16.0, 21.0, 25.0, 29.0 and 33.0 s, and at the pack sheet at 0, 5, 10, 15, 20, 25, 30 and 35 s. None of them shows a shoulder, head or body of another character in the foreground, or a sliver at either edge.
  - **Conclusion for S22.** The "foreground speaker crop" is just a tighter clean single cut into the S21#3 three-shot. His head is 2.5× larger (0.35 vs 0.14 H), and the shot is filmed from the same side, so geography is kept. It is not an OTS or foreground framing.
  - **Overlap is not OTS.** The closest thing to a foreground figure is staggered overlap inside two-shots. In S27#0 and #2 the pink man stands slightly in front and covers the vest man's right shoulder and arm; in S22#1 and #3 the pink man overlaps green's shoulder. In both cases both faces are fully visible and the shot is a normal two-shot.
- **Dirty single: none.**
- **Dutch, low or overhead angle:** no Dutch and no low angle. The two inserts look down on the table, at a higher angle: S23#1 (0.83–4.37 / 715.25–718.79) and S23#2 (4.37–8.24 / 718.79–722.66). Everything else is eye-level.
- **Split screen / picture-in-picture: none seen.**
- **Frame-edge slivers of people:**
  - S23#2, a man's hand withdrawing up out of the top-right edge: f131–149, 4.37–4.97 s / src 718.79–719.39.
  - S23#2, the woman's teal sari and hand sliver at the left edge, growing to ≈0.08 W as the camera pulls out: ≈f155–246, 5.17–8.24 s / src 719.59–722.66.
- **Own limbs cut by the frame edge** (not slivers of other people):
  - S25#0: her forearm along the bottom edge, 0–6.8 s / src 774.24–781.05.
  - S22#1: green's hand out of the left edge, ≈14.2–17.2 s / src 693.4–696.4.
  - S27#1: green's hand at the right edge, ≈9.6–11.0 s / src 842.1–843.5.
  - S27#2: the vest man's hand at the left edge, ≈11.5–13.5 s / src 844.0–846.0.
- **Headless bodies: none.**
- **Feet cut off:** S21#3 and S23#0 cut at the shins, and S24#2 cuts at the ankles. In S24#5 the walking masked man's legs are entirely out of frame.

## 4. Transitions

- **Hard cuts.** There are 19 hard cuts inside the clips, plus the hard cuts at clip boundaries S21→S22→…→S28. No dissolves, no white flash, and no character opacity fade were found.
- **Dip to black.** Every location change is a dip to black. Measured from the luma at original frames:

| Dip | Fade-out frames | Black frame | Fade-in frames | Full at | Black local / source |
|---|---|---|---|---|---|
| S21 home→terrace | f789–802 (14) | f803 (luma 0) | f804–817 (14) | f818 | 26.793 / 669.435 |
| S24 woman CU→walk | f52–65 | f66 | f67–80 | f81 | 2.202 / 735.735 |
| S24 forest→home | f1004–1017 | f1018 (luma 2) | f1019–1032 | f1033 | 33.967 / 767.500 |
| S25 doorway→terrace | f418–431 | f432 | f433–446 | f447 | 14.414 / 788.655 |
| S26 terrace→home | f805–818 | f819 | f820–833 | f834 | 27.327 / 828.027 |
| S28 kitchen→rich room | f72–85 | f86 | f87–100 | f101 | 2.870 / 869.502 |
| S28 rich room→forest | f352–365 | f366 | f367–380 | f381 | 12.212 / 878.845 |
| **D12** (in S06) pink CU→wide | **f22–35** | **f36** | **f37–50** | **f51** | **1.201 / 180.201** |

**What the dip measurements show**
- **Same template every time.** All 8 dips use 14 partial frames out, exactly 1 black frame, and 14 partial frames in. That is 15 frame-intervals (≈0.50 s) each way, ≈0.97 s in total.
- **Linear opacity.** The luma slope depends on the brightness of the shot: −7.6/f on a dark shot, −14/f on the bright terrace. The fade length in frames stays the same, so the opacity ramp is linear.
- **True dip, not a cross-dissolve.** In the normalised-structure trace, the picture stays the outgoing image down to black, and only the incoming image appears after it. The diff spike sits only at the black frame.
- **Camera keeps moving through the fade.** It does not hold during the fade. For example, in S21#3 the json scale including the fade-in is 1.1757, vs 1.1606 after it.

**D12 timing in full (for the S06 owner).** D12 local 0 = src 179.0 = S06 local 9.130.
- Opening shot: pink man close-up at the door, static (chained 0.9993 over f0–21).
- Fade-out f22–35: 0.734–1.168 s, src 179.734–180.168, S06 local 9.864–10.298.
- Black f36: 1.201 s, src 180.201, S06 local 10.331. One frame, 0.033 s.
- Fade-in f37–50: 1.235–1.668 s, src 180.235–180.668. Full at f51: 1.702 s, src 180.702.
- Wide shot: a village shot with an old man lying on a log pyre and the pink and green men standing. It pushes in at 1.0744 over f52–201 (≈1.5 %/s).
- Hard cut at f202 (6.740 s, src 185.740) to a pink+green two-shot (static, 1.0009).
- Hard cut at f303 (10.110 s, src 189.110) to the next interior: the pink man and a seated woman in a pink sari. That shot is the start of S07.
- The automatic split's 1-frame final shot is that cut.

## 5. Acting

**Pose library candidates (all in batch C)**

| Pose | Clip, shot | Local / source time | What it looks like and how it is animated |
|---|---|---|---|
| Talking neutral, worried brows | S21#0 green | 0–11.3 s / 642.6–654.0 | Mouth swaps, head tilts. Held body. |
| Talking stern | S21#1 pink | 11.3–23.0 / 654.0–665.6 | Mouth bursts together with a head swing, on a regular ≈2.0 s cycle (13.8, 15.8, 17.9, 19.9, 21.9 s). Looks like a looped head and mouth action. |
| Listening / reaction | S21#2 green | 23.0–26.8 / 665.6–669.4 | Closed lips, raised worried brows, one blink at 25.3 s. Held drawing. |
| Listening / reaction | S24#0 woman | 0–2.2 / 733.5–735.7 | Closed-lip smile, blink at 0.2 s. |
| Palm-up explaining, arm out to the side | S22 vest single | throughout | Tweened arm rotation: raise 10–11 f, hold ≈47 f (1.6 s), lower 10–11 f, rest ≈50 f. The loop is ≈117–119 f (3.9–4.0 s) and restarts 3 f after each cut (f577, f803). |
| Same loop timing as above | S24#3 masked man | raise f369–378, lower f425–434, raise f488–497 (12.3 s / 745.8) | A palm-out reach. |
| Same loop timing as above | S27#2 vest man | raise f344–356, lower f403–415, raise f463–475, lower f523–535 (11.5–17.8 s / 844.0–850.3) | Arm out to the left edge. Suggests one shared ≈4 s gesture-loop template across characters. |
| Index pointing up | S26#0 vest | raise f125–132 (4.2 s / 804.9), lower f180–187 (6.0 s) | Hold ≈48–55 f. Repeats every 234 f (7.8 s): 12.0 s and 19.8 s. Tween of 8 f. |
| Index pointing up | S27#0 vest | 0–1.6 s / 832.5–834.1, lowered f47–57 | Tween of 11 f. |
| Hand-to-chest + other palm open | S25#0 woman | from ≈3.7 s / 777.9 | Left hand on chest, right forearm palm-up along the bottom edge. Arm changes every ≈2 s (f4–12, 59–71, 109–121, 169–181), each a 9–13 f tween. |
| Palm-up toward partner in a two-shot | S23#3 green; S24#6 green (raise f1074–1083, lowered by ≈f1133, hold ≈30–50 f); S25#1 green (≈10 s); S28#1 rich man (f167–181) | | |
| Palm-up toward partner, held | S24#4 green | raise f585–594, lower f625–644 | Hold ≈31 f. |
| Hands clasped / rubbing at belly while talking | S27#2 pink | f560–629, f801–878 (26.7–29.3 s / 859.2–861.8) | |
| Walking, full body | S24#1 / D07 | | 15-frame step cycle. See section 6. |
| Walking, MCU | S24#5 masked man | | Legs out of frame. Head bob 14 px (≈0.04 H) with a period of ≈14–15 f. Triangular bob profile (linear up and down over ≈7 f each). Background scroll 4.98 px/f. |
| Seated | S28#1 rich man on sofa | 2.9–12.2 s / 869.5–878.8 | Only the arm and mouth animate. |
| Thumbs-up (hand drawing) | S23#1 / D08 | f61–101 | Held drawing with a slight drift. |

**How the motion is built**
- **Head motion.** Tweened head sway (rotation plus translation): S26#1 pink f689–708 (20 f, 22.99–23.62 s / 823.69–824.32) and again f749–768, so ≈every 2 s. A blink often comes just before it (blink f686–689, 4 frames).
- **Gesture changes.** These are tweens of the arm piece (8–13 frames), not instant swaps.
- **Pose swaps.** The instant swaps seen are the D08 hand drawings (f61, f105, f120).

**Listener behaviour.** In every two-shot where one person speaks, the listener's lips stay closed in all samples. Listeners blink and occasionally shift their eyes. Examples:
- S22#1 pink and S22#3 green.
- S23#3 woman, blink ≈10.1 s / 722.5.
- S24#6 woman, blink ≈37.0 s / 770.5.
- S27#1 woman.
- S27#2: the vest man listens from ≈18.5 s and blinks at 32.1 s / 864.6.
- S28#1 green.

**Speaker changes inside a shot.** S27#2 holds one two-shot for 22.7 s. The vest man talks from 11.4 to ≈18.0 s (src 843.9–850.5), and the pink man talks from ≈18.5 to 34.1 s (src 851.0–866.6). Nobody cuts.

**Masked speaker.** In S24#3 and S24#5 the mask hides the mouth, so I cannot verify from the image whether he is speaking. I marked it "unclear".

**Facing and eyeline across reverse cuts.** These are consistent throughout:
- Terrace: vest is on the left facing right; green and pink are on the right facing left. This holds for S21#3, S22 singles and two-shots, S25#2, S25#3, S26#0 and S26#1.
- Forest: masked man on the left facing right, green man on the right facing left (S24#2–#4).
- Kitchen and home: woman on the left facing right, man on the right facing left.

The only flip is S24#5: the masked man turns to face left as he leaves, which matches the background scrolling right.

## 6. Motion and contact events

### D07 walking (= S24#1; D07 local = S24 local − 1.467)

**Setup**
- **Opening dip.** The shot opens with a dip: out f8–21, black f22 (0.734 s / 735.734), in f23–36, full at f37. The walk is clean from f37 to f186. At f187 (6.240 s / 741.240) there is a cut to the forest two-shot.
- **Figure.** About 0.43 H tall: hair top y≈121–124 px (0.34), sandal bottom y≈277–281 px (0.77).
- **Facing.** 3/4 toward the camera and screen-left.

**Leg exchange** (sandal blobs tracked per frame, checked against full-fps crops `tmp_C/d07_feet1-3.jpg`)
- **Passing / crossing positions:** f48–49, 63–64, 78–79, 93–94, 108–109, 123–124, 138–139, 153–154, 168–169, 183–184.
  - That is **exactly 15 frames per step** (0.50 s), 30 frames per stride (1.00 s), 2 steps per second.
- **Swing-foot contact** (the swing foot stops and its sandal bottom returns to y≈277–278): ≈f52 (1.735 s / 736.735), f67, f82, f97, f112, f127.
- **Rear-foot heel-off** (sandal bottom rises to 268–271): ≈f57, f72–73, f87, f102, f117.
- **Swing:** ≈f60–66, about 6–7 frames.
- **Double support:** ≈5 frames per step (for example f52–57).

**Root**
- **On screen.** The head x drifts only from 338 to 328 px over f38–130 (−0.11 px/frame). The walker is essentially locked at screen centre, and the camera pan carries the travel. The background moves +1.207 px/frame.
- **Ground speed.** The implied ground speed is ≈1.32 px/frame (0.21 % W per frame, ≈39.5 px/s, ≈0.26 figure-heights per second) toward screen-left.

**Body bob**
- **Size.** Head top 120–121 px (high) to 123–125 px (low). That is 3–4 px, ≈1 % H, ≈2.5 % of the figure height.
- **Timing.** Period 15 f. Lowest at contact (f52, 66, 80–84, 96–98, 112, 126–128). Highest about 2–4 frames before passing (f44–46, 58–60, 74–76, 90, 104–106, 120).

**Contact mistake (honest): foot skate.** During stance, the planted sandal moves right on screen at ≈2.3–3.3 px/frame. Examples: f54→62 goes 317.6→343.8 px; f68→76 goes 319.2→337.8 px. The ground moves only 1.21 px/frame. So the planted foot slides backward against the ground by ≈1.1–2 px per frame, roughly 10–20 px per stance. The step length (≈36–38 px between feet at double support, 15 f per step) implies a walking speed of ≈2.4 px/frame, but the background pan is only half that. This looks like a walk-in-place cycle over a slide with mismatched speeds. A rebuild should lock the stance foot to ground speed.

### D08 thumbprint insert (= S23 f25–130; D08 local = S23 local; source = 714.414 + local)

**Sequence**
- **Cut in:** f25 (0.834 s / 715.248). The hand enters from the right at f26–27.
- **Approach to the ink pad:** f26–42, about 16 frames, a tweened translation down and to the left.
- **Pad contact:** f43 (1.435 s / 715.849). Hold and press f43–55 (13 f, 0.43 s), with small rocking shifts (f45–48). An ink tint appears on the thumb from about f49.
- **Release from the pad:** the lift starts at f56 (1.869 s / 716.282). The thumb rises during f56–60, and its underside shows blue at f60.
- **Pose swap:** at f61 (2.035 s / 716.449) the hand switches instantly to a thumbs-up drawing with a blue thumb tip. That drawing is held f61–101 (41 f, 1.37 s) with a slight drift.
- **Approach to the document:** f102–104, a turn and drop. The thumb shows from the side, with blue on the tip.
- **Document contact:** f105 (3.504 s / 717.917). Hold f105–119 (15 f, 0.50 s), almost still.
- **Release:** f120 (4.004 s / 718.418). The hand swaps to a fist turned upward. A large blue thumbprint is fully formed next to the signature at f120–121 and fully revealed by f124. The hand exits up and to the right over f120–130. Cut at f131 (4.371 s / 718.785).

**Visible contact mistakes**
- **Print size.** The print is ≈1.5–2× the width of the thumb pad that touched the paper.
- **Print timing.** It appears only at the release frame, with no build-up during contact.
- **Ink in the wrong place.** After the release swap (f120–125) the ink is smeared across the knuckles and the back of the fist, not just the thumb pad.
- **No in-betweens.** Two hard drawing swaps at f61 and f105 have no in-between frames.
- **Overlap.** The print overlaps the signature/line area.

### S23#2 coins

- The man's hand leaves the top edge over f131–149 (0.6 s). This implies the coins were set down just before the cut, so the set-down itself is never shown.
- The coins stay static. The camera pulls out.

## 7. What contradicts or refines REFERENCE_NOTES.md

1. **Walking (D07).** The notes say "root movement across the village scene". The walker is almost locked on screen (−0.11 px/f). The background pan of 1.21 px/f carries the travel, and the gait speed (≈2.4 px/f) does not match it, so the feet skate.
2. **Camera.** The notes say "most sampled shots are steady". That holds for 23 of 34 shots here. The other 11 are measurable moves: 8 slow push-ins at 1.1–3.1 %/s, 1 pull-out, 1 follow pan and 1 large background scroll. Almost every scene opening after a dip pushes in. Moves happen in wides, two-shots and inserts, never in a dialogue single. S24#5 is a single, but it is a walking exit, not dialogue.
3. **S22 index text.** It says "three-person full-body staging; foreground speaker crop". S22 itself contains no three-shot: the three-shot is S21#3, with its tail at S23#0. There is also no foreground framing. S22 alternates a clean vest-man single with a clean green+pink two-shot.
4. **S28.** It is not 2 shots. It is 3 locations separated by two identical dips to black; the automatic split missed the kitchen→rich room dip.
5. **D12 and every location change in this batch.** These are a standardised dip to black: 14 f out, 1 black frame, 14 f in, ≈0.97 s. They are not dissolves, and the camera keeps pushing through the dip.
6. **S24 "masked speaker close-up".** The mouth is masked, so speech cannot be confirmed visually. The shot with the background scroll (S24#5) is a walking exit, not dialogue.
7. **S27 "one speaker gestures while partner listens; gesture reset".** Confirmed, with timings: a ≈4 s tweened gesture loop. The speaker also hands over to the partner inside the same 22.7 s shot.
8. **Gesture loops.** These look like a reusable template: a ≈4 s loop with a 10–13 f tween up, a ≈1.6–2.0 s hold and a 10–13 f tween down. The same timing appears on three characters (S22, S24#3, S27#2), and the loop restarts right after each cut. Mouth and head cycles run on a separate ≈2 s period.
9. **Background blur on close shots.** It appears in the S23#4 close-up (soft, enlarged door) but is not a general rule for the terrace and forest singles.
