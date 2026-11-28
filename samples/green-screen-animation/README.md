# Green-screen character animation (15 sheet characters)

Every character from `Green_Screen_Character_Sheets_8K` is animated with its own sheet art:
the 4 body poses, the 3 eye states (open / half / closed) and the 6 mouth shapes (REST, A, E, O, U, M-B-P).
Timing follows the clip analysis in `.claude/skills/hindi-cartoon-animation/SKILL.md`.

## Clips per character (`clips/<ID>_<clip>.mp4`, 1920×1080, 30 fps, #00FF00 backdrop)

| Clip | Length | What it shows |
|---|---|---|
| `idle_breathing` | 6 s, seamless loop | standing, breathing lift every 3 s, slow head drift, blink every 2 s |
| `talking_standing` | 6 s | talks in the neutral pose, swaps to the gesture pose (0:01.7–0:05) like the clips' sprite swaps, then listens |
| `walk_cycle_inplace` | 2 s, seamless loop | walk in place for compositing over a scrolling background (treadmill walk) |
| `walk_across` | 6 s | walks across the frame from right to left |
| `sit_floor_talking` | 6 s | cross-legged on the floor, two talking phrases, breathing, blinks |
| `sit_sofa_talking` | 6 s | sofa-style seated pose (put your own sofa/charpai behind it), talking |

Animation rules used:
- **Talking:** mouth sprites held 4–6 frames, REST at phrase breaks (~1 s), 2° head nod while speaking.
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
4. `render_clips.py`: renders the six clips. `../demo_scene.py` renders the composited demo.

```bash
python3 tools/parse_sheet.py F01_sheet_8K.webp parts/F01
python3 tools/find_face.py parts/F01
python3 tools/render_clips.py parts/F01 clips            # all six clips
python3 demo_scene.py parts ../real-characters-courtyard/courtyard_plate_clean.png demo.mp4
```

Known limits:
- Arms don't swing during walks. Only the legs or saree hem move, which matches how the rigs in the clips often walk.
- Gestures are whole-pose swaps (neutral ↔ talk pose), not a separately animated arm.
- The lying poses (awake/asleep) are cut out in `parts/` but not animated yet.
