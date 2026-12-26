# Cartoonz V3: phone and prop contact repair

This repair follows the V3 prop-contact rules in `Cartoonz_Storytime_Complete_V3`.
- Approved faces, clothes, sets, cutaways, VO and timing are unchanged.
- Only the failed grip poses, the grip layers, and the shots that depend on them were rebuilt.

## What was wrong (from the user's fault board)

| Time | Fault | Cause in the old rig |
|---|---|---|
| 33.75 | The hand reached at the table, not at a phone edge. | The arm targeted a point. The phone was a separate flat sprite on the table. |
| 34.50 | A thin, angled phone popped into the hand. | The phone swapped from the table sprite to a palm decal at the grab frame. Finger closure was never shown. |
| 35.25 | The phone went behind the shoulder sleeve, and the hand disappeared. | The holding arm was the FAR arm (left arm at negative yaw). The sleeve layer was drawn after the hand and phone. |
| 50.50–52.0 | The phone was tucked behind the sleeve, the screen showed around the sleeve, and the eyes looked forward. | Same layer order. The "show" pose had no wrist rotation or extension. |
| 53.75 | Mamaji's phone was unreadable. | The far-arm phone decal was hidden by his kurta sleeve. |
| 61.0 | The macro thumb did not touch the button. | The thumb stopped about 80 px below the button and was clipped by the phone frame. |

## How it is built now (`cz3_grip.py`, `cz3_char.py`)

1. **The phone is a real slab.**
   - It measures 1.18 × 0.60 × 0.08 hand lengths, which is about 1.9 palm lengths tall and one palm wide.
   - It has its own back (dark plate with camera bump), screen (bezel plus UI) and edge band.
   - It keeps the same size on the table, in the hand, and in every view.
2. **The hand is solved from the phone, not the other way round.**
   - A grip socket on the phone edge (`side` or `bottom`) gives the wrist, finger direction, palm normal and thumb points.
   - The arm IK reaches that wrist: shoulder, elbow, forearm, wrist, palm, then fingers.
   - If the arm cannot reach, the phone moves with the hand. A held prop can never drift away from the grip.
3. **Separate layers per grip, ordered by the face the camera sees.**
   - **Back to camera (reading):** thumb (behind), arm, sleeve, PHONE, palm-back (re-drawn over the phone, seam-free), wrapped fingers.
   - **Screen to camera (showing):** arm and palm, sleeve, fingers behind, PHONE, thumb on the screen edge.
   - **Edge-on or approaching:** the hand sits in front of the slab.
   - A grip arm is always drawn as a front arm, so it can never sit behind the torso or the shoulder sleeve.
4. **One controller per state.**
   - The table owns the phone until the hand closes.
   - Hold blends 0 to 1: open fingers, finger contact, then closed grip, with no lift before closure.
   - After the grab, the phone's position, screen normal and up vector are keyed, and the hand follows.
   - Two-hand texting uses a secondary socket on the opposite edge of the same phone, never a second copy.
5. **Eyes and screen direction.**
   - **Reading:** the screen turns toward the eyes, the camera sees the back with the camera bump, the eye target is the phone, and the chin dips.
   - **Showing:** the arm extends and the wrist rotates so the screen faces the camera. The eyes move to the camera on purpose.

## Repaired shots

| Shot | Action now |
|---|---|
| 31.6–34.0 | Eyes go to the phone first. The near right arm reaches with an open hand to the phone's bottom edge, which overhangs the table lip. Fingers touch at 33.85–34.0. Thumb on the screen, fingers under the edge. |
| 34.0–34.4 | Grip closed while the phone is still on the table (contact before lift). |
| 34.4–35.0 | Lift and rotate along the elbow arc. The phone stays in the bottom-edge grip; shaky hands shake the hand and phone together. |
| 35.0–37.0, 40.35–42.35 | One-hand reading: the phone in front of the chest, back to camera, wrapped fingers visible, eyes on the screen. The 41 s close-up was reframed so the grip is in shot. |
| 49.55–50.35 | Reading pose while he starts the punchline. |
| 50.35–53.35 | Show: the arm extends and the wrist turns. The flower screen faces the camera, with the thumb on the screen edge and fingers behind. His eyes are on the camera. |
| 11.2–13.3, 53.35–55.0, 57.6–60.5 | Mamaji: one-hand side grip, back to camera, fingers wrapped. |
| 54.6–55.0 | Mamaji's second hand comes in and wraps the opposite edge (two-hand texting). |
| 62.6–64.6 | Mamaji shows the "forwarded" screen to the camera with a side grip. |
| 60.5–62.6 (UI insert) | The thumb enters from the bottom frame edge attached to an out-of-frame hand. Its pad lands on the FORWARD button centre. The UI (Check karo falls away, counter starts) changes only after that contact frame. |
| 2.3–4.45 (jail) | The fists sit exactly on two bars, and the curled fingers wrap the front of each bar. |

## Deliverables
- `Bunty_grip_keys_fullbody.jpg`, `Bunty_grip_keys_closeup.jpg`: reach, finger contact, grasp and lift, read, text (over the shoulder, thumb on screen), call at ear, show screen, place down and release.
- `Mamaji_grip_keys_fullbody.jpg`, `Mamaji_grip_keys_closeup.jpg`: read, two-hand text, thumb tap, show screen.
- `Cartoonz_V3_Grip_Proof_50s.mp4`: VO 13.3–64.6 s, the stretch that contains every phone shot.
- `Cartoonz_V2_Sample_1min.mp4`: updated to the same repaired build.
- `V3_prop_contact.csv`: the per-shot prop manifest.

## Honest limits
- Only props that this script uses were built: the phone, the jail bars, and the judge's fist on the bench.
- The grip solver takes any slab or cylinder socket, so a cup, book, box or plate needs only a socket definition and its own finger curl. No cup, book, box or plate test was made, because none is in this script and the approval gate says not to generate extra assets.
- The hands keep the approved V2 design (big cartoon hands). In wide shots the grip reads mostly as wrapped finger lobes plus the phone edge.
- This is a code-built rig. No native Animate or After Effects playback test was done.
