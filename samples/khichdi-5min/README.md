# Khichdi story: 5-minute version

The voiceover from 0:00 to 5:00 (Scenes 1 to 4 and the start of Scene 5), acted by the rigged Animate characters from Drive.

| File | What it does |
|---|---|
| `align_vo.py` | Splits the voiceover into speaker turns. It matches the script's lines to the pauses with dynamic programming and writes `turns_5min.json` |
| `turns_5min.json` | Speaker turns (the Scene 1 times were measured by hand) |
| `render_5min.py` | Shot list, cast and compositing. Characters come from `../fla-rigs/fla_rig.py` |

- **Backgrounds:** the Drive village plates (village view, chopal, fields, hut interior) get a winter grade: cooler, less saturated, with haze. The story's 4K plates are used for the rooms the Drive set doesn't have.
- **Cast:** Meera = village lady 2, Maa = dadi, Kamla = village lady, Riya = village girl 2, Simran = girl young, Shanti = village lady 1, Neelam = village girls, Vikram = young man, Rohan = young man 2, Hariprasad = mukhiya.
- **Characters:** they can be mirrored to face each other, tinted for night scenes, and clipped behind a window sill. In the window shot, Shanti is the same height as Neelam.

```bash
SCR=$SCR VO=$SCR/story/vo_0_300.wav python3 render_5min.py out.mp4 --at=17,66,179   # test stills
SCR=$SCR VO=$SCR/story/vo_0_300.wav python3 render_5min.py out.mp4 --jobs 4         # full render
```
