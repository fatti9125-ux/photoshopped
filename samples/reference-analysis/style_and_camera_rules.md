# Style and camera rules: reference pack (49 clips)

Source: a third-party 19m11s Hindi story cartoon, 640x360 at 29.97 fps. The pack has 37 sequence clips (S01–S37) and 12 detail clips (D01–D12).

The evidence is in:
- `reference_shot_ledger.csv`: 173 verified shots.
- `notes/batch_A.md` to `notes/batch_D.md`: the per-batch notes.
- `pose_expression_library.csv`, `motion_and_contact_events.csv`, `audio_cue_ledger.csv`.

Nobody has listened to the audio, so every audio statement is UNVERIFIED.

This file keeps three things apart:
- **A. Observed:** measured on frames.
- **B. Inferred:** how the rigs are probably built.
- **C. Proposed:** what our pipeline does with it.

## Style diagnosis (short)

The show uses a flat 2D cutout style on painted backgrounds, staged like a stage play. Each place has a few fixed setups: one establishing wide, one two-shot and one centred single per speaker. The story moves forward by cutting between those setups, not by moving the camera:
- Dialogue singles are locked off.
- Only wides, two-shots and bridging shots move, and they move slowly at a constant speed.
- Every change of place or time is the same dip to black.
- Acting is limited: a small set of gestures is tweened in, held for 1–2 s and looped, with the mouth and blink cycles running on top.

There are no over-the-shoulder shots, Dutch or low angles, split screens or picture-in-picture, no shake and no particles used as filler.

## A. Observed rules

### A1. Shot grammar

| Use | Size | Measured | Duration |
|---|---|---|---|
| Opening a place | establishing wide or two-shot | always pushes in slowly (S01, S02, S06, S21–S28) | 4–12 s |
| Dialogue single | centred medium close-up | head-centre x 0.47–0.55; hair top 0.06–0.17 H; head height 0.35–0.56 H (median ≈0.44) | median 5.1–7.1 s, up to 28 s |
| True close-up | close-up | head height ≈0.62–0.66 H (S15 #0) | short reactions, 2.8–4.3 s |
| Two-shot | knees-up, facing each other | heads ≈0.20 H, at x≈0.25–0.31 and 0.66–0.70; gap filled with props | 5–23 s; the speaker can change inside one shot (S27 #2) |
| Insert | hand/prop on the table, seen from above | S23 #1, #2 | 2–6 s |

Further observations:
- Each character keeps one setup for the whole scene. When a setup returns it is re-cropped slightly (6–33 px offset, or 5–23 % scale change), not copied exactly.
- The first single in S04 is an exception: an offset single (wife at x≈0.77 with big lead room). Every later single (S05–S37) is centred.
- **Dirty singles are rare and accidental.** The other person's palm intrudes at the frame edge in A S09 19.3 s, and the hero's face/shoulder sliver shows in the courtier singles of D S36. They are crops of one shared layout, not designed over-the-shoulder shots.
- **Never seen in 37 clips:** over-the-shoulder or foreground-listener shots, Dutch angles, overhead or low angles (apart from top-down table inserts), split screen, picture-in-picture, orbiting cameras, 3D perspective, camera shake used as filler.

### A2. Camera

- **Static shots:** 18/28 (batch A), all 24 dialogue singles (batch B), 23/34 (batch C), 22/48 (batch D).
- **Moves** are linear with no ease-in or ease-out, and appear only on wides, two-shots and bridges:
  - Pushes run at 0.6–4.1 %/s, typically 1–2 %/s.
  - Two-shot pull-outs run at 0.84–0.88 scale over 8–11 s (≈1.3 %/s, S03/S04).
  - Establishing pushes run at about 2 %/s.
- Exceptions:
  - One fast dramatic push: ×1.96 in 3.2 s (S06 #0).
  - A fall push: ×1.49 at about 13 %/s, with pan and tilt (D05).
  - The fastest regular push: about 5 %/s, during the courtier's opacity fade-in (S36).
- Pans follow walkers or objects at a constant speed:
  - 1.2–1.3 px/frame for walks (D07).
  - 3.8–8 px/frame for background scrolls (S11 #3, S15 #6, S24 #5, S36 #6).
  - A 9-frame follow pan for a dropped gem (S34).
- No parallax anywhere: the whole plate moves as one.
- **Background blur:** strong on the forest close-ups (S01/S02); interior close-ups are only slightly softer.

### A3. Transitions

- **Dip to black at every change of place or time** (all four batches, about 20 instances), always the same:
  - 14 (sometimes 15) frames of linear fade-out.
  - Exactly 1 black frame.
  - 14–15 frames of fade-in, so ≈1.0 s in total.
  - The camera keeps moving through the dip.
- Hard cuts inside a place (31 in batch B).
- No dissolves and no white flashes. The "white transition" in S32 is a white calendar card, hard-cut in and out.
- A magical exit is a character opacity fade, then the frame dip (S03). A magical entrance is an opacity fade-in of about 1.1 s (S36).
- Magic colour changes:
  - A 5.6 s linear colour fade (rock to gold, D09).
  - A one-frame swap (cloth to gold, S35).

### A4. Acting

- **Lips** change shape every 4–5 frames while speaking.
- **Listeners** keep their lips closed and blink.
- **Head sway:** ±2–3.5 px with a 36–42-frame period.
- **Blinks:** about 8 frames (1 half, 4–5 closed, 2 half), regular, every ≈40 frames (1.2–1.4 s) (D01 and all batches).
- **Gestures:**
  - Tweened or pose-swapped over 7–21 frames, held 30–62 frames (1.0–2.0 s), then lowered over 10–19 frames.
  - The same gesture block is reused and looped: palm-up every 155 frames (S05–S09); king's raise-hold-lower every 52–54 frames (S36); a shared ≈4 s loop on three characters (S22, S24, S27).
  - The loop restarts within 1–3 frames of a cut.
- **Gesture vocabulary:** palm-out, index point, palm-up, hand-to-chest, lean-and-flick (D03, S05–S37).
- **Walk:** exactly 15 frames per step, head bob 3–4 px with the lowest point on foot landing. The walker stays nearly fixed on screen while the background pans.
- **Fall (D05):** the body rotates as one rigid piece at about 0.9°/frame with no bend and no settle. The impact is cut away to a reaction, and after the dip she is on the bed.
- **Eyelines:** reverse cuts mostly face each other. Exceptions are S12, S36 and the S13 king, where both look the same way; we do not copy that.

### A5. Contacts (see `motion_and_contact_events.csv`)

- **Grip:** fingers curl over the object (the king's gem, S34).
- **Hand-off (D10):**
  - The hand approaches over 22 frames, with first contact at f133.
  - Both hands lie on the object for 41 frames (1.37 s).
  - The transfer starts at f157 and release is at f174.
- **Toss (D09):** the palm opens over 3 frames, release at f149, and the gem comes to rest about 100 frames later.
- **Seated (D04):** the hand stays planted on the mattress and the sari drapes over the bed edge. There is no sit-down transition.
- **Mistakes in the reference that we should not copy:**
  - Foot skate in D07: the planted foot slides 2.3–3.3 px/frame against a 1.2 px/frame ground.
  - The gem slides on the lap while in contact, and the pick-up is never shown (D09/S34).
  - The object is drawn in front of the fingers (D09).
  - In D08 the thumbprint appears only at release and is 1.5–2× the size of the thumb, and the swaps have no in-betweens.
  - A floating off-screen forearm (S18/S19).
  - Continuity: the gem and the gold bars vanish (S31, S35).

## B. Inferred rigging (not measured, but consistent with the frames)

- Characters are cutout puppets with a handful of drawn body poses per character (stand, talk with a gesture, seated, lying). Gestures are tweens between a few arm drawings, and the mouth and eyes are swapped symbols, the same kind of rig as our Animate FLAs.
- The mouth and head-sway cycle (about 2 s) runs separately from the gesture loop (about 4 s). Both are timeline loops placed inside the character symbol, which is why they restart at a cut.
- Singles are crops of one wide layout per place: the same background, characters left in place, the camera rectangle moved and scaled. That explains the stray palms and slivers at frame edges.
- A rigid fall or a rigid two-person carry is a whole-symbol rotation or translation, not a re-posed rig.

## C. Proposed changes and what our pipeline now does

The pipeline is `samples/khichdi-full/render_full.py`, with the base in `samples/khichdi-story/render_story.py`.

| Rule | Implemented |
|---|---|
| Centred single, head ≈0.40 H (mcu) / ≈0.61 H (cu) / ≈0.29 H (ms), hair 0.08–0.15 below the top | `VIEW = {'cu': (1.65, 0.38), 'mcu': (2.5, 0.32), 'ms': (3.5, 0.27)}`, lead offset 0.03 W; measured on our 194 shots: mcu 0.40, cu 0.61, ms median 0.29 |
| A seated speaker among standing people never gets a single with the head low in an empty frame | `fix_low_single`: go tighter if that frames clean, otherwise make the two-shot with the listener; `--check` prints `HEADROOM`, and `scene_plan.csv` rejects "head low in the frame" |
| Two-shot heads ≈0.20 H | the two-shot frame is 5 heads high (it was 6.2) |
| Dialogue singles static | `auto_move` returns `static` for cu/mcu/ms |
| Wides push in, two-shots push in or pull out, constant rate | the rate is set per second (push 0.7–1.8 %/s, pull 0.5–1.4 %/s); `cfg.EASE = lin` (no smoothstep) |
| No over-the-shoulder shots or blurred foreground listener | `USE_OTS = False` (the code stays, switched off) |
| Dip to black at every change of place or time: 14 + 1 + 14 frames | `dip()` / `dip_cuts()`: every scene start and every background change between shots, merged when closer than 1.2 s |
| Blink about every 40 frames, about 7 frames long | `blink_state(..., period=40)` |
| No shake, particles or zoom as filler | none are added automatically; the plan's own story events (cough, smoke) stay |
| Gesture hold 1–2 s, tween 7–21 frames | the FLA talk poses already loop at this rate; check per character before adding new gestures |
| Hands that grip, objects with real support | the earlier passes added hold poses and seat points (stool under the hips, floor-sitting poses) |

Known gaps:
- Riya's rig has no blink symbol.
- We have no tweened gesture library beyond each FLA's own talk loop.
- Walks use the FLA walk cycles: check the 15 frames per step and that the feet stay planted, since the reference itself skates.
