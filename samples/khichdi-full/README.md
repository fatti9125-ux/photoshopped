# Khichdi story: complete video (13:08)

The whole voiceover (10 scenes, 78 turns), acted by the rigged Animate characters from Drive.

| File | What it does |
|---|---|
| `align_full.py` | Works out who speaks when, by voice. It fits one model per speaker on the audio and aligns the script's turns by dynamic programming. Writes `turns_full.json` with a confidence per turn |
| `turns_full.json` | The 78 speaker turns with their times |
| `render_full.py` | Sets, phrase-anchored shot plan, camera solver, extras/crowds, floor-sit and lying modes, fog and clouds, full-screen inserts, cough SFX mix and compositing |
| `props2.py` | Painted props: plates (khichdi / burnt / empty), katori, masala bowl, burnt and empty kadhai, dabba, paneer bowl, banknotes, clouds |
| `silences.json` | Pause map of the voiceover, used to put each cut on the spoken word |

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

Third pass (review notes):
- **Original backgrounds.** All colour grades are removed. Winter is drifting fog bands, moving clouds and chimney smoke painted over the plate.
- **Shots on the word.** Beats are anchored to phrases (`at='ye meri khaas'`), not seconds. Maa starts close and the camera pulls out to show the masala in her hand. The dibbi gets a full insert on light green. The susral house gets a push-in to the door where Kamla stands. The kambal gets a push-in.
- **Staging.** One size per character, scaled by depth from each plate's horizon. Meals are eaten sitting on the floor with steaming plates (Hari too). Meera sits on the bed. Kamla sleeps under a razai in the heater room. Speakers face whoever they address.
- **Acting.** Worried brows and tears for Meera; shiver and coughs with a cough sound for Hari; a doctor explains; khushbu steam rises from the dabba.
- **Places.** Workers in the khet, a mela with stalls and a crowd panned left to right, and a thela with the kadhai on the counter, Meera behind it, and customers who eat and pay.
