# Real-character sample: Meera & Ravi in the courtyard

A new 10 s scene (854×480, 30 fps, with the original voices) that uses only the
**actual characters and background from the reference clips**. Nothing is redrawn.

| Shot | Frames | Meera (clip 06) | Ravi (clip 15, mirrored to face her) | Camera |
|---|---|---|---|---|
| Wide | 0–89 | talking, src frames 0–89 | listening, src 0–64 (ping-pong) | slow push-in |
| Two-shot | 90–229 | listening, src 206–263 (ping-pong) | talking + open palm, src 230–369 | eased push-in |
| Close | 230–306 | talking + pointing, src 90–166 | off-screen | slow push-in |

Audio is the original track for each reused stretch: clip 06 0–3 s, then clip 15 25.17–29.83 s, then clip 06 3–5.57 s.

## Pipeline
1. `tools/plate.py`: clean background plate. It takes a per-pixel median over a static shot (clip 06 @ 8.85–11.0 s)
   with every character masked out by the `isnet-anime` segmenter (rembg), and saves `courtyard_plate_clean.png`.
2. `tools/extract.py`: cuts the character out of every needed source frame and saves one RGBA PNG per frame.
3. `tools/track.py`: estimates each source camera (zoom and shift) against the plate or a reference frame,
   with characters masked, so the cut-outs keep a consistent size in the new scene. Results are in `transforms.json`.
4. `compose.py`: places the cut-outs in the plate, adds soft contact shadows, runs the new camera moves and builds the audio.

```bash
pip install rembg onnxruntime scipy pillow
python3 tools/extract.py <clips>/06_Walking_Cycle_and_Entrance.mp4 0 cut/meera largest 0-166,206-263
python3 tools/extract.py <clips>/15_Thought_Bubble_and_Expressive_Talking.mp4 17.5 cut/ravi rightmost 0-64,230-369
cp transforms.json cut/
python3 compose.py cut courtyard_plate_clean.png <clips> render
ffmpeg -framerate 30 -i render/frames/%04d.png -i render/audio.wav -c:v libx264 -pix_fmt yuv420p -c:a aac -shortest out.mp4
```

Known compromise: Ravi is mirrored so the two face each other. His hair parting flips, which is barely visible.
Meera is never mirrored, so her braid side stays locked.
