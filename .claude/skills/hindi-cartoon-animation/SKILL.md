---
name: hindi-cartoon-animation
description: Style bible and animation rules for Hindi village-story cartoons (2D cutout/puppet-rig style, painted backgrounds, sari/salwar characters). Use when planning, prompting, animating, or QA-checking scenes in this style — background lock, character lock, talking/lip-sync, listener idle, eye blinks, gestures, walking, work loops (sweeping, cooking, raking), eating, phone calls, thought bubbles, camera moves and shot timing. Numbers come from frame-by-frame analysis of 15 reference clips (854x480, 30 fps).
---

# Hindi Cartoon Animation — Style & Motion Skill

Built from a frame-by-frame analysis of 15 reference clips (30 s each, 854×480, 30 fps, 13,500 frames total).
Every number below is measured from those clips unless marked *approx*.
Visual references live in `references/`:

- `references/contact-sheets/clipNN.jpg` — 1 frame per second of every clip (6×5 grid, timestamps burned in).
- `references/frame-strips/*.jpg` — consecutive-frame strips (frame numbers burned in) for talking, listening, blinking, walking, sweeping, eating and camera push-ins.

---

## 1. What this style actually is

| Property | Measured value | Rule |
|---|---|---|
| Technique | 2D **cutout / bone-rigged puppet** (Cartoon-Animator / Moho-type). Body parts are separate layers rotated on pivots; mouths, eyes, hands are **sprite swaps**. | Never re-draw a character per frame. Rig once, animate by rotation + sprite swap. |
| Frame rate | 30 fps, animated **on ones** (28–30 new frames/s in 80 % of shots). | Tween everything every frame. No "on twos" stepping. |
| True freezes | Rare. Longest frame-identical hold measured: 62 frames (2 s, a quiet thought-insert in clip 10). Typical max hold inside a shot: 4–20 frames. | Something always moves: camera drift, head sway, blink, steam. Never leave a fully static frame longer than ~2 s. |
| Resolution / aspect | 854×480 (16:9). | Compose for 16:9; characters fill 60–90 % of frame height in mid shots. |
| Line & colour | Thin dark outlines, flat fills + soft airbrush cheek/neck shading, saturated costume colours, warm skin. | Keep outline weight and shading identical across all shots. |
| Backgrounds | Painted, semi-realistic, softer and slightly blurrier than characters (depth separation). | BG is a still plate; only the camera moves over it. |

---

## 2. LOCK RULES (backgrounds & characters)

### 2.1 Background lock
1. **One location = one painted plate.** Every shot in that location is a crop/zoom of the *same* plate (clip 07: wide, two-shot and close-ups are all reframes of one tea-stall plate; clip 13: the kitchen plate is reused in 3 framings).
2. Props on the plate never change position between shots: water tank, shelves of brass/red pots, charpai with patchwork quilt, wooden doors, fence, thatched baskets, scale on the vegetable cart.
3. BG motion only comes from: (a) camera zoom/pan, (b) small overlay FX layers — steam curls, stove flames, drifting smoke bands, leaves. Overlays loop independently of the characters.
4. Lighting never changes inside a scene. A "time jump" is shown with an insert (clock face, clip 03 frame 0) or a dip-to-black (clips 04 @ 11 s, 08 @ 4 s; ~0.3–0.5 s).
5. Foreground props that overlap characters (tea glasses on table, plates of food, vegetables on cart, foliage) sit on a layer **in front of** the character and stay locked to the BG, not to the character.

### 2.2 Character lock (model sheet)
Keep a model sheet per character and never deviate. Lock these attributes in every shot and every prompt:

- **Face**: large almond eyes with big brown iris + white highlight, thin arched brows, small straight nose, small mouth. Women: red lips, cheek blush, bindi (red dot) on married/elder women. Men: moustache for adults, clean-shaven for young men.
- **Hair**: young women — one long thick black **braid** over the shoulder (left or right — lock the side!); elder women — grey hair in a low bun; men — short black side-parted hair; elder men — grey hair, round black glasses.
- **Costume colour is identity.** A character's sari/kurta/shirt colour, border and print never change inside an episode. Observed recurring cast:
  - Young wife(s): sari (purple/lilac/violet/green/maroon) with contrasting blue blouse, red + green bangles on both wrists, braid.
  - Unmarried girl: salwar-kameez (light green / pink kurta, teal salwar, teal or blue dupatta draped over both shoulders), braid, flat sandals.
  - Elder mother: green or teal sari, grey bun, bindi, black wrist band.
  - Elder father: striped half-sleeve shirt (light blue/grey or purple), grey trousers, round glasses, grey moustache.
  - Vendor / labourer: mustard kurta + white towel over shoulder, moustache.
  - Young man: plain mauve/maroon/dark-blue/black shirt, grey trousers.
  - Heavy-set elder woman (clip 09): maroon sari, grey bun, black bangles.
- **Proportions**: ~6 heads tall, slim, slightly oversized head and eyes. Seated characters keep exactly the same head size as when standing in the same framing.
- **Accessories** (bangles, earrings, bindi, glasses, shoulder towel, bag) are never dropped between shots.
- **Screen direction**: keep each character's screen side consistent across cuts in a scene (180° rule). Speakers usually face 3/4 toward each other.

---

## 3. Shot grammar & camera

| Item | Measured |
|---|---|
| Average shot length | ≈ 4.6 s (≈ 97 shots in 450 s). Dialogue shots 5–12 s; reaction/insert shots 0.7–2.5 s. |
| Cuts | Hard cuts dominate. Dip-to-black for time/scene skips. No wipes. |
| Camera | Mostly locked-off with **slow eased push-ins** (≈ 0.4–1.7 % scale per second), occasional slow lateral pans across a seated row (clip 03 eating row, clip 04). Reframes from wide → two-shot are often done with a 1.5–2 s eased zoom instead of a cut (clip 07, strip `camera-push-in-and-gesture_clip07.jpg`). |
| Staging | Characters lined up side by side facing camera in 3/4 (3–5 in a row is common), or two characters facing each other at a table / on the floor. |
| Coverage pattern | Wide establishing (whole group) → two-shot or three-shot → single on speaker → reaction single on listener → back to group. |
| Phone calls | Split screen: two vertical panels separated by a black bar, each speaker in their own room, alternate speaker emphasis by cutting to a single (clip 13). |
| Thoughts | White cloud bubble with 3–4 trailing circles pointing to the head; bubble contains a small portrait of the person being thought about. Bubble gently bobs; thinker holds a worried face (clips 08, 10, 11, 14, 15). |

---

## 4. Animation specs

### 4.1 Talking (lip-sync) — see `frame-strips/talking-mouth-cycle_clip07.jpg`
- **Mouth = sprite swap, not morph.** Mouth set observed (≈ 6 shapes):
  1. Closed / neutral lips
  2. Small "O" (round, dark inside)
  3. Slightly open, top teeth showing
  4. Wide smile, teeth showing (A/E)
  5. Open with red tongue/interior (A/AH)
  6. Narrow pursed (U/W)
- **Timing**: each mouth shape held **4–6 frames** (≈ 5–7 changes per second). Example (clip 07, man, 18.0 s): O ×6 → closed ×4 → teeth ×10 → wide ×5 → open-red ×5 → O ×6 → closed ×4 → teeth ×10 …
- Return to the **closed** mouth at least once every ~1 s (phrase breaks).
- While speaking, the **head is tweened** continuously: slow tilt/bob of 2–5°, plus a small nod on stressed words. Eyebrows lift on questions/emphasis.
- The speaker's **eyes stay on the listener**; the speaker still blinks on schedule (4.3).
- **One speaker at a time**. All other mouths are closed.
- **Full-episode check (30-min reference "5 जुगाड़ू बहुएँ", watched end to end + talking shots measured frame by frame):**
  - **No hand gestures while talking** in normal dialogue — arms stay in the drawn rest pose; group and two-shots
    are all arms-down. (Pointing appears only as a rare story beat.)
  - **Body while talking**: the upper body leans ~3–5° from the waist as one piece (head + torso), ease in
    ~16 frames, ease back ~20 frames, then rests 45–80 frames before the next lean; the head adds ~1–2° on top.
    In close-ups the head alone tilts ~3.5° over ~10 frames and holds.
  - **One lip set**: every talking mouth is the same lips as the closed mouth — same width, same corners, same
    colour. Opening = lower lip drops (most in the middle), upper lip lifts a little, upper-teeth band / dark inside
    / tongue in the gap; "O" pulls the corners in. Shapes held 2–6 frames. The closed lips are never visible behind
    an open mouth. Implementation: `samples/green-screen-animation/tools/lipset.py` (builds the set from the
    character's own HD lips; men: lower lip drops under the moustache, moustache stays on top).

### 4.2 Listening / idle (quiet poses) — see `frame-strips/listener-blink_clip07.jpg`
- Mouth closed (lips may shift very slightly).
- Head drifts slowly (≤ 3° over 1–2 s), eyes aimed at the current speaker; when the speaker changes, eyes/head turn to the new speaker over **4–8 frames**.
- Body is still; breathing sway is barely visible. Hands rest: on lap (seated), at sides or one hand holding sari pallu/dupatta/bag (standing).
- Reaction beats: brows knit + small mouth for concern; brows up + small "O" for surprise; slow nod for agreement.

### 4.3 Eye blink — see `frame-strips/blink-timer_clip15.jpg`
- **Blink shape sequence (≈ 8 frames total)**: open → half-lid (1 f) → ¾ lid (1 f) → **closed lids, drawn as skin-coloured ovals with outline (3 f)** → ¾ (1 f) → half (1 f) → open.
- **Frequency**: automatic timer, **every ≈ 57 frames (≈ 1.9 s)** on solo shots (clip 15 measured: blinks at frames 27, 132, 189, 198, 255, 312, 369, 426). Occasionally a **double blink** (two blinks ~9 frames apart).
- Both eyes always blink together. Offset different characters' timers so a group never blinks in unison.
- Also blink on every big head turn and at the start of a new line of dialogue.

### 4.4 Hand gestures & pointing — see `frame-strips/camera-push-in-and-gesture_clip07.jpg`
- Arm rises from rest to gesture pose in **6–9 frames** with ease-out; holds 0.5–2 s while talking; returns in 6–9 frames.
- Gesture vocabulary: open palm up (explaining/offering), index finger pointing (accusing/directing), hand on chest (self), hand at head/temple (worry, thinking), hand over mouth (shock / eating), both palms out.
- Hand shapes are **sprite swaps** at the wrist (open palm ↔ point) done on a single frame while the arm is held.
- Only the gesturing arm moves; the shoulder stays pinned; the other arm stays at rest.

### 4.5 Walking — see `frame-strips/walk-legs-scissor_clip11.jpg`, `walk-cross-frame_clip06.jpg`
- Rig walk with **scissor legs** pivoting at the hip; legs cross visually at passing position.
- **Timing**: one step ≈ **14–15 frames**, full cycle (left + right) ≈ **28–30 frames (~1 s)** — a relaxed village pace.
- Small body rise at passing position, settle on contact; arms swing opposite to legs with small amplitude (or one arm holding a bag/basket stays still).
- Two walk staging modes:
  1. **Cross-frame walk**: BG locked, character translates across frame (clip 06, 14, 15).
  2. **Treadmill walk**: character stays mid-frame while the BG plate scrolls; used for groups walking together and feet close-ups (clip 11 three men, clip 12 feet).
- Feet must not slide on the ground in cross-frame walks: translation per step = stride length.
- Entrances/exits: walk in from frame edge or through a doorway; on arrival, settle into idle over ~10 frames.

### 4.6 Seated poses (floor & charpai)
- Floor-sitting cross-legged with sari spread around knees; **lower body is one locked layer** — only torso, head and arms animate (clips 03, 04, 09, 14).
- Seated on charpai/bench: knees forward, hands on lap; elders sit with slight forward lean.
- Hip position never moves during a seated dialogue.

### 4.7 Work loops
- **Sweeping** (clip 05, `sweep-loop_clip05.jpg`): long broom held with both hands low; body slightly bent; broom tip sweeps a pendulum arc on the ground, ≈ 0.7–1 s per stroke *(approx)*, ease-in-out at each end; camera slowly pushes in/pans with her.
- **Raking / field sweeping** (clip 11): same arc, larger body bend, other characters stand idle watching.
- **Cooking / stirring** (clip 03, 13): seated at floor stove, ladle hand loops a small circle; other hand steadies the pot; flames and steam are looping overlays on the pot.
- **Holding dishes / serving** (clip 09): plate held flat at waist height with one hand under it, other hand gestures; the plate is parented to the hand and never floats.
- Loops must cycle seamlessly; hold the loop while dialogue happens over it.

### 4.8 Eating — see `frame-strips/eating-hand-to-mouth_clip03.jpg`
- Hand-to-mouth: forearm rotates up from plate in ~6–8 frames, **holds at mouth** for 1–3 s while the camera slowly pans across the row of eaters, then returns.
- Mouth hidden behind the hand during the hold; eyes keep blinking.
- Steam overlays on food plates throughout.

### 4.9 Other recurring actions
- **Doorway peek** (clip 08): only half the body visible behind the door edge; head leans out, eyes dart; thought bubble may appear.
- **Bending / reaching** (clip 12): torso pivots forward at hip ~30–40°, arm reaches down; head stays turned toward camera/listener.
- **Phone call** (clip 13): phone hand held at ear for the whole shot, free hand gestures, mouth animates as 4.1; split screen as in §3.
- **Money / object handover** (clip 14): giver extends arm fully over ~8 frames; banknote/packet is parented to the giver's hand, then re-parented to the receiver's hand on the contact frame.
- **Thinking / concern** (clip 10, 15): hand to temple or cheek, brows knitted, eyes looking off-camera or down; thought bubble fades in over ~10 frames and bobs gently.

---

## 5. Per-clip reference index

| # | File | Shots (cut times, s) | What to study |
|---|---|---|---|
| 01 | Standing_Talking_and_Pointing | 6.8, 15.2, 21.0 | 5-person market lineup; pointing arm; vendor single with slow push-in (+0.8 %/s). |
| 02 | Seated_Listening_and_Idle | 7.1, 16.5, 18.5, 25.2, 29.0 | Elder couple on charpai vs. three standing women; listener holds; slow zoom on elders. |
| 03 | Cooking_Stove_and_Food_Preparation | 0.8, 12.3, 19.1, 21.3 | Clock insert; floor cooking; hand-to-mouth eating with lateral pan + smoke bands. |
| 04 | Eating_Hand_to_Mouth_and_Floor_Sitting | 2.0, 4.8, 10.1, 11.0, 16.2, 19.9, 24.7 | Group hand-over-mouth; floor-seated rows of men/women; dip-to-black @ ~11 s. |
| 05 | Sweeping_Work_Loop | 5.2, 23.0, 28.6 | Broom loop; transition to standing three-woman dialogue. |
| 06 | Walking_Cycle_and_Entrance | 5.6, 6.9, 8.8, 11.1, 17.2 | Cross-frame walk (~1 s cycle); tea-stall two-shot dialogue. (0–7 s overlaps clip 05 end.) |
| 07 | Seated_Conversation_and_Hand_Gestures | 3.6, 5.5 | Best lip-sync + blink + open-palm gesture reference; eased zoom reframes. |
| 08 | Doorway_Peek_and_Entrance | 0.9, 3.9, 7.6, 11.0, 17.2, 19.8 | Peek behind door; thought bubble; outdoor three-woman dialogue. |
| 09 | Holding_Dishes_and_Serving | 3.7, 6.7, 8.9, 16.3, 24.6 | Plates held at waist; long listener holds (up to ~0.5 s frozen). |
| 10 | Thinking_and_Concerned_Reactions | 2.2, 11.9, 14.7, 19.6, 20.1, 23.2 | Thought bubble; hand at head close-up; longest quiet hold (2 s). |
| 11 | Field_Raking_and_Work_Poses | many (11 shots) | Raking loop; treadmill walk of three men (scissor legs). |
| 12 | Bending_and_Farm_Gestures | 5.3, 11.0, 18.5, 20.7, 28.0 | Peek from foliage; bend/reach by baskets; feet close-up walk. |
| 13 | Phone_Conversation_and_Split_Screen | many (13 shots) | Kitchen dialogue; split-screen phone with alternating singles. |
| 14 | Money_Hand_Over_and_Walking | 7.6, 11.9, 14.0, 16.9, 18.8 | Indoor exit walk; roadside banknote/packet handover; thought bubble. |
| 15 | Thought_Bubble_and_Expressive_Talking | 15.0, 17.5 | 15 s worried thought hold (blink timer); roadside two-man expressive talk. |

---

## 6. Workflow when making a new scene

1. **Pick/lock the BG plate** for the location. Decide framings (wide / two-shot / single) as crops of that plate.
2. **Pull model sheets** for every character in the scene; write down costume colours, braid side, accessories.
3. **Block dialogue**: who speaks per line; assign one shot per line or a slow push-in across 2–3 lines.
4. Per shot, animate in this order: camera move → body/idle sway → gestures → lip-sync (sprite swaps, 4–6 f per mouth) → listener eye-lines → blink timers (≈ 57 f, offset per character) → FX overlays (steam, flames, bubbles).
5. Insert reaction singles (0.7–2.5 s) after key lines.
6. Use dip-to-black or an insert (clock, thought bubble) for time/scene transitions.

### Prompt template (image / video generation)
```
2D Indian cartoon, cutout puppet animation style, clean thin outlines, flat colours with soft cheek shading,
painted semi-realistic village background [LOCATION: e.g. mud-wall courtyard with purple water tank],
[CHARACTER LOCK: e.g. young woman, long black braid over LEFT shoulder, olive-green sari, blue blouse,
red and green bangles, red bindi], [ACTION: e.g. standing, talking, right hand open palm explaining],
other characters listening with closed mouths, eyes on speaker, 16:9, 30 fps, slow camera push-in.
```
Keep the CHARACTER LOCK text **identical** (copy-paste) for every shot of that character.

---

## 7. QA checklist (run on every shot)

- [ ] BG plate identical to the location's plate; props unmoved; lighting unchanged.
- [ ] Every character matches its model sheet: costume colour, braid side, bindi, bangles, glasses, towel.
- [ ] Only the active speaker's mouth moves; mouth shapes held 4–6 frames; returns to closed at phrase breaks.
- [ ] Every visible character blinks roughly every 2 s (8-frame blink), timers not synchronised.
- [ ] Listeners look at the speaker; eye/head turns take 4–8 frames.
- [ ] No frame-identical freeze longer than ~2 s; camera drift or idle sway present.
- [ ] Walks: 14–15 f per step, no foot sliding, arms counter-swing.
- [ ] Seated: hips/legs locked, only upper body animates.
- [ ] Props held by hands stay parented (plates, broom, phone, banknote, bag).
- [ ] Shot length 2–12 s; reaction cuts 0.7–2.5 s; 180° rule respected.

---

## 8. Reference 2: "Thand mein 5 jugadu bahuein" (30:20, 854×480, 30 fps) — measured

Frame-difference pass over all 54,596 frames, plus contact sheets every 5 s and frame strips of close-ups.

| Property | Measured | Rule |
|---|---|---|
| Shots | 455 shots, mean 4.0 s, 90 % under 9.9 s | Dialogue singles 2–6 s, group shots up to ~10 s |
| Animated on | ones: 81.7 % of frames have a new drawing | Something always moves (camera drift, breathing, blink, gaze) |
| Holds | 37 holds ≥ 1 s in 30 min, longest 4.3 s | Never freeze longer than ~4 s |
| Blink | ~9 frames: half, closed lid (skin + lash curve) ×4, half | Same as section 4.3, slightly longer closed phase |
| Eyes | iris darts left/right every ~1–2 s while listening, snaps in 1–2 frames | Listeners must look alive: gaze shifts, not only blinks |
| Head | small tilt/turn between lines; 3/4 view toward the partner | Face each other in two-shots |
| Winter cues | white breath puff from the mouth on lines, knit sweaters/cardigans/mufflers | Cold-story scenes get breath puffs |
| Staging | families lined up in a row facing camera (5–7 people), dining-table rows, bust-shot close-ups | Wide row → singles of the speaker → back to row |
| Inserts | calendar / clock / sunrise card for time jumps, "End of flashback" title card | Use a 1–2 s insert for time skips |
| Art style | flat 2D vector, thin even dark outline, flat fills; only cheek blush + nose highlight; adults ~6.5–7 heads tall | Characters must be drawn in this style; automatic vector tracing of painted sheets lowers quality (tested with vtracer) — request sheets drawn in this style instead |

### 8.x Blink and talking-arm detail (frame-by-frame, 22:24 close-up, 30 fps)
- **Blink = 10 frames, lid slides, no lash stroke.** Lid coverage per frame ≈ 30 %, 60 %, 85 %, 100 %, 100 %, 100 %, 85 %, 62 %, 38 %, 15 %.
  The lid is one flat skin tone, a touch rosier than the cheek, and fills only the eye OPENING (inside the black outline).
  The drawn outline and upper lashes stay exactly as painted the whole time. There is NO dark line across the closed eye.
  Rig: `rig.eyelid_ref` + `eye_parts(...)['Omask']` (the opening is found as the region the outline encloses, minus the outline
  band measured where the white meets the line; works for iris-touching-lash eyes and eyes next to hair).
- **Talking arm.** A listener's arms hang at the side. When a line starts, the gesture arm comes up from the elbow in ~0.3 s
  (≈9 frames, eased), stays up with a small 2–5° sway while talking, dips briefly on long speeches (every ~7 s), and goes back
  down in ~0.3 s once the line ends. Short pauses (< 0.8 s) keep the arm up.
  Rig for art drawn with a raised palm-up arm: `Character._prep_arm` cuts the forearm+hand that sticks out of the body (a
  morphological opening at forearm width removes it), the elbow is the middle of that cut, a round joint disc hides the seam;
  `Character.arm_pose(p, img, deg)` rotates it (standing: lowers to hang at the side; seated: ~55 % so the hand rests on the knee).

---

## 9. Production rules from the user's notes (Teen Bahuon) — these override anything above

### 9.1 Pose and view
- **3/4 view in every scene. Never use a front-facing drawing.** Pick the 3/4 drawing of each character and mirror it so
  they face whoever they talk to. If the only drawing of a pose is frontal, pick another pose (e.g. Sasur sits at the table
  in his 3/4 cooking-stance drawing; the ladle hand stays below the tabletop).
- **No hand gestures while talking** (this replaces the "talking arm" in 8.x). Arms stay as drawn; the body talks with the lean
  in 4.1 and the lip set.
- One costume per character per scene: if two drawings of a character have different sweaters, use only one of them in that
  scene (e.g. seated men use their Seated_Listening drawing for the whole dining scene).

### 9.2 Talking camera
- **While someone talks, the camera holds a medium single on that character**: head near the top (about 10 % room), cut at the
  hips or upper thighs, so the speaker fills the frame height. A neighbour may be cut off at the frame edge. Put lead
  room on the side they look toward.
- Slow eased push-in on the single (3–8 % over the shot). Change shot on each new speaker. Use a 2–3 s reaction single or group
  shot inside a long speech (over about 7 s).
- Coverage: wide row to establish → singles on each line → group or reaction shot → inserts for the narration.
- Narration lines get inserts on the props the narrator names (tap, kadhai, calendar, basket), not a talking head.

### 9.3 Dining-table staging (as in the reference)
- Use a plate whose chairs and table are **separate layers** (Drive BGs `38_Indoor_Dining_Wide`, `10_Indoor_Dining_Room`).
  Stack the layers in this order: wall plate → chairs → people → table base and legs → tabletop and cloth → props on the table.
- Seated people sit **behind** the table. The tabletop edge hides them from the lap down, so hands on knees never show above
  the table. On plate 38: seated head top y≈2035, tabletop edge y≈2881. Women standing behind the table: their head is about
  0.27 m (≈350 px) above a seated head, and their feet are hidden.
- Men in a row on chairs 1–4 face right. The women stand at the other end facing them. An entrance comes from the stairs on
  the right. Leave unused chairs out.

### 9.4 Backgrounds (Drive folder "BGs", 39 PSDs, 7680×4320)
- Download each PSD with the `drive.usercontent.google.com/download?id=<id>&export=download&confirm=t` URL; the Drive
  connector refuses files over 10 MB. Export `bg.png` plus every named layer as a cut-out PNG, with its bbox in
  `layers.json`. Layer PNGs are cropped, so paste each one at its bbox x0, y0.
- Plate scale: on plate 38, 1 m ≈ 1300 px (chair back height); on plate 22, 1 m ≈ 1900 px (fridge height). Set each sprite's
  scale per plate from such an object.
- Plates used in Teen Bahuon scene 1: 24 house entry (opening, with drifting fog), 38 dining wide, 22 kitchen fridge (tap and
  bucket on the stone wall, fridge and calendar), 05 kitchen (stove and kadhai). Plate 21 (counter) is a blurry photo; avoid it.

### 9.5 Blinks and mouths on seated or other pose drawings
- The face pack is cut from Silent_Straight. To move it onto any other drawing of the same character, run
  `tools/face_register.py standing.png face_dir pose.png out_dir`. It matches the face over scale, rotation and position
  (typical match 0.6–0.9, scale 1.13–1.25).
- Then use `Face2(pose_sprite, out_dir, own=True)`. The lid is built from that drawing's own eye opening, and the closed line
  is moved onto it. This removes the flat skin ovals and the iris showing through.
- **Glasses** (Sasur): the rim touches the eye, and the own-eye lid can break the rim. Draw his blink only when he is small in
  frame; in close shots hold the blink.
- `LipSet` lip kinds:
  - 'f': red lips, bounded to the solid red so chin shading and the jaw-outline fringe are left out.
  - 'p': unpainted or elder lips (darker than the skin, still warm). Clean-shaven men and Saas fall back to it automatically.
  - 'm': moustache.
  Always check a lip-set sheet (closed, half, ¾, closed eye, A, O, E) for every character and pose before a render.

### 9.6 Reference implementation
`samples/teen-bahuen/scene1_v2.py`: the whole of scene 1 (2:22.6), covering the speaker turns, shot list, dining staging,
inserts, fog, calendar and milk bill, laundry basket, and a multiprocess render.

### 9.7 Set the scene where the script says (scene 1 = kitchen) — user notes, v3
- **Read the script's scene line first** and stage the scene there. Teen Bahuon scene 1 is the KITCHEN: Rajesh asks for his
  tiffin, his brother Deepak walks into the kitchen asking for his sweater, the three bahus are in the kitchen, and Saas comes in later.
- **Set the room before anything happens.** Every prop the script names is already in place from the first frame:
  - the three open tiffins together in one place;
  - the empty balti under the tap;
  - last night's kadhai on the stove, which Saas looks at later;
  - the calendar under the milk bill on the fridge;
  - the laundry basket in the corner.
- **Utensils sit ON the counter top, never below it** (plate 22: counter top y ≈ 1965). Only the laundry basket stands on the floor.
- **Old food looks old.** Use dry, dark, stale browns, a crust ring at the pot wall and cracks. No steam. Any smell is a faint
  dull-grey wisp.
- **Props come from Google's open-source Noto Emoji vectors** (github.com/googlefonts/noto-emoji, `2D/svg`, Apache-2.0/OFL).
  Copy the SVGs used into the repo with the licence (`samples/teen-bahuen/props_noto/`). `props_noto.py` renders and arranges them:
  - 🍲 old kadhai: the steam path is dropped from the SVG and the food fills are swapped for dry colours;
  - 🚰 tap: the glass is cut off; it has an air puff and a drop;
  - 🪣 bucket;
  - 🧺 basket with 👚 👕 🧣 heaped inside;
  - 🗓 calendar with five days ringed red and a 🔑 in the first;
  - 🧾 milk bill.

  Draw a prop yourself only when Noto has no such vector (e.g. the steel tiffin).
- **Characters face each other.** Measure each drawing's facing before staging, because file names and memory are not reliable.
  Compare the mouth centre with the middle of the head at eye height: mouth to the right of the middle means the face is
  turned right. Hair falling to one side skews this, so check by eye.
  - Measured: B02, B03, S01 face right. B04 faces left. M02, M04 Seated_Listening face left. M01 Walking_With_Bag faces
    left. S02 Walking_With_Chai and Cooking_Stance face left.
  - Stage the groups so most drawings need no mirror: on plate 22 the bahus stand on the left facing right, and the men sit
    on mudhas on the right facing left.
  - Whoever someone answers, they face that person (e.g. Mohan turns to Deepak while Deepak is there).
- **Eye line**: if a drawing's eyes look the other way from its face (M02 seated), slide the irises with
  `Face2.look(img, frac)`. It moves iris and pupil inside the drawing's own eye opening; outline and lashes stay as drawn.
  Blinks still work on top.
- **Front-facing standing drawings of the men are not used.** The men sit on mudhas in their 3/4 Seated_Listening drawings.
  A man who walks in uses his 3/4 Walking_With_Bag drawing, with the leg-lift walk warp and a bob. The mudha is drawn per frame
  under his hips, so it follows when he is mirrored.
- Reference implementation: `samples/teen-bahuen/scene1_v3.py` (kitchen, 2:22.6).
