# Green-screen character animation (15 sheet characters)

Every character from `Green_Screen_Character_Sheets_8K` is animated with its own sheet art:
the 4 body poses, the 3 eye states (open / half / closed) and the 6 mouth shapes (REST, A, E, O, U, M-B-P).
Timing follows the clip analysis in `.claude/skills/hindi-cartoon-animation/SKILL.md`.

## Quality (v3)

- Sheets are cut at the **full 8K** (7680×4320) resolution. Earlier versions worked at half size.
- Clips are **3840×2160** with the character at the sheet's native pixel scale, so nothing is upscaled for close-ups.
- Encoding is **H.264 High 4:4:4, CRF 10**: full colour resolution, so there's no chroma blur on lips and saree borders.
  `--alpha` gives **ProRes 4444 with real transparency** for compositing without keying.
- All motion (head sway, breathing, gesture arm, walk) uses cubic resampling on premultiplied alpha.
- **Idle and pause frames show the untouched original drawn lips.** No recolouring.
- **Blinks are built from each pose's own painted eye.** The lid uses skin sampled around the eye, and the lash stroke uses the character's
  own lash colour and thickness. The sheet's separate eye sprites are drawn in a different (vector) style, so they aren't used.
  M04 (glasses) uses a lens-aware lid (`tools/overrides.json`).
- The talking mouths are the sheet's own six sprites, unmodified.

## Clips per character (`clips/<ID>_<clip>.mp4`)

Every position has a **matched idle / talking pair**. Both clips use exactly the same body animation, frame for frame:
breathing every 3 s, a slow head drift and a blink every 2 s. Only the lips differ, so you can cut between idle and talking on any frame.
Each pair is a seamless 6 s loop, and the talking loop starts and ends on the REST mouth.

| Position | Idle clip | Talking clip |
|---|---|---|
| Standing (neutral pose) | `standing_idle` | `standing_talking` |
| Standing with hand gesture: arm rises from rest at 0:00.8, holds the gesture, lowers back to rest at 0:05 | `gesture_idle` | `gesture_talking` |
| Sitting cross-legged on the floor | `floor_sit_idle` | `floor_sit_talking` |
| Sofa-style sitting (place your own sofa or charpai behind) | `sofa_sit_idle` | `sofa_sit_talking` |

Walking: `walk_cycle_inplace` is a 2 s loop for a scrolling background, and `walk_across` is 6 s walking right to left.

Animation rules used:
- **Talking:** mouth sprites held 4–6 frames, REST at phrase breaks (~1 s). The mouth is anchored on the lip line measured from the
  closed-lip poses. This includes the gesture pose, where the sheet draws an open mouth lower on the face.
- **Blink:** 7 frames (half, half, closed ×3, half, half), every ~2 s, with a different offset per character.
- **Breathing:** torso and head lift about 0.6 % of body height, 3 s cycle. Hips and legs stay locked when seated.
- **Walk:** 15 frames per step and a 30-frame cycle, with the body rising at the passing position.
  - Trousers and salwar: the legs pivot at the hip.
  - Sarees: a hem sway with alternating foot lift and a gentle hip rock.

`demo_courtyard_F01_M01.mp4` shows F01 and M01 together on the clean courtyard plate from clip 06:
a walk-in, idle, a two-shot with a push-in and gesture swaps, then both talking while seated on the floor.

## Pipeline (`tools/`)
1. `parse_sheet.py`: keys the green by colour distance, so green sarees and kurtas are safe. It cuts the 6 poses
   and the strip sprites into fixed layout slots.
2. `find_face.py`: finds each eye (the eye white bridged across the iris, surrounded by skin, with a dark iris inside,
   capped near glasses) and the mouth (the lip colour of the character's own REST sprite, falling back to the moustache line or geometry).
3. `rig.py`: the puppet.
   - **Mouths:** paints skin over the drawn mouth, then pastes the mouth sprites.
   - **Moustaches:** black or grey moustaches are redrawn on top of the mouth.
   - **Eyes:** blink sprites are fitted per eye, so the far eye in 3/4 view is narrower.
   - **Motion:** a head-sway and breathing warp, plus the walk rig.
   - **Gesture arm:** the arm is cut from the gesture pose (pixels outside the feet-aligned neutral silhouette) and swings from the shoulder.
   - `overrides.json`: per-character fixes. F02's mouth sprites are a darker, browner shade than her drawn lips,
     so her lips are re-measured with the pose's own colour and the sprites are recoloured to match.
4. `render_clips.py`: renders the 4 idle/talking pairs and the 2 walk clips. `../demo_scene.py` renders the composited demo.

```bash
python3 tools/parse_sheet.py F01_sheet_8K.webp parts/F01 3840        # detection pass (verified visually)
python3 tools/find_face.py parts/F01
python3 tools/parse_sheet.py F01_sheet_8K.webp parts8k/F01 7680     # full-resolution cut
python3 tools/scale_rig.py parts/F01 parts8k/F01                   # reuse verified face boxes at 8K
python3 tools/render_clips.py parts8k/F01 clips                     # all ten clips, 4K 4:4:4
python3 tools/render_clips.py parts8k/F01 clips --alpha gesture_talking   # ProRes 4444 with transparency
python3 demo_scene.py parts ../real-characters-courtyard/courtyard_plate_clean.png demo.mp4
```

Known limits:
- Arms don't swing during walks. Only the legs or saree hem move, which matches how the rigs in the clips often walk.
- The gesture arm is cut from the sheet's talking pose and swings from the shoulder. In the lowest part of the swing it hands over to the neutral pose, whose arm hangs like the other hand.
- The lying poses (awake/asleep) are cut out in `parts/` but not animated yet.
