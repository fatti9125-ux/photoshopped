# Reference analysis

This folder holds an evidence-based study of a third-party Hindi story cartoon. The reference pack is 49 clips at 640x360, 29.97 fps: S01–S37 are sequences and D01–D12 are detail clips. The clips themselves are not in the repo.

## Contents

| File | What it holds |
|---|---|
| `reference_shot_ledger.csv` | 173 verified shots: size, framing in normalized x/W and y/H, facing, speaker and listener, measured camera transform, transitions |
| `style_and_camera_rules.md` | A. observed rules, B. inferred rigging, C. what our pipeline does with them |
| `pose_expression_library.csv` | Poses, gestures, expressions; technique, transition and hold frames |
| `motion_and_contact_events.csv` | Approach, contact, hold and release frames; walks, fades, swaps; contact mistakes in the reference |
| `audio_cue_ledger.csv` | Audio cue candidates from visual evidence only. Every row is UNVERIFIED (nobody listened) |
| `asset_inventory.csv` | Our characters (FLA rigs and their poses), backgrounds and props, and where they are used |
| `scene_plan.csv` | Every shot of `samples/khichdi-full`, with framing measurements and the staging checks (see below). `in_animatic=yes` marks the 27 s animatic window |
| `notes/batch_*.md` | Per-batch analysis notes with clip and source times |

The staging checks in `scene_plan.csv` are:
- seat support
- the speaker faces the addressee
- feet grounded
- hand grip on held props
- blink
- lip sync
- reject checks

## Tools

The tools are in `tools/`. Run them with `python3 -I` when they read the clips.

- **`shots.py <clip.mp4> <out_dir> <src_start>`:** finds cut candidates by frame difference and histogram. For each shot it measures the camera with ORB + RANSAC similarity: scale above 1 is a push-in, tx/ty are in px. It also writes a contact sheet.
- **`grid.py <clip.mp4> <out.jpg> t1 t2 …`:** writes full-resolution frames with a 10 % grid, for head size, headroom and position.
- **`scene_plan.py <out.csv> <animatic_t0> <animatic_t1>`, `asset_inventory.py <out.csv>`, `framing_stats.py`:** these import `render_full` and need extra settings:
  - `PYTHONPATH=samples/khichdi-full`
  - `SCR=<scratch>`
  - `VO=<voiceover wav>`

The automatic cut detection misses dips to black. Find those from mean brightness (a single black frame), not from the frame-difference score.
