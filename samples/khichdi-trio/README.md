# Khichdi story, Scene 1 (hook) with the three sheet characters

`khichdi_scene1_hook.mp4` is 1920×1080 at 30 fps and about 61 s long, with Hindi voices. It covers Scene 1 of
*Thand Mein Gareeb Bahu Ki Secret Bajra Khichdi* (script v2) on the supplied 4K backgrounds.

| Time | Shot | What happens |
|---|---|---|
| 0–7 s | Mohalla lane (BG03), fog, slow push-in | Title card. Narrator: winter, the whole mohalla under quilts |
| 7–17 s | Lane, push toward the house | Aroma wisps drift out of the kitchen door |
| 17–22 s | Neighbour window (BG04) | Shanti leans out of the window and gestures toward Neelam while asking about the smell |
| 22–26 s | Neelam single | Neelam turns, points at Kamla Devi's house, then turns back |
| 26–32 s | Two-shot | Neelam explains, open-palm gesture with a wrist turn; Shanti listens |
| 32–49 s | Kitchen (BG01) | Meera holds the steaming kadhai; the camera moves in |
| 49–56 s | Meera close-up | The cliffhanger question: the frame darkens and the camera shakes on "किसने रोका था?" |
| 56–61 s | Lane | "कहानी जारी है" end card, fade to black |

**Cast:**
- Meera: W1, the green saree.
- Shanti: W2, the purple saree.
- Neelam: W1N, which is W1 with the saree recoloured maroon by `recolor_saree.py`.
- The man (M1) isn't in Scene 1.

## Motion ported from the JSFL packs in `/jsfl`
Adobe Animate can't run in the Linux render box, so each technique below was read from the scripts and rebuilt in Python.

| JSFL source | What it does here |
|---|---|
| AnJsflScript `05.补间具体` eases (Back, Sine, Cubic, Classic) | Arm raises use Back ease-out (a small overshoot), lowers use Cubic ease-in, holds and camera use Sine in-out |
| AnJsflScript `02.头部/一键点头` (nod: 12 frames, keys at 1, 4, 7, 10) | A nod at the start of every spoken phrase |
| AnJsflScript `02.头部/丝滑摇头` (eased head shake, pivot at the neck) | Head sway while talking |
| AnJsflScript `07.优化/裙带飘动` (30-frame Sine swing about the top) | Saree hem flutter, pivoting at the waist; the feet stay planted |
| AnJsflScript `04.运镜/镜头抖动` (alternating random camera offsets) | Camera shake on the cliffhanger line |
| AnJsflScript `04.运镜/独白黑幕` (monologue darkening) | The frame darkens during the narrator's question |
| AnJsflScript `09.一键转场` / `11.渐变消失` | Dips to black between locations |
| Lhugueny-Lip-Sync-Helper transition table | Mouth in-betweens: closed→A goes through E, closed→O through U, and the same on the way back |
| Simtey `ST_EyeSwap` (eye parts in sync) | Blinks use the sheet's own half and closed eye sprites, every ~2 s, with an offset per character |

## The arm rig (`arm_rig.py`)
The raised arm of the talking pose is cut into connected pieces. Each piece is one cutout layer on a joint:

| Piece | Joint | Motion |
|---|---|---|
| Upper arm | Shoulder | Rotates with the eased raise and lower |
| Forearm | Elbow | Bends, extends, and pumps on stressed words |
| Hand | Wrist | Turns. It's either the sheet's own open palm, or a hand from `hand_sprites.webp` (currently the pointing hand) scaled to the wrist thickness, skin-matched and outlined like the sheet art |

- The upper arm and forearm both have a round elbow cap, so bending never opens a gap.
- The forearm and its bangle are drawn over the hand, which hides the wrist seam.
- The man has no bangle, so his wrist is placed at 70 % of the way from elbow to fingertips. A sprite hand there still shows a seam when the elbow bends, so keep his own palm.

## Rebuild
```bash
pip install kokoro-onnx soundfile librosa scipy scikit-image
python3 make_audio.py <kokoro_model_dir> <scratch>/story          # voices + tanpura drone + wind; writes turns.json
python3 recolor_saree.py ../sheet-trio/parts/W1 ../sheet-trio/parts/W1N 352 1.05
unzip Khichdi_Story_Backgrounds_4K.zip -d <scratch>/story/bgs
SCR=<scratch> python3 render_s1.py khichdi_scene1_hook.mp4 --jobs 3
SCR=<scratch> python3 render_s1.py /tmp/check --at=18.5,23.2          # stills at the given seconds
```
- Kokoro model files come from the `thewh1teagle/kokoro-onnx` GitHub release `model-files-v1.0`.
- Voices: the narrator is `hf_alpha`, Shanti is `hf_beta`, and Neelam is `hf_alpha` pitched down 7 %. These are placeholders; swap in the recorded v2 voiceover for the real episode (`cfg.AUDIO` / `cfg.MIX`).

Known limits:
- The sheets are 2000 px wide, so close-ups are soft. Real-ESRGAN (`../green-screen-animation/tools/sr_sheet.py`) would sharpen them, but torch isn't installed here.
- Shanti is drawn over the window bars, not behind them.
- Neelam shares Meera's face; she's Meera's sheet with a recoloured saree.
