# Khichdi story: complete video (13:08)

The whole voiceover (10 scenes, 78 turns), acted by the rigged Animate characters from Drive.

| File | What it does |
|---|---|
| `align_full.py` | Works out who speaks when, by voice. It fits one model per speaker on the audio and aligns the script's turns by dynamic programming. Writes `turns_full.json` with a confidence per turn |
| `turns_full.json` | The 78 speaker turns with their times |
| `render_full.py` | Sets, shot plan, camera solver, chulha prop, picture-in-picture inserts and compositing |

What changed from the 5-minute cut:
- **Speaker sync.** Turns come from the voice alignment. The old word-count split was off by 4–5 s, so the wrong person lip-synced. Every dialogue shot is framed on the speaker, and only the speaker's mouth and gestures move.
- **No cut faces.** A camera solver frames each shot from the characters' head boxes and checks the whole camera move. `--check` audits all ~170 shots: 0 cut heads, 0 lines where the speaker is off screen.
- **Maika flashback.** Meera's mother's village uses the Drive village plates (village view, fields, blue hut) in a warm memory grade. In the hut, a mud chulha burns in the middle of the room, with Maa and young Meera seated on either side in its glow.
- **Variety.** 41 sets on 18 backgrounds. Narration is illustrated with cutaways, long lines are split into medium, close and two-shot framings, and inserts during dialogue are picture-in-picture.

```bash
python3 align_full.py script.md vo16k.wav                                         # -> turns_full.json
SCR=$SCR VO=$SCR/story/vo_full.wav python3 render_full.py --check                 # framing audit
SCR=$SCR VO=$SCR/story/vo_full.wav python3 render_full.py out.mp4 --at=66.9,80.6  # test stills
SCR=$SCR VO=$SCR/story/vo_full.wav python3 render_full.py out.mp4 --jobs 4        # full render
```
