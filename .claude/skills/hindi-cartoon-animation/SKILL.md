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
| True freezes | Rare. Longest frame-identical hold measured: 62 frames (2 s, a quiet thought-insert in clip 10). Typical max hold inside a shot: 4–20 frames. | Something always moves: head sway, blink, mouth, gesture loop, steam (dialogue singles are locked off, so the life comes from the character, not the camera). Never leave a fully static frame longer than ~2 s. |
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
| **Camera follows the voice** | Whoever is talking must be on screen and framed (single, or two-shot with the listener) for the whole line. Never hold on a listener while someone else speaks, and never cut to an object insert that removes the speaker during dialogue: show the insert **picture-in-picture** (round inset in an upper corner, on the side with no faces) and keep the speaker in frame. Full-screen inserts are for narration only. |
| **Faces stay in frame** | No head or face may be cut by the frame edge, at any point in a camera move. A character is either fully in (head plus a margin) or fully out. Bodies, hands and feet may be cropped. Check the start, middle and end of every push-in or pan. |
| **Keep changing the picture** | Don't hold one set for a whole scene. Every scene gets 2–4 locations (establishing exterior, interior, a cutaway that illustrates the narration), and long lines are split into different framings (medium → two-shot → close-up) every ~5 s. Median shot ≈ 4.5 s. |
| **Flashbacks have their own world** | A flashback (e.g. the heroine's maika) uses a different village plate set (its own fields, lanes and hut), so the viewer knows at once it is another place; keep the plates ungraded. Show what the narration says about the home: a poor village hut has a mud chulha burning in the middle of the room (no heater, no gas), with the family seated around it in the fire's glow. |
| **Show what is said** | When a line names a place, object or action, the picture shows it on that word: a named house gets a wide plate and a push-in to the door; "ye meri khaas cheez" starts close on the speaker and zooms out to reveal the object in her hand; a hidden dibbi gets a full-screen insert (whole object visible, plain light-coloured backdrop). Never a blank plate during narration. |
| **Original plates, no casts** | Use the background painting as it is. No white/blue winter wash, no warm flashback tint. Cold is fog drifting across the painting, clouds moving, smoke and breath. |
| **Normal sizes** | Characters are small and natural against the set: one fixed size per character, scaled by depth from the plate's horizon. Two people at the same depth are the same height (a saas is never tiny next to a giant bahu). Zoom the camera; don't enlarge people. |
| **Face the addressee** | The speaker turns toward the person spoken to (saas → bahu, Riya → Rohan), also when handing something over. |
| **Clean frame edges** | No strip of a half-seen person at the frame edge (a figure is ≥ 40 % in or fully out), no body without its head, and the framed head's top near the top of the frame (no big empty wall above a close-up). |
| **Reference camera grammar** | Measured on a 49-clip reference (`samples/reference-analysis/`). Each place has a few fixed setups: a wide, a two-shot (heads ≈0.20 H, facing each other, the gap filled with props) and one **centred, locked-off single per speaker** (head 0.35–0.53 H, hair 0.06–0.17 H below the top). Singles never move. Wides and two-shots push in or pull out slowly at a constant rate (≈1–2 %/s). Every change of place or time is a dip to black (14 frames down, 1 black frame, 14 up). No over-the-shoulder, Dutch, overhead or split-screen shots. Never cut between two framings of nearly the same size and position (jump cut). |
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

### 4.2 Listening / idle (quiet poses) — see `frame-strips/listener-blink_clip07.jpg`
- Mouth closed (lips may shift very slightly).
- Head drifts slowly (≤ 3° over 1–2 s), eyes aimed at the current speaker; when the speaker changes, eyes/head turn to the new speaker over **4–8 frames**.
- Body is still; breathing sway is barely visible. Hands rest: on lap (seated), at sides or one hand holding sari pallu/dupatta/bag (standing).
- Reaction beats: brows knit + small mouth for concern; brows up + small "O" for surprise; slow nod for agreement.

### 4.3 Eye blink — see `frame-strips/blink-timer_clip15.jpg`
- **Blink shape sequence (≈ 8 frames total)**: open → half-lid (1 f) → ¾ lid (1 f) → **closed lids, drawn as skin-coloured ovals with outline (3 f)** → ¾ (1 f) → half (1 f) → open.
- **Frequency**: automatic timer, **every ≈ 40 frames (≈ 1.3 s)**: the 49-clip reference measures blinks of ~8 frames (1 half, 4–5 closed, 2 half) every 1.2–1.4 s, regular, for speakers and listeners alike. The older 15-clip set measured ≈ 57 frames (clip 15 measured: blinks at frames 27, 132, 189, 198, 255, 312, 369, 426). Occasionally a **double blink** (two blinks ~9 frames apart).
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

- Meals: nobody eats standing. If any diner has no floor-sit pose, seat the whole family on chairs behind a dining table (tablecloth to the floor, plates in front of each, the pot on the table) rather than mixing standing and sitting people. A standing body cut at the hips with a pasted lap looks detached; behind a table the cut is hidden by the table top.
- On a charpai/bed: sit on its edge with the seated pose, feet on the floor. Sleeping: lying under a razai, eyes closed, quilt breathing.

### 4.7 Work loops
- **Sweeping** (clip 05, `sweep-loop_clip05.jpg`): long broom held with both hands low; body slightly bent; broom tip sweeps a pendulum arc on the ground, ≈ 0.7–1 s per stroke *(approx)*, ease-in-out at each end; camera slowly pushes in/pans with her.
- **Raking / field sweeping** (clip 11): same arc, larger body bend, other characters stand idle watching.
- **Cooking / stirring** (clip 03, 13): seated at floor stove, ladle hand loops a small circle; other hand steadies the pot; flames and steam are looping overlays on the pot.
- **Holding dishes / serving** (clip 09): the arm is held out with the palm open and up, and the object (dibbi, pot, plate, katori) rests on the palm; the pose stays the same for the whole scene while the character talks or listens. The object is centred over the middle of the palm and drawn above the hand, its bottom on the palm (no fingers drawn over it; fingertips show on one side, the wrist on the other). It never floats; anything put down rests on the floor, a chowki, a counter or the chulha.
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

### 4.10 Emotion and body effects
- **Worried:** inner ends of the eyebrows lift (brow flip), eyes glisten, tears roll down in drops; hold the face 1–2 s after the line.
- **Cold:** a fast small body shiver (≈ 11 Hz, a few pixels) while the character is outside or ill.
- **Cough:** a small forward bend of the torso on each cough with a real cough sound (inhale, then 2–3 throaty coughs with a voiced tail), never a thud/knock; the camera does not shake. A doctor is his own character, not a recolour of the cast.
- **Aroma (khushbu):** soft steam curls rising from the pot or dabba and drifting toward the listeners.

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
3. **Block dialogue**: who speaks per line, and **when**. Time the speaker turns from the actual voiceover. If each character has its own TTS voice, split the audio at pauses and assign the chunks by voice (a per-speaker MFCC model plus dynamic programming in script order, as in `samples/khichdi-full/align_full.py`). Word counts alone drift by seconds, which puts the lip-sync on the wrong person. Then give every line a shot on its speaker, or a slow push-in across 2–3 lines.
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
- [ ] The speaker of every line is on screen (single or two-shot) for the whole line; their lip-sync starts with the voice, not seconds before or after.
- [ ] No face cut by the frame edge at the start, middle or end of the camera move; picture-in-picture inserts don't cover a face.
- [ ] The scene changes location/framing at least every ~10 s; narration is illustrated with cutaways, not one static plate.
- [ ] Only the active speaker's mouth moves; mouth shapes held 4–6 frames; returns to closed at phrase breaks.
- [ ] Every visible character blinks roughly every 2 s (8-frame blink), timers not synchronised.
- [ ] Listeners look at the speaker; eye/head turns take 4–8 frames.
- [ ] No frame-identical freeze longer than ~2 s; idle sway, blinks and gesture loops present (singles stay locked off).
- [ ] Walks: 14–15 f per step, no foot sliding, arms counter-swing.
- [ ] Seated: hips/legs locked, only upper body animates.
- [ ] Props held by hands stay parented (plates, broom, phone, banknote, bag).
- [ ] Background is the original painting: no white/colour cast; fog and clouds sit inside the painting.
- [ ] Every named object/place in the line is on screen when it is said; inserts show the whole object.
- [ ] Sizes match the set and each other; objects rest on surfaces (pot on the counter, plate on the floor).
- [ ] Held objects sit on the open palm of the arm-out pose, above the hand, same pose all scene; outstretched arms don't cross.
- [ ] A talking arm stops short of the next person; whoever answers faces the person they answer.
- [ ] Every seated character uses a sitting pose from their own rig (floor, mudha or charpai edge); no pasted laps.
- [ ] Extras are rigged characters with feet on the ground (paths, not crops); nobody sits where it makes no sense.
- [ ] A new role (doctor) is a character not used elsewhere; coughs sound like coughs and don't shake the camera.
- [ ] Shot length 2–12 s; reaction cuts 0.7–2.5 s; 180° rule respected.
- [ ] No body slivers at the edges, no headless bodies, headroom right; consecutive shots of one set change size or angle (no jump cuts).
- [ ] Dialogue has angles: over-the-shoulder shots alternate with singles; moves vary (creep, drift, push, pan).
- [ ] The end card is clear of passers-by.
