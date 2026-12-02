# Adobe Animate rigs (.fla) without Animate

These tools drive the rigged characters in the Drive folder "20 Animated Character" (village lady, village lady 1 / 2,
village man, dadi, mukhiya…), rendering every frame from the vector rig in this Linux box.

| File | What it does |
|---|---|
| `fla_extract.py` | Unpacks an `.fla`. Animate writes a broken zip central directory, so it walks the local headers instead |
| `fla_rig.py` | The rig driver, built on xfl2svg (see below) |
| `svglist2png.js` | Rasterizes a batch of SVGs with headless Chromium, keeping transparency |
| `render_fla_s1.py` | The 1-minute Khichdi video with these rigs, the 4K story backgrounds and the recorded voiceover |

`fla_rig.py` is built on [PluieElectrique/xfl2svg](https://github.com/PluieElectrique/xfl2svg) (MIT), which converts XFL vector art to SVG. It adds:
- **Motion-tween interpolation.** Classic tweens between keyframes, with Animate's ease value. The matrix is split into scale, rotation and skew, and the transformation point moves in a straight line, so arms rotate instead of shearing.
- **Overrides.** Any symbol can be forced to a given frame. That's how the mouth set becomes lip-sync and the blink symbol follows a timer.
- **Bitmaps.** Animate's `bin/*.dat` lossless bitmaps (zlib-compressed premultiplied ARGB) are decoded to PNG. This is how the mud chulha and firewood render.
- **Rig discovery.** Poses are the instances on the main stage. The mouth set is the 29-frame symbol with 6 keys. The blink is the symbol with a run of 1-frame keys.
- **Auto-fit.** Each pose's bounds are measured over its whole timeline, so arm gestures never leave the canvas.

## The rigs (village lady family)
- **Poses:** each pose is a symbol with about 18 layers (face, mouth, saree, arms, hands…). The talking poses carry the artist's own gesture animation: raise, hold, point, lower.
- **Mouth set:** 6 shapes, mapped to the lip-sync visemes like this:

  | Shape | Look | Used for |
  |---|---|---|
  | 0 | closed | REST |
  | 1 | open, teeth | A (alternates with 5) |
  | 2 | round | O and U |
  | 3 | small closed | MBP |
  | 4 | wide teeth | E |
  | 5 | open | A (alternates with 1) |

- **Blink:** frames 0 (open), 5 (half) and 9 (closed), drawn by the artist.
- **Hands:** separate hand-shape symbols, with 9 right-hand and 8 left-hand shapes.

## Usage
```bash
python3 fla_extract.py "village lady.fla" $SCR/fla/village_lady
SCR=$SCR python3 fla_rig.py $SCR/fla/village_lady --inspect           # poses, mouth sets, blinks
SCR=$SCR python3 fla_rig.py $SCR/fla/village_lady --sheet poses.png    # contact sheet of all poses
SCR=$SCR VO=$SCR/story/vo_0_60.wav python3 render_fla_s1.py out.mp4 --jobs 3
```
- xfl2svg has to be cloned to `$SCR/ext/xfl2svg` (or set `XFL2SVG`). It's pure Python with no install needed.
- The `.fla` files and the backgrounds are third-party assets, so they aren't committed. Keep them in the scratch folder.

Known limits:
- xfl2svg doesn't do radial gradients yet; those fills come out flat. Masks with strokes aren't supported either.
- Each state is rendered on demand, about 0.5 s per frame per character, and cached by pose, frame, mouth and eyes.
