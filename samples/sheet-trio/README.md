# Three-character pose showcase

Three green-screen character sheets (2000×1125 each) are animated in every pose on the sheet, using only their own artwork:

| ID | Character | Sheet |
|---|---|---|
| W1 | Woman, green saree | `sheets/W1_green_saree.webp` |
| W2 | Woman, purple saree | `sheets/W2_purple_saree.webp` |
| M1 | Man, orange shirt | `sheets/M1_orange_shirt.webp` |

`pose_showcase_3_characters.mp4` is 1920×1080 at 30 fps and 37 s long. All three characters appear side by side in each segment:

| # | Segment | Motion |
|---|---|---|
| 1 | Idle, silent breathing | Chest and head lift every 3 s, slow head drift, blink every ~2 s |
| 2 | Talking with hand gesture | Arm rises from rest, holds the gesture while the lips swap, then lowers back. Head sways while talking |
| 3 | Sitting on the floor, idle | Breathing and blinks. Hips and legs stay locked |
| 4 | Sitting on the floor, talking | Lip-sync swaps and head sway |
| 5 | Sitting on a stool, idle | Breathing and blinks |
| 6 | Lying down, awake | Ribcage breathing (the body lifts, floor contact stays put) and blinks on the tilted face |
| 7 | Lying down, asleep | Slower, deeper sleep breathing with a drifting "z z Z" |

Timing follows `.claude/skills/hindi-cartoon-animation/SKILL.md`:
- Mouth sprites are held 4–6 frames, with a rest mouth at phrase breaks.
- A blink is 7 frames: half, half, closed ×3, half, half.
- Animation is on ones.

## How it's built
- Cutting and face finding reuse `../green-screen-animation/tools`, namely `parse_sheet.py`, `find_face.py`, `decontaminate.py` and `rig.py`.
  - `find_face.py` now retries with a looser eye-white test when the strict one finds nothing. These 2000-px sheets have softer eyes than the 8K sheets it was tuned on.
- **Blinks use the sheet's own eye sprites:**
  1. The painted eye is replaced with skin averaged from nearby skin-coloured pixels only, so brows and lashes don't smear into it.
  2. The half-open sprite is skin-matched to the face and fitted to the eye.
  3. The closed state keeps only the sprite's lash line.
  4. On the lying pose the sprites are rotated to the tilt of the eyes.
- **Lying poses:** `render_showcase.py` finds the tilted eye pair itself, and the breathing warp lifts only the ribcage and belly region.

```bash
python3 ../green-screen-animation/tools/parse_sheet.py sheets/W1_green_saree.webp parts/W1 3840
python3 ../green-screen-animation/tools/find_face.py parts/W1
python3 ../green-screen-animation/tools/decontaminate.py parts/W1
python3 render_showcase.py pose_showcase_3_characters.mp4            # add --green for a #00FF00 backdrop
python3 render_showcase.py /tmp/check --stills=40,178,868            # debug: save single frames as PNG
```

Known limits:
- The sheets are only 2000 px wide, so characters are shown at about 1.5× the sheet's pixel size and look slightly soft. `../green-screen-animation/tools/sr_sheet.py` (Real-ESRGAN) can sharpen a sheet first.
- The talking lips follow a timing track, not real audio. There's no voiceover yet.
- The stool pose has no stool drawn under it.
