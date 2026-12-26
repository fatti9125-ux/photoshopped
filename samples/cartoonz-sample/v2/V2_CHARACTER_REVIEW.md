# Cartoonz V2: what was wrong with the rejected sheet, and what was rebuilt

The rejected sheet is `references/character-study/rejected-claude-sheet.png` in the V2 zip.
Every reference timestamp below was re-checked against the reference video, frame by frame.
The reference characters are used only as evidence of *construction*. None of them was copied.
Our cast (Bunty and Mamaji) is original.

## 1. Rejected sheet vs reference: 10 timestamped faults

| # | Ref time | What the reference shows | What the rejected sheet did wrong |
|---|---|---|---|
| 1 | 0:00.625 | The host's head is wider than his shoulders. His upper arms are fleshy and bent at the elbow, one palm faces out and one faces in, and his shoulders are round. | The torso was a straight shirt rectangle with two parallel tube arms hanging down, and both hands were the same tiny shape. |
| 2 | 0:04 | The boy has an odd jaw contour, two big teeth, uneven eyelids, and a thin neck going into his collar. | Every character had the same face with a different hairstyle: near-round eyes of the same size, and the same nose and mouth. |
| 3 | 0:15.750 | A large adult raises his whole arm while a small child stands grounded beside him. Each is drawn at his own real scale. | Everyone had the same head height and the same frontal stance. The older man was cropped at the waist, so you could not read his body. |
| 4 | 1:05.125 / 1:11 | The teacher's sleeves join her torso, her two palms differ, and her eyes and head face the class. A pupil jumps off his chair. | The figures were waist-up frontal mannequins, with no sitting, jumping or reacting body. |
| 5 | 2:30–2:32.125 | The host changes from hand-on-chest, to open palms, to a pinch, to chest-plus-point. His near and far arms change in perspective. | Only the mouth changed. The torso and arms stayed identical in every pose. |
| 6 | 3:29.625 | An adult turns right at a desk. His nose projects in profile, and his neck, shoulders and both palms on the desk turn with him. | Direction was faked by moving the pupils to the right on a front-facing head. There were no profile or 3/4 drawings. |
| 7 | 3:52 | A true reverse/OTS view: the host is seen side/rear with his far eye hidden, and the other person faces him holding a box with fingers over the front. | There was no rear view, no over-the-shoulder view and no two-character interaction. |
| 8 | 5:14.5 | A green figure throws a paper: the shoulder lifts, and the hand shape supports the release. | The arms never left the sides. There was no shoulder rotation and no prop contact. |
| 9 | 7:06.75 / 5:36 | Lids squeeze, fingers grip book edges, two hands interlock. | The eyes were tall ovals or circles with a uniform vertical half-face shadow band. The hands were tiny repeated mittens. |
| 10 | 8:53 | A group seen from behind and 3/4 back, with rear hair and shoe backs, feet planted, and different heights. | There were no rear or rear-3/4 drawings at all. |

## 2. What was rebuilt (engine `cz3*`)

- **3D construction.** Each character is built in 3D from ellipsoids and tapered capsules on a skeleton, then projected.
  The head, torso, hips and feet turn together, and the eyes, nose and mouth sit on the head surface. That gives **8 true views**:
  front, both 3/4 views, both profiles (nose projects, far eye hidden), rear (no face) and both rear 3/4 views.
- **Arms grow from the shoulders.** A two-bone IK keeps limb lengths fixed. A shoulder cap hides the root seam, and the sleeve follows the upper arm.
  The near arm and far arm swap draw order when the character turns.
- **Real hands.** Each hand has a 3D palm, four 2-segment fingers and a thumb on the correct side.
  Hand shapes: relax, open, palm-up, point, fist, grip, pinch and flat.
- **Faces by identity.**
  - Bunty: broad soft cheeks, unequal horizontal-ellipse eyes, ink-mark nose and crooked teeth.
  - Mamaji: tall wedge head, projecting nose, round glasses, moustache and forehead creases.
- **Cel shadow follows the form and the light.** There is no vertical half-face band any more.
- **Pose bank.** 25 full-body poses per character, defined in `cz3_poses.py`.
- **Faces and mouths.** 13 expressions and 12 mouth shapes (rest, MBP, small, E, A, O, U, FV, clench, smirk, laugh, scream), plus a lid and blink set.
- **Animation.** Key-to-key pose changes with snap and settle (ease plus small overshoot), real holds, blinks every 2.2–4.2 s,
  lip-sync driven by the VO audio (shapes held at least 2 frames, MBP on hard onsets), and small nods on stressed syllables only. There is no constant bobbing.
- **Prop contact.** The phone sits on the table until the grab frame, then is drawn in the hand.

## 2b. v3 fixes after feedback ("arm joints too visible", "show related visuals")

- **Arms are one silhouette.** The upper arm, forearm and palm are unioned into one outline with a softened elbow.
  There is no ball, ring or line at the elbow or wrist.
- **Sleeves merge into the shirt.** A sleeve is one tube. Its outline is dropped where it runs into the shirt at the shoulder,
  so the shirt and sleeve read as one garment, as in the reference at 0:00.625 and 2:30.875.
- **Real-looking hands.** Hands are bigger (Bunty 0.30, Mamaji 0.27 units) with fatter fingers.
  Each finger behind or in front of the palm has its own outline, so the gaps between fingers read. The palm-up hand is fanned open.
- **Every narration line gets its own visual, not just a talking host:**
  - "jail hai": a phone-shaped cell with a *Sharma Parivaar* header, Bunty behind the bars.
  - "bhaagna mumkin hai": he slips out of a bent bar and runs to the EXIT.
  - "khabar ek second mein": a siren, and *Bunty left the group* pops all around him. Mamaji jolts on his sofa when it pings.
  - "jaise emergency": a red/blue emergency flash in the bedroom.
  - "subah ho gayi hai": the sun rises in the window, with a BREAKING NEWS banner.
  - "duniya ki har khabar": a spinning globe sends news chips into Mamaji's phone.
  - "check kiye bagair aage bhej deta hai": the thumb skips *Check karo* and hits FORWARD, and the counter runs to 48 groups.

## 3. Deliverables in this folder

| File | What |
|---|---|
| `Bunty_v2_turnaround.jpg`, `Mamaji_v2_turnaround.jpg` | Full-body 8-view model sheets |
| `Bunty_v2_poses.jpg`, `Mamaji_v2_poses.jpg` | 25 full-body poses each |
| `Bunty_v2_face_mouth_hands.jpg` | Expressions, 12 mouths, lids/blink, hands |
| `Bunty_Mamaji_v2_interaction.jpg` | Two-character interaction pose: they face each other with eye lines locked |
| `Cartoonz_V2_Sample_1min.mp4` | 64.6 s sample on the user's own VO (0:00–1:04), 1920×1080, 24 fps |

## 4. Honest limits

- The line is still cleaner than the reference's hand-drawn line. The irregular wobble is procedural, not drawn by hand.
- Lying in bed is the standing build rotated under a blanket. V2 asks for dedicated lying and crouching drawings, so this one is flagged.
- **A native rig in Adobe Animate or After Effects is NOT validated.** The rig here is a code rig rendered to video.
  An editable `.fla`/`.aep` export is a separate step, to be done after approval.
- Only 2 characters were built, per the approval gate. No other cast and no full video until approval.
