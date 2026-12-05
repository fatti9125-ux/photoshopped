---
name: vector-animation
description: Combined guide to the four Adobe Animate JSFL script packs in jsfl/ (AnJsflScript, Simtey-Animate, flash-jsfl-tools, Lhugueny-Lip-Sync-Helper) for 2D vector/cutout animation of Hindi storytelling cartoons. Use when installing or running JSFL commands in Adobe Animate, choosing which script does a job (talking/lip-sync, head shake/nod, walk, phone call, camera shake/focus/transition, easing, loops, shadows, batch library/layer cleanup, export to PNG/SWF/GIF/After Effects), translating AnJsflScript's Chinese script names, or writing new JSFL in the same style. Also covers rendering Animate .fla character rigs headlessly (no Animate) into full story videos synced to a voiceover: speaker alignment by voice, camera that follows the speaker, face-safe framing, picture-in-picture inserts.
---

# Vector Animation: JSFL toolkit for Adobe Animate

This skill combines four JSFL repos that live in `jsfl/` at the repo root. See `jsfl/README.md` for their sources, commits and licenses.
Pair it with the **hindi-cartoon-animation** skill: that one sets *what* the motion must look like (timing, locks, blink rate), and this one says *which script produces it in Animate*.

| Pack | Path | What it's best at | Runs on |
|---|---|---|---|
| **AnJsflScript** (rabit2022, GPL-3.0) | `jsfl/AnJsflScript/lib/**` | 206 one-click commands: character FX, head motion, camera moves, easing, loops, audio, batch ops, export. | Animate 2024, Windows 11 (author-tested). UI/alerts are Chinese. |
| **Simtey-Animate** (Simon Thery, MPL-2.0) | `jsfl/Simtey-Animate/*.jsfl` | TV-series production helpers: eye-swap sync, easing presets, frames-to-graphic, batch SWF/PNG export, shadow extraction. | Animate CC+ (uses the `an.` API alias). |
| **flash-jsfl-tools** (Mark Knol, no license) | `jsfl/flash-jsfl-tools/commands/*.jsfl` | Library and timeline housekeeping: organize/rename library, organize layers, random rotation, random instance swapper. | Flash CS4 to Animate; README warns some fail in CC. |
| **Lhugueny-Lip-Sync-Helper** (NotDaemonius, MIT) | `jsfl/Lhugueny-Lip-Sync-Helper/LhuguenyLipSyncHelper.jsfl` | Auto-inserts in-between transition mouths on a mouth layer. | Animate CC. |

---

## 1. Install & run

### 1.1 Find the Commands folder
Windows: `%LOCALAPPDATA%\Adobe\Animate 2024\en_US\Configuration\Commands`
macOS: `~/Library/Application Support/Adobe/Animate 2024/en_US/Configuration/Commands`
The folder name changes with version and language. A JSFL file containing `fl.trace(fl.configURI)` prints the real config path; add `Commands/` to it.

### 1.2 Simtey, flash-jsfl-tools, Lhugueny: copy into Commands
- Copy the `.jsfl` files **plus any matching `.xml`** (`ST_FramesToGraphic.xml`, `ST_numLayers.xml`). `ST_numLayers.jsfl` loads `an.configURI + 'Commands/ST_numLayers.xml'`, so the XML must sit next to it.
- Restart Animate. The scripts are listed under **Commands**. Assign shortcuts in **Edit → Keyboard Shortcuts → Commands**.

### 1.3 AnJsflScript: keep it as a folder
1. Leave `jsfl/AnJsflScript/` intact and **keep the folder name `AnJsflScript`**. Each script finds the project root by matching `AnJsflScript` in `fl.scriptURI`, then loads `config/require/CheckEnvironment.jsfl` and its RequireJS modules in `Core/` and `Third/`.
2. Every time you start Animate: **open an FLA first**, then **Commands → Run Command… → `AnJsflScript/FirstRun.jsfl`**.
3. Run any script under `lib/` the same way. You can also copy one into Commands, but it must still be able to reach the `AnJsflScript` folder, so the usual approach is to point **Run Command** at the file inside the folder.
4. If something misbehaves after editing scripts, run `config/require/ReRun.jsfl` to clear the module cache.

### 1.4 Safety notes
- Scripts marked `!!!` reach outside Animate. `00.快捷✔/12.!!!磁力粘贴` runs PowerShell `Invoke-WebRequest` to download a clipboard image URL. `10.导航✔/00.!!!导航到网址` opens kimi.com. `11.高级✔/04.!!!安全保存` writes backup files. Run them only when you mean to.
- A `#` prefix (`#06.环绕飞行`, `#02.复制动作`, `#04.走路-短腿`) means the author hasn't finished the script. Expect rough edges.
- `*.generated.jsfl` files are compiled from the matching `.ts`. Edit the `.ts` if you rebuild, or just edit the `.jsfl`.
- The `config/start/*.ps1` scripts only launch Animate/FirstRun for the author's dev setup, and `config/scripts/Audio/*.ps1` read audio durations through Windows Shell. You don't need either for normal use.
- **Save before running any batch or library command.** Most can't be fully undone.

---

## 2. Hindi cartoon tasks → which script

Timing targets come from the hindi-cartoon-animation skill: 30 fps, animated **on ones**, blink every ≈40 frames (≈1.3 s; the 49-clip reference measures 1.2–1.4 s, ~8 frames per blink), a speaker never fully static for more than ~2 s.

| Story-video task | Use | Notes |
|---|---|---|
| **Lip-sync to Hindi voice** | (1) Import WAV → `AnJsflScript/lib/11.高级✔/08.音画同步` (forces **Stream** sync, warns if a clip is > 60 s). (2) Key the mouth symbol per syllable (Graphic symbol, `firstFrame` = mouth shape). (3) `Lhugueny-Lip-Sync-Helper` fills transitional mouths. | Split long narration into ≤ 60 s files *before* import or picture drifts from sound. For automatic phoneme timing, generate keys outside Animate (e.g. Rhubarb Lip Sync `--recognizer phonetic`, which is language-independent and so works for Hindi) and set `firstFrame`s from its TSV with a small JSFL loop (§5). |
| Mouth keys mirroring an audio layer | `06.图层✔/03.自动说话` (Auto talk): select **two layers**, one with sound and one mouth layer. It copies the sound layer's keyframe positions onto the mouth layer. | Pair with `06.图层✔/02.拆分音频` (Split audio), which cuts a stream sound at the selected keyframe so each segment has its own key. |
| Talking head motion | `02.头部✔/00.一键摇头` (head shake while talking, selected head symbol, 4 to 6 frame keys, asks direction + strength), `08.丝滑摇头` (smooth shake), `03.一键摆头` (sway), `02.一键点头` (nod) | Match the reference: small sway while speaking, nod on agreement. |
| Listener idle | `02.头部✔/03.一键摆头` at low strength + `20.一键听音乐` (gentle rhythmic bob) | Keep it subtle; listener eyes stay on speaker. |
| Expression heads | `02.头部✔/10.一键万能头` (select ≥ 2 expression symbols, which builds one "universal head" symbol), `11.组装万能头` / `12.分离万能头` (assemble / split), `06.一键震惊` (shocked), `09.一键生气` (angry) | A universal head = one Graphic symbol whose frames are expressions, which you swap via `firstFrame`. |
| Hair / dupatta / sari follow-through | `02.头部✔/13.后发跟随` (back-hair follow), `07.优化✔/04.裙带飘动` (skirt/ribbon flutter, angle 1 to 10) | Good for dupatta and pallu ends. |
| Eye blinks / eye sync | `Simtey ST_EyeSwap` syncs keyframes of the eye-part layers to the selected graphic's exposure (edit the layer names at the top of the file). | **No pack has an automatic blink timer.** See §5 for a 10-line JSFL that drops blink keys every ~57 frames. |
| Walk | `AnJsflScript/lib/09.动作/#04.走路-短腿` (short-leg walk; select 2, 4 or 5 parts, sorted left→right) | Unfinished (`#`). For full walks, rig and key manually, then loop with Smart loop. |
| Phone call | `21.手部/20.打电话` (Phone call: select hand/arm, which builds hand-to-ear motion) | Mouth stays hidden behind hand during hold. |
| Work loops (sweeping, cooking, stirring) | Animate one cycle inside a Graphic symbol → `00.智能循环✔/01.循环` (Loop) or `00.智能循环` (Smart loop) | `05.反向循环` = loop reversed, `02.播放一次` = play once, `03.单帧` = hold single frame. |
| Camera push-in / reframe | `04.运镜✔/06.一键聚焦` (Focus on selection), `12.整体移动` (move all), `08.图层深度` (layer depth / parallax), `10.重置摄像头` (reset camera) | Reference style uses slow eased zooms. Apply ease from §3.5. |
| Shock / drama beats | `04.运镜✔/01.镜头抖动` (camera shake), `01.角色✔/02/03.震惊` (shock, layer/symbol), `04.一键发抖` (tremble) | |
| Flashback / thought insert / monologue | `06.图层✔/06.一键独白` (monologue) / `07.解除独白` (undo it), `04.运镜✔/07.独白黑幕` (monologue black screen), `06.图层✔/08.一键剪影` (silhouette) | |
| Scene change / dip to black | `04.运镜✔/09.一键转场` (transition), `01.角色✔/11.渐变消失` (fade out) | Reference dip-to-black is ~0.3 to 0.5 s (9 to 15 frames). |
| Character shadow / light | `01.角色✔/12.一键阴影` (shadow), `13.一键打光` (lighting), `Simtey ST_ExtractShadowLayer` (pulls a layer named `SHADOW` out of a graphic) | |
| Background loops (walking past fields, cart moving) | `03.打斗/04.背景循环` (BG loop), `05.背景拓宽` (widen BG) | |
| Crowd (village gathering, market) | `03.打斗/02.排兵布阵` (formation) with variants `_neat`, `_random`, `_staggered`, `_perspective` | |
| Hand-off to After Effects | `11.高级✔/09.导出到AE` (export to AE), `11.高级✔/10.导出音轨` (export soundtrack), `Simtey ExportLayersPNG` / `ST_ExportSwf` | |
| Preview / thumbnail | `11.高级✔/00.输出预览图` (PNG), `01.输出动态图` (GIF), `13.批量预览图` (batch previews) | |

> ⚠️ **Don't use `Simtey ST_AnimToTwo`** for this style. It re-times animation to twos, and the Hindi reference style is on ones.

---

## 3. Full catalog

### 3.1 AnJsflScript (`jsfl/AnJsflScript/lib/`)
Folder names keep the author's `✔` (meaning "finished category"). English names are translations.

**00.快捷✔: Quick actions**
| File | English | What it does |
|---|---|---|
| 00.跨域剪切 | Cross-scope cut | Cut from inside a symbol and paste at another timeline level. |
| 01.原位粘贴 | Paste in place | |
| 02.水平翻转 / 03.垂直翻转 | Flip H / Flip V | Flip selected instances (character facing). |
| 04.元件复制 | Duplicate symbol | Copy the selected symbol. |
| 05.元件分身 | Symbol clone | Make a clone of the selected instance. |
| 06.一键回正 | Straighten | Reset rotation/skew. |
| 07.一键回中 | Center | Center on stage. |
| 08.智能交换 | Smart swap | Swap selected symbols. |
| 09.一键等高 | Match height | |
| 10.音量调节 | Volume adjust | Sound envelope volume. |
| 11.完全复制 | Deep copy | |
| 12.!!!磁力粘贴 | Magnet paste | ⚠️ Downloads image from clipboard URL via PowerShell. |

**00.智能循环✔: Graphic symbol loop modes**
00.智能循环 Smart loop · 01.循环 Loop · 02.播放一次 Play once · 03.单帧 Single frame · 04.倒放一次 Play once reversed · 05.反向循环 Loop reversed · 06.回到首帧 Back to first frame · 13.循环单帧 Loop single frame

**01.角色✔: Character effects**
00.瞬移-出现 Teleport in · 01.瞬移-消失 Teleport out · 02.震惊-图层 Shock (layer) · 03.震惊-元件 Shock (symbol) · 04.一键发抖 Tremble · 05.一键瞬冲 Dash · 06.灵魂出窍 Soul leaves body · 07.一键变身 Transform · 08.一键遮罩 Auto mask · 10.一键石化 Petrify · 11.渐变消失 Fade out · 12.一键阴影 Drop shadow · 13.一键打光 Lighting (+ `13.一键打光_new`) · 20.金光护体 Golden aura · 21.水中倒影 Water reflection

**02.头部✔: Head**
00.一键摇头 Head shake (talking) · 01.虾仁摇头 Exaggerated meme shake · 02.一键点头 Nod · 03.一键摆头 Head sway · 04.一键抬头 Look up · 05.一键低头 Look down · 06.一键震惊 Shocked · 07.一键甩头 Head toss · 08.丝滑摇头 Smooth shake · 09.一键生气 Angry · 10.一键万能头 Build universal head · 11.组装万能头 Assemble universal head (+ helper scripts: frame picker by keyframe/label, shake action, internal) · 12.分离万能头 Split universal head · 13.后发跟随 Back-hair follow-through · 20.一键听音乐 Listening bob

**03.打斗: Action / FX**
00.曲线运动 Curve motion · 01.残影效果 Afterimage · 02.排兵布阵 Crowd formation (ascii_art / neat / perspective / random / staggered) · 03.一键发光 Glow · 04.背景循环 Background loop · 05.背景拓宽 Widen background · #06.环绕飞行 Orbit flight (unfinished) · 07.万剑归宗 Swords converge · 08.!!!一键破碎 Shatter · 09.!!!一键爆炸 Explosion · 10.扩散虚影 Spreading ghosts · 11.一键漂浮 Float · 12.动作模糊 Motion blur · 13.一键翻滚 Roll/tumble

**04.运镜✔: Camera**
00.镜头旋转 Camera rotate · 01.镜头抖动 Camera shake · 02.旋转运镜 Rotating move · 03.风车运镜 Windmill spin · 04.辅助相机 Helper camera · 05.一键分屏 Split screen · 06.一键聚焦 Focus/zoom to selection · 07.独白黑幕 Monologue black screen · 08.图层深度 Layer depth (parallax) · 09.一键转场 Transition · 10.重置摄像头 Reset camera · 11.解除滤镜 Remove filters · 12.整体移动 Move everything · 13.一键羽化 Feather

**05.补间✔ / 05.补间具体✔: Tweens & easing**
00.设置缓动曲线_下拉菜单 Set ease curve (dropdown) · 20.智能补间 Smart tween.
One-click eases: 缓入 Ease-in / 缓入缓出 Ease-in-out / 缓出 Ease-out × Classic, Cubic, Circ, Quint, Back, Bounce (in-out also has Sine). Files `00–05` in, `10–15` in-out, `20–25` out.

**06.图层✔: Layers & audio**
00.复制多帧 Copy frames · 01.粘贴多帧 Paste frames · 02.拆分音频 Split audio at keyframe · 03.自动说话 Auto talk · 04.高级透明 Advanced alpha · 05.动作模糊 Motion blur · 06.一键独白 Monologue · 07.解除独白 Undo monologue · 08.一键剪影 Silhouette · 09.解除剪影 Undo silhouette · 11.正片叠底 Multiply blend · 12.批量错开层 Stagger layers · 13.整列关键帧 Keyframe column · 20.图层锁定 Lock · 21.图层解锁 Unlock · 22.删除空层 Delete empty layers · 23.翻转图层 Reverse layer order

**07.优化✔: Optimize / look**
00.一键清晰 Sharpen · 01.一键流畅 Smooth playback · 02.统一线宽 Unify stroke width · 03.一键改色 Recolor · 04.裙带飘动 Skirt/ribbon flutter · 05.阵法波动 Magic-circle ripple · 06.图片压缩 Compress images · 07.图片清晰 Bitmap smoothing · 09.一键q弹 Bouncy squash · 10.位图转矢量 Bitmap → vector · 11.一键描边 Outline (+ color picker) · 12.原样打散 Break apart in place · 13.特效压缩 FX compression

**08.批量✔: Batch**
00.批量改名 Rename · 01.批量复制 Copy · 02.批量文件夹 Folders · 03.批量图层 Layers · 04.批量加帧 Add frames · 05.定量补帧 Pad to N frames · 06.批量删帧 Delete frames · 07.批量库清理 Library cleanup · 08.批量转元件 Convert to symbols · 09.元件批复制 Duplicate symbols · 10.剪辑转图形 MovieClip → Graphic · 11.批量改帧长 Change frame length · 12.转高清位图 HD bitmap · 13.取消父子级 Remove parenting

**09.动作: Actions** · #02.复制动作 Copy motion (unfinished) · #04.走路-短腿 Short-leg walk (+ 左腿/右腿 left/right leg)

**10.导航✔** · 00.!!!导航到网址 Open URL · 01.清理插件 Clean plugin cache

**11.高级✔: Advanced / export**
00.输出预览图 Export preview PNG · 01.输出动态图 Export GIF · 02.导出库音频 Export library audio · 03.导出库图片 Export library images · 04.!!!安全保存 Safe save · 05.打开存档 Open backup · 06.隐藏图层 Hide layers · 07.显示图层 Show layers · 08.音画同步 Audio/video sync check · 09.导出到AE Export to After Effects · 10.导出音轨 Export soundtrack · 11.诊断崩溃 Diagnose crash · 12.拆分到文件 Split into files (by keyframes / objects) · 13.批量预览图 Batch previews · 20.优化帧数 Optimize frame count

**12.动效✔** · 03.!!!随机水印 Random watermark · 20.图片转帧动画 Image sequence → frame animation

**13.元件✔: Symbols**
00.元件同步 Symbol sync · 01.元件重置 Reset symbol · 02.音频透入 Audio fade-in · 03.音频透出 Audio fade-out · 04.统一中心点 Unify center · 05.重置中心点 Reset center · 08.重置注册点 Reset registration point · 20.交换元件-XUL Swap symbol (dialog) · 21.批量选中 Batch select

**14.滤镜✔: Filters**
00.调改色 Adjust color · 01.模糊度 Blur · 02.透明度 Alpha · 03.发光度 Glow strength · 04.发光色 Glow color · 05.复制滤镜 Copy filters · 06.粘贴滤镜 Paste filters · 07.清除滤镜 Clear filters · 20.交换滤镜 Swap filters

**20.音频: Audio** · 20.批量导入音频 Batch import · 21.批量静音 Batch mute · 22.批量删除音频 Batch delete

**21.手部: Hands** · 20.打电话 Phone call

**Dev tools** (`jsfl/AnJsflScript/Tools/`): open plugin/command folders, close all docs, print symbol positions/keyframe positions/rectangles/transform points, view filters/fill/stroke, count sounds on a layer, list globals, list all symbols.

### 3.2 Simtey-Animate (`jsfl/Simtey-Animate/`)
| Script | What it does | Edit before use? |
|---|---|---|
| `ST_FramesToGraphic` (+ .xml) | Turn selected keyframes into a play-once Graphic symbol; option to keep or replace originals. | |
| `ST_StageMatchBG` | Resize stage to the background and prep for SWF export (see `ST_StageMatchBG_tutorial.pdf`). | Layer naming from *Go Astroboy Go!* |
| `ST_ExportSwf` | Batch export visible layers as SWFs next to the FLA (folders → merged SWF, works in nested graphics). | |
| `ExportLayersPNG` | Batch exporter (Matt Moore) for layers/library as SWF or PNG. | |
| `ST_EyeSwap` | Copy the selected graphic's exposure and sync keyframes on the eye-part layers at the current frame. | Layer names at top of file |
| `ST_EaseIn` / `ST_EaseOut` / `ST_EaseInOut` | Classic tween with the right ease. | |
| `ST_AnimToTwo` | Re-time animation to twos. | ⚠️ Not for this on-ones style |
| `KfColumn` | Insert a keyframe at the current frame on every unlocked, non-folder layer. | |
| `ST_SelectColumns` | Select a keyframe column, skipping first/last layers by name (e.g. animatic, audio). | Layer names |
| `ST_LayersToOl` | Nest selected layers into a new named Graphic symbol on a new layer. | |
| `ST_ExtractShadowLayer` | Pull the `SHADOW` layer out of a graphic and place it under the selected layer. | `layToKeepName` |
| `ST_DeleteAllParents` | Remove layer parenting on the current layer. | |
| `ST_ReverseMask` / `ST_ReverseMaskMulti` | Build an inverted mask from the selected shape(s). | |
| `ST_numLayers` (+ .xml) | Prefix layer names with their number. | |
| `ST_DrawingPaintBrush` / `ST_Drawing_paintBrush` | Select a thin red brush (posing/shadow tracing). | |
| `ST_RtkLayer` | Add a blank "retake" layer with a red brush for supervisor notes. | |

### 3.3 flash-jsfl-tools (`jsfl/flash-jsfl-tools/commands/`)
- **Library:** `Duplicate advanced` (deep-copy timelines), `Name it right!` (better symbol properties), `Organize library` (bitmaps/video into folders), `Multiple library rename`, `Rename library items`, `Selected Library Items to MovieClips` / `to Sprites`, `Check for empty clips in library`.
- **Selection:** `Transform selection manager` (relative/absolute transforms on many objects), `Selection to MovieClips`, `Bitmap Selection to MovieClips`, `Snap Selection to pixel`, `Snap to pixel`, `Multiple selection rename`, `Random rotation` (good for scattering leaves/stones/crowd).
- **Timeline:** `Organize layers` (auto-rename, remove empty), `Rename across layer`, `Frame to left` / `Frame to right`, `Random instance swapper` (vary crowd faces/props), `Create labels`.
- **Coding/doc:** `Log framelabels`, `Log instance names` (+ `getChildByName`), `Compile All` (publish all open docs), Flump-related checks.

### 3.4 Lhugueny-Lip-Sync-Helper
Select the **mouth layer**. Each keyframe must hold one Graphic symbol whose `firstFrame` is a mouth shape. Then run the command. For every pair of consecutive keyframes with a gap, it pastes 1 to 2 in-between mouths at the frames just before the next key, using a transition table.

Expected mouth symbol frame order (frames 0 to 10; a second set at 11 to 21 is also supported, e.g. side view):

| idx | Mouth | | idx | Mouth |
|---|---|---|---|---|
| 0 | closed (M/B/P) | | 6 | small teeth |
| 1 | slightly open | | 7 | TH |
| 2 | half open | | 8 | tongue (L) |
| 3 | fully open (aa) | | 9 | O-transition |
| 4 | teeth gap | | 10 | O / U |
| 5 | wide teeth (ee) | | | |

Examples from its table: *closed → fully open* inserts *half open, slightly open* (or just *slightly open* if the gap is 1 frame). *closed → O* inserts *O-transition*. *half open → O* inserts *O-transition, slightly open*.
Hindi mapping suggestion: अ/आ → 3, इ/ई/ए → 5, उ/ऊ/ओ → 10, प/ब/म → 0, त/द/न/ल → 8, स/श/च/ज → 6, rest → 1–2.

---

## 4. Hindi text in Animate
- Use a Unicode Devanagari font (Noto Sans Devanagari, Mukta, Hind, or Mangal) with **Static text** for titles and captions.
- **Embed the Devanagari glyph range** for Dynamic/Input text, or matras break on export.
- If conjuncts render broken, enable complex-script / World-Ready text layout in the text properties, or break the text apart to shapes before export.

---

## 5. Writing your own JSFL (patterns from these packs)

```js
// Boilerplate (Simtey style): works as a plain Commands-folder script
var doc = fl.getDocumentDOM(); if (!doc) { alert("Open an FLA"); }
var tl = doc.getTimeline();
var layer = tl.layers[tl.currentLayer];
```

**Auto blink timer** (the gap none of the packs fill). Select the eyes layer, which holds a Graphic symbol with frame 0 = open and frame 1 = closed:
```js
var doc = fl.getDocumentDOM(), tl = doc.getTimeline();
var li = tl.currentLayer, L = tl.layers[li], end = L.frameCount;
var every = 57, closed = 3;            // ≈1.9 s at 30 fps; 3-frame blink
for (var f = 30; f + closed < end; f += every + Math.round(Math.random()*12 - 6)) {
  tl.convertToKeyframes(f, f);          L.frames[f].elements[0].firstFrame = 1;
  tl.convertToKeyframes(f+closed, f+closed); L.frames[f+closed].elements[0].firstFrame = 0;
}
```

**Apply lip-sync keys from a TSV** (`time<TAB>shape`, e.g. Rhubarb output) to a mouth symbol:
```js
var txt = FLfile.read(fl.browseForFileURL("open", "Mouth cues (.tsv)"));
var doc = fl.getDocumentDOM(), tl = doc.getTimeline(), L = tl.layers[tl.currentLayer];
var fps = doc.frameRate, map = {A:0,B:6,C:2,D:3,E:9,F:10,G:6,H:8,X:0}; // Rhubarb → Lhugueny idx
txt.split("\n").forEach(function(line){
  var p = line.split("\t"); if (p.length < 2) return;
  var f = Math.round(parseFloat(p[0]) * fps); if (f >= L.frameCount) return;
  tl.convertToKeyframes(f, f); L.frames[f].elements[0].firstFrame = map[p[1].trim()];
});
```
Then run **Lhugueny-Lip-Sync-Helper** to add the in-betweens.

Key API references: `fl.getDocumentDOM()`, `timeline.convertToKeyframes`, `frame.elements[0].firstFrame`, `frame.setSoundEnvelopeLimits`, `frame.soundSync = "stream"`, `doc.xmlPanel(uri)` for dialogs. AnJsflScript's `types/` folder has TypeScript definitions for the whole JSFL API, which help with editor autocomplete.


---

## 6. Rendering Animate rigs without Animate (full story videos)

The repo can render `.fla` character rigs in this Linux box, frame by frame, synced to a recorded voiceover. Tools: `samples/fla-rigs/` (rig driver on xfl2svg, with tweens, lip-sync overrides, blinks and bitmaps) and `samples/khichdi-full/` (a complete 13-minute story). The rules below come from user review of earlier cuts. Treat them as requirements.

### 6.1 Who speaks when: align by voice, not by word count
- Splitting a scene's time by word count drifts by 4–5 s. The wrong character then lip-syncs and the camera sits on the listener ("bol koi raha, focus kisi aur pe").
- `align_full.py`: split the voiceover at pauses (≥ 0.15 s), compute MFCC + delta frames, and fit one GMM per speaker. Assign the chunks to the script's turns with dynamic programming: turns in order, boundaries only in pauses, cost = −log-likelihood under the turn speaker's model plus a weak duration prior. Iterate until stable, which takes about 3 rounds. It reports per-turn confidence; with distinct TTS voices nearly every turn scores 1.00.
- Feed the turns to the lip-sync (`TURNS[role] = [[t0, t1], …]`) and to the talking pose. Only the speaker uses the talk pose, from 0.15 s before the line to 0.25 s after it.

### 6.2 Camera follows the speaker
- Build the shot list **from the turns**, not by hand-timed cuts. Each turn owns `[t0 − 0.12 s, next t0 − 0.12 s)`.
- A dialogue turn gets framings of its speaker, cycled every ~5 s on long lines: `ms` → `two` (speaker + listener) → `mcu` → `cu`.
- A narration turn gets *beats*: weighted cutaways to sets that illustrate the sentence (exterior, interior, the object, another character).
- Inserts during dialogue are picture-in-picture (round inset in an upper corner). The side is chosen automatically, away from any face, over the whole camera move.

### 6.3 No cut faces: the camera solver
- Measure a **head box** per pose from the rig render: the top 17 % of a standing figure, keeping only the column run under the topmost pixel. Set it by hand when a prop rises above the head (e.g. a tall chair back: `HEAD_PX`).
- Framing by head heights, measured on the 49-clip reference pack (`samples/reference-analysis/`): `cu` view = 1.65 heads (head 0.61 of the frame height), `mcu` 2.5 (0.40), `ms` 3.5 (0.29), two-shot 5 heads (0.20). Singles are **centred** (head-centre x 0.47–0.55, look room only 3 % toward the facing side). Measure seated poses whose library symbol is drawn smaller (`POSE_ADJ`) with the head band divided by that factor, or the head box swallows the shoulders and the shot comes out wide.
- For any head that is partly inside, shift sideways to include or exclude it, whichever is the smaller move that keeps the focus heads in; otherwise widen 8 %.
- Accept a push-in or pan only if all 13 samples along the move are clean. Edges interpolate linearly, so a head inside both end frames stays inside throughout.
- Run `render_full.py --check` before rendering. It must report `0 with a cut head; 0 where the speaker is not in frame`.
- **Framing faults beyond cut heads** (checked on every non-wide shot, extras included):
  - *edge sliver*: a figure with under 40 % of its body in frame and under 8 % of the frame width visible (a strip of sari, a lone hand) → shift until it is fully in or fully out;
  - *headless body*: a body in frame whose head is above the top edge → reframe;
  - *headroom*: the top of the framed head sits within 8 % (`cu`), 13 % (`mcu`), 15 % (`ms`) of the frame height from the top. Move the frame down; when the bottom of the painting is reached, go tighter instead. Someone sitting on the floor among standing people often cannot be framed this way (going tighter cuts the standing bodies at the neck). Then make the shot that person's clean close-up, or the two-shot with the listener (`fix_low_single`); `--check` prints `HEADROOM` for any single left with the head low.
  - If no clean framing exists, keep only the heads whole. Never fall back to widening a single into a full-plate wide.
- **No jump cuts.** Two consecutive shots of one set must differ by ≥ 25 % in size or ≥ 15 % of the frame in position. Otherwise re-solve the later one at another size (`ms → mcu/cu`, `mcu → cu/ms`, `two → mcu/ms`). `--check` reports `JUMP` and `LOOSE` lines; both must be 0.
- **Camera grammar from the reference** (`samples/reference-analysis/style_and_camera_rules.md`):
  - dialogue singles (`cu`/`mcu`/`ms`) are **locked off**: no push, creep or drift;
  - wides and two-shots move at **one constant rate, no easing** (`cfg.EASE = lin`): wides push in 0.7–1.8 %/s, two-shots push in or pull out (0.5–1.4 %/s); no move faster than 4 %/s (`MAX_ZOOM`) unless a shot is flagged `fast` for a real dramatic beat;
  - **dip to black at every change of place or time**: 14 frames down, exactly 1 black frame, 14 frames up (`dip()`); dips closer than 3 s become hard cuts; inside a place, hard cuts only, no dissolves or white flashes;
  - after a dip, open on a two-shot or wide that pushes in (`open_wide`), then cut to the singles;
  - one setup per speaker: two singles of the same speaker in a row are one longer shot (reference singles run 5–28 s); a long line alternates single ↔ two-shot.
- **No over-the-shoulder, foreground-listener, Dutch, overhead, low-angle, split-screen or orbiting shots**: none of the 37 reference sequences uses them. `make_ots` exists but `USE_OTS = False`. No shake, particles, wobble or zooms as filler.
- **Staging checks per shot** (`samples/reference-analysis/tools/scene_plan.py` writes them into `scene_plan.csv`; the reject column must say `pass`): seat support under every seated person, the speaker faces the addressee (the turn's listener, on or off screen), feet on the floor line, held objects on the hold pose, no moving single, no zoom above the cap, no cut head.
- **Review like a jury.** After each render, build a contact sheet of every shot (frames at 15 % and 85 % of each shot, labelled with time, set, type and focus) and read all of it before sending. Look for slivers, headless bodies, headroom, jump cuts, empty two-shots and objects crossing the end card. Take test stills at non-round times (e.g. 146.37 s): blinks run on a 40-frame cycle, so stills at whole seconds all land on the same blink phase and can show a character with shut eyes in every still. The make → review → revise loop is taken from mg-styles-15's `rubric.md`.

### 6.4 Variety and sets
- Define sets as background plus blocking (position, floor line, height, facing, tint) and reuse them across scenes. Mirror rigs to make characters face each other; `native` records which way each rig faces.
- **One scale per character, set by the plate's perspective.** Find the horizon line `hz` of each background (where the floor lines meet). A character with feet at depth `y` is `ROLE_H[role] × (y − hz) / 0.92` tall, and every pose is scaled from that role's standing height, so the same person never changes size between shots. Characters should look *normal and small* against the room (doors, beds and stalls give the scale): a woman standing at a door is about door height × 0.85. Never enlarge a character just to fill a shot; the camera zooms instead.
- **Use the original painting. No colour casts.** Don't grade backgrounds (no white/cool "winter" wash, no warm flashback tint, no darkening): users read it as a dirty white layer. Winter is shown *inside* the painting: world-space fog bands that drift slowly (thicker near the ground, a few soft wisps), cloud sprites moving across the sky, chimney smoke, breath. Night is the plate's own night painting; only the actors get a soft tint (0.80, 0.82, 0.95), or faces turn grey.
- Props come from the rigs' own bitmaps where possible: Animate `bin/*.dat` decodes to PNG. The mud chulha and firewood in the Meera rig are reused as a free-standing burning chulha (glowing mouth, logs, two flame layers, kadhai on top, steam). Painted props (plates, katori, masala bowl, dibbi, kadhai, money) live in `props2.py`.

### 6.5 Show what the voice says (staging rules from review)
- **Anchor shots to phrases, not seconds.** Each beat has `at='a phrase of the line'`. The phrase's word position is mapped onto the voiced chunks of the turn (from the silence map), so the cut lands on the word. When the line names a thing ("ye meri khaas cheez", "masala", "dibbi", "kambal"), the shot changes *on that word*: start on the speaker's face, then zoom out (`move='to:ms'`) to reveal her holding it, or cut to a full-screen insert.
- **Full-screen inserts never crop the object.** Fit the prop inside 80 % of the frame on a plain painted backdrop (the secret dibbi on light green), with a soft shadow and a slow push. Never put the insert over a character's face.
- **Zoom to the thing that matters.** A house in the story gets a wide plate and a slow push-in to the door where the characters stand; "meera ke kamre mein ek purana kambal" frames Meera beside the kambal and pushes in on the kambal.
- **Face the person you talk to.** For every line, set the speaker's facing toward the addressee (mirror the rig), including handing something over ("namak de diya" → saas faces Meera).
- **Pose = what the scene says, and only poses the rig really has.** Before staging, sheet every rig (stage poses *and* library symbols that nest a face) and note which ones have a floor sit, a seat (chair/bench) sit, a walk, a work loop, an arm-out talk pose. Then stage with real poses only:
  - floor sit (cross-legged) where the rig has one (the women's rigs here);
  - a chair/bench sit with the chair hidden (`'Symbol 41#nochair'`: a pose name with `#tag` renders without the library items in `HIDE[tag]`) on a cane mudha or the edge of a charpai, feet on the floor, the thali on a low chowki in front;
  - no sitting pose at all → the character stands (serving the food, holding the pot). Never fake a sit by cutting a standing figure and pasting a lap under it: it reads as a separate body.
  - Sleeping: lying under a razai (stand pose rotated 90°, head on the pillow, eyes closed, quilt breathing, slow "z z").
- **Some library symbols are drawn at another size.** Check each new pose against the standing pose by the eye span (open-vs-closed blink difference) and put the ratio in `POSE_ADJ`; a seated man drawn at 0.66× looked like a child next to his son.
- **Held objects rest on the open palm.** A character holding something (dibbi, pot, plate, katori) switches to the rig's arm-out talk pose frozen on the frame where the arm is furthest out (scan the frames for the widest arm extension) and keeps that pose for the whole shot, talking or not (mouth and blinks still animate). The rest point is measured from the rendered state (`palm_grip`): along the hand's top outline, find the thumb (the highest point 2–7.5 % of the figure height in from the fingertips); the palm's top line is the lowest point between the fingertips and the thumb. The object is centred over the middle of the palm (in line with the thumb, not at the fingertips: at the fingertips half a bowl hangs in the air) and its bottom sits on the palm's top line (0.4 % of the figure height into it). It is drawn on a layer **above** the hand, never with fingers drawn over it (a dibbi between overlaid fingers reads as stuck inside the hand): fingertips show on one side, the wrist on the other. One palm carries a bowl up to ~13 % of the figure height, a plate ~17 %. Prop images must end at the object's bottom (trim empty rows) so it rests without a gap, and a bowl's body hangs from the rim ellipse's middle line (a body starting below it shows a straight seam and a gap at the rim's ends).
- **A talking arm never reaches another person.** The talk pose's arm reach (measure it from the rendered frames: the pose metadata's body box is not the full sprite) plus 0.2 × the neighbour's height must fit between the speaker and the next person on the side they face, at the same depth. Check every talk shot (`staging_check.py`), and respace the set (a pot or empty chair can fill the gap) or frame the speaker alone. A speaker answering someone faces that person.
- **Objects that are put down go on a surface:** a masala bowl on the floor beside the cook, a kadhai on the chulha painted in the plate (fire drawn into its fire holes), a thali on a chowki.
- **Acting effects:** worry = inner brows lifted (warp of the brow band above the eye box) plus tears; cold = body shiver (11 Hz jitter of a few pixels plus a small rotation); illness = a coughing fit: a soft inhale then three coughs, each a sharp glottal "kh" (noise through throat formants ≈ 520/1150/2450 Hz, 4 ms attack), a rough voiced "ahh" with falling pitch, and an airy tail, plus a little room reverb. A short low noise burst alone sounds like knocking. The body bends forward a little on each cough; **no camera shake on a cough** (keep shakes for shock lines only).
- **New roles get new characters.** A doctor (or any new speaker) is a rig not used anywhere else in the story, never a recolour of a cast member.
- **Meals at a dining table:** nobody eats standing. `dining()` builds the set: everyone sits on a wooden chair behind a long table whose tablecloth reaches the floor, with their plate in front of them and the pot on the table. The seated figure is the rig's own standing pose dropped by 22 % of its height (`tablesit`, hips at seat height); the table top and the drape hide everything below the chest, so no leg pose is needed. Pass the plates in seat order so a plan can empty one by index.
- **Crowds and places that are named:** a fair is stalls *plus* 8–12 villagers taken from other FLA rigs (not flat PNG sprites), each a full actor with blinks, a real pose and feet on the ground, plates and katoris on their palms; a slow pan left → right across the full plate. Villagers are flagged `crowd` so the camera solver frames the cast, not them. Fields get villagers on the paths and the grass (standing, digging, walking a path, cycling past), never standing on the crops and never sitting. Extras walk on and off with paths (the rig's walk pose while moving).
- **Objects sit on surfaces.** A pot "on the thela" stands on the counter: draw the character behind the cart, then a crop of the cart from the plate itself as a foreground occluder, then the pot and stacked bowls on the counter. Customers walk in, take a bowl, eat and the money flies to the seller.
- Run `--check` and look at one still per set before rendering; most fixes are blocking (position, depth, facing), not code.

### 6.6 Pipeline and costs
1. `fla_extract.py` the rigs, then `align_full.py script.md vo16k.wav` → `turns_full.json`.
2. `render_full.py --plan` (shot list) and `--check` (framing audit).
3. `--at=t1,t2,…` renders test stills; one per set/framing is a good review pass.
4. Full render: rig states (pose, frame, mouth, eyes) render in 4 parallel headless-Chromium workers and are cached. A 13-minute story needs ~15k states. Frames are then composited in 4 parallel chunks and concatenated with the voiceover.
