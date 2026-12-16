---
name: reel-motion-library
description: Give the user a motion graphics library of their own and use it in every reel. Uses a library they already have, or makes one with them from a video whose graphics they like. Copies 3 or 4 of its graphics frame for frame onto a review page beside the original, turns them into the user's own style (or keeps an exact look if they ask), offers 30 font pairings plus colors and backgrounds to pick from, then builds 50 graphics in that style (data, diagrams, product UI, demos, devices, illustrations, type, lists) with 5 subagents in parallel, and saves them under the style's name with the phrases each one is for. Use when the user says "I want motion graphics like this video", "recreate these graphics", "I like how this video looks", "make my own motion graphics library", "use my motion graphics", "build 50 graphics in my style", or wants to change, add to or switch libraries.
---

# Motion graphics library

> Optional stage. `/reel-kit:talking-head` offers it once. It also runs alone, anywhere.

`K=${CLAUDE_PLUGIN_ROOT}/skills/reel-kit/bin/reelkit`. `$STATE` is the active state folder (`$K state` prints it). `$REF=${CLAUDE_PLUGIN_ROOT}/skills/reel-motion-library/references`.

A library is a folder of code-drawn graphics in one style: `$STATE/motion/<name>/`. Each graphic takes a reel's own words and numbers, lands on the spoken word, and knows which lines it is for. When a library is in use, the storyboard picks from it before the ready-made set.

| Reads | Writes |
|---|---|
| a video the user likes, or their own graphics | `$STATE/motion/<name>/` (`library.json`, `base.js`, `graphics/`, `plan.json`, `review/`), `$STATE/themes/<theme>.json` and its fonts |

**Two rules for the whole run**
- **Take the style, never the material.** The graphics are redrawn in code. Never copy the reference's footage, logos, names, words or font files. The side by side with the original stays on the user's computer.
- **The user approves four times:** the copies (step 3), the fonts and colors (step 4), the style (step 5), the 50 (step 7). Don't start a step before the one above it is approved. "Just do all of it" is approval for everything after it.

## 0. Which library

Run `$K state` and read `motion_libraries`.

| What you find | Do |
|---|---|
| The user named a library or gave a folder | step 1 |
| The user gave or described a video they like | step 2 |
| A library with `"status": "draft"` | ask whether to go on with it. Its files say where it stopped: copies only (step 3), a theme set (step 5), a `plan.json` (step 6) |
| Saved libraries, and no request for a new one | ask which to use, then `$K motion use <name>` |
| None of these | ask the question below |

Ask with AskUserQuestion: "Where should your motion graphics come from?"

| Label | Description |
|---|---|
| Make my own set (Recommended) | Show me a video whose graphics you like. I copy a few, we change them into your style, then I build 50. |
| I already have my own | Tell me where the files are, and I'll use those. |
| Use the ready-made ones | 30 graphics that come with the kit, in your fonts and colors. Nothing to set up. |

For "ready-made": `$K motion use builtin`, and stop here.

## 1. The user's own library

| What they have | Do |
|---|---|
| A folder with `library.json` and `graphics/` | copy it to `$STATE/motion/<its name>/` unless it's there already. If that name is taken, ask for another |
| Graphics in another form (HTML, SVG, Lottie, Remotion, After Effects exports, video clips) | `$K motion new <name>`, then redraw each one as a graphic (`$REF/graphic-format.md`). Video exports are references: measure them as in step 2. Keep their design exactly; it's their own |
| One picture or a style guide | treat it as the reference for step 2, with no timing to copy |

A library is code that runs in the user's browser. Read the `.js` files of one that came from somebody else before you run anything, and say so if a file does more than draw.

Then `$K motion check --library <name>`. Passing: `failed` is empty. Show the page (step 7), then step 8.

## 2. Find 3 or 4 graphics in the reference

Outside a video folder, work in a new folder for this job.

```sh
$K reference "<link or file>" --name <ref>
```

When a site blocks the download, reel-reference step 1 has the fallbacks. Read every reference sheet and list the moments where something is drawn to stress what the speaker says: text, charts, cards, devices, arrows, diagrams. Skip plain B-roll and the captions.

Pick 3 or 4 that differ in what they do (for example one type, one data, one interface, one diagram), each on screen for at least 1 s and not hidden by another layer. If the user named one, it's in. If the video has fewer than 3, copy what there is and say so.

Make a draft library and take each graphic apart:

```sh
$K motion new <working name>
$K motion frames "<the downloaded file>" --from 12.4 --to 15.1 --n 18 --out work/reference/<graphic>
```

`--from` is the first frame where it starts to appear, `--to` the last before it's gone. Add `--crop w:h:x:y` when the video isn't 9:16. The sheet shows every frame with its time, and the 1080x1920 frames beside it are for measuring.

Write down for each one, from the frames and not from memory:

| What | How |
|---|---|
| Layout | x, y, width, height, corner radius, stroke width, spacing, in px on 1080x1920 |
| Color | read the pixel, for example `ffmpeg -i f08.png -vf "crop=1:1:540:700,format=rgb24" -f rawvideo - \| xxd`. Take a flat area, not an edge |
| Type | letter height, weight, case, letter spacing, class of font |
| Motion | when each part starts and lands, from where, whether it overshoots, what moves together, how it leaves |
| Surface | shadows, grain, gradients, blur, the background and whether it moves |

Passing: for every graphic you can say when each part starts and lands, to 0.1 s.

## 3. Copy them exactly, and show them

**Start with an exact copy, even when the user wants their own style.** It proves the kit can draw what they liked, and it's what they'll change.

1. Put the reference's colors in a theme made for this draft: copy `${CLAUDE_PLUGIN_ROOT}/skills/talking-head/themes/clean.json` to `$STATE/themes/<working name>.json` and change `name` and `colors`. Set it as `theme` in the draft's `library.json`.
2. Fonts: the closest free one by class (`$REF/font-pairings.json` has 30 pairings; `get_fonts.py` in step 4 fetches them). If the user wants the exact font and owns it, ask for the file. Never take it from the video or a site.
3. Write what the graphics share (background, panel, entrance, exit, shadow) in `base.js`, then each graphic as `graphics/<id>.js` and `.json`. Format, helpers and traps: `$REF/graphic-format.md`. Put the `source` that `motion frames` printed in the JSON, and `timing` with the beats you measured. Use example words of your own, as long as the original's.
4. Compare, and fix until it matches:

```sh
$K motion compare <id> --library <working name>      # reference, copy and difference at 6 times
$K motion check --library <working name>
```

Passing on the difference row: the shapes are black at every time, and what's left is thin edges, the words, and the video behind. Positions within 4 px, times within 0.05 s. Say plainly what can't match (a font you don't have, 3D or filmed material).

5. Show the page:

```sh
$K motion page --library <working name>              # <library>/review/graphics/index.html
```

Look at `page.png` first. Open `index.html` for the user (`$K reveal`): each copy plays beside the original.

When you have a tool that publishes a page as an artifact, also offer them a private link. Build that one with `--no-reference --out <folder>`, so the original's footage never leaves the computer, and publish the files in that folder.

Ask with AskUserQuestion: "Are these close enough to the video you liked?"

| Label | Description |
|---|---|
| Yes, now make them my own | Next you pick fonts, colors and backgrounds, so it stops looking like their video. (Recommended) |
| Yes, keep this exact look | I skip the fonts and colors and build the 50 like this. |
| Not yet | Tell me what's off and I'll fix it. |

"Keep this exact look" skips step 4. Say once that it will look like that creator's work, and carry on.

**Their own style starts here.** Before fonts, ask what they'd change about the graphics: shapes, how things move, how busy it is. Change the same 3 or 4 and show the page again. After 2 rounds on the same point, show 2 or 3 versions side by side instead of guessing again.

## 4. Fonts, colors, backgrounds

Write `options.json` in the job folder:

- `palettes`: 4 to 6, each with all of `paper`, `ink`, `accent`, `line`, `muted`, `dark`, `shadow` (more colors, like `accent2`, are fine). Include one near the reference, one light, one dark, and the user's brand colors when the profile has them.
- `backgrounds`: names `LIB.bg` in `base.js` can draw. `solid`, `dark`, `dots` and `grid` are there. Add 2 to 4 that suit this style (paper grain, a slow gradient, big shapes, lines), drawn from `t` alone.

Then fetch the 30 font pairings (about 18 MB, free fonts with their licenses, from Google Fonts) and build the page:

```sh
python3 ${CLAUDE_PLUGIN_ROOT}/skills/reel-motion-library/scripts/get_fonts.py $REF/font-pairings.json --out fonts --options options.json
$K motion page --library <working name> --looks options.json
```

The 30 are sans serifs and stylized display fonts, no plain serifs. To swap some for this user, copy the JSON and edit it. Every font needs an open license.

Passing: `fonts` is 30, or the command names the ones it couldn't fetch. In `page.png`, no pairing breaks the layout. A wide font that pushes a number off its card means the graphic needs `w` on that text.

The user presses **Use this** on a font pairing, a palette and a background, then **Copy my pick**, and pastes a line like `look: fonts=anton-barlow palette=ink-lime background=grid`. If nothing fits, ask what is wrong (too loud, too plain, wrong mood), make new ones in that direction and show the page again. Mixing is fine: "the fonts from one, the colors from another".

```sh
$K themeexplore options.json --pick "<the line>" --name <theme name>
```

Passing: every `contrast` row has `"pass": true`. If one fails, change that color a little and tell the user.

## 5. Show the style

Set `theme`, `fonts` (the pairing's name) and `background` in the draft's `library.json`. Redraw the 3 or 4 graphics where the new fonts or colors call for it, and add 2 new ones of kinds the reference didn't have. That shows whether the style holds up beyond the copies.

```sh
$K motion check --library <working name>
$K motion page --library <working name> --no-reference --title "Your style"
```

Add `--still <their clip> --at 3` to see them over the user's own video.

Ask "Is this your style?" with: **Yes, build the 50** / **Change something** / **Show me different ones**. For "different ones", make 3 or 4 new versions that differ in shape and movement, not in color alone. Follow what they say and go round again until it's a yes.

**Make these the model.** The subagents copy what they see here, so corner sizes, entrances and text sizes match across all of them, and every `.json` is finished: real `listen_for` phrases, its own `use_when` and `not_when`.

Passing: the user said yes to this page. The look is now fixed, and `base.js` holds everything shared. Nobody edits `base.js` in step 6.

## 6. Build the 50

**The plan.** Copy `$REF/fifty.json` to `<library>/plan.json`. It has 50 graphics in 5 sets of 10: data; diagrams; product UI; devices and illustrations; type and lists. Change it for this user: read their last reels in `$STATE/projects.jsonl` and what they talk about, and swap up to 15 ideas for ones they'd use more. Keep 5 sets of 10. The copied graphics stay as extras. If one covers an idea in the plan, replace that idea.

**In parallel.** With a subagent tool, start 5 subagents in one message, one set each. Give each one:

- the library folder, its 10 entries from `plan.json`, and the command `K`
- "Read `$REF/graphic-format.md`, then `base.js`, then the approved graphics `<ids>`. They are the style: same shapes, same entrances, same weight."
- "Write only `graphics/<id>.js` and `graphics/<id>.json` for your 10 ids. Don't touch `base.js`, other graphics, or anything outside the library."
- "Vary the layout and the movement between your 10. None may be another one with different words."
- "Run `$K motion check --library <name> --only <your ids>` and look at the sheet it names. Fix every error and every warning that isn't meant, and redo what doesn't read at a glance."
- "Report: the ids that pass, the ones that don't and why. No code."

Without subagents, make them yourself, one set at a time, and show the page after each set.

**Then check all of them yourself:**

```sh
$K motion check --library <name>
```

Passing: `passed` equals `graphics`, `failed` and `missing` are empty. Look at the whole sheet: fix any that look like another kit made them, look the same as a neighbor, or can't be understood with the sound off. Send a set that needs more than 2 fixes back to its subagent.

## 7. Show the 50

```sh
$K motion page --library <name> --no-reference
```

The user unticks what they don't want, writes changes under the rest, and pastes `graphics: keep all` or `graphics: keep a, b; drop c; change d: bigger number`. Make the changes and show only those with `--only`. Move a dropped graphic's two files to `<library>/dropped/` and take it out of `plan.json`; never delete it. Make a new one for each drop, so the library stays at 50, unless the user says it's enough.

## 8. Name it, save it, use it

**Ask for the name.** Suggest 2 or 3 made from the style and the font pairing, in plain words (`paper-cut-syne-inter`, `neon-grid-anton-barlow`). Don't name it after the reference's creator.

```sh
$K motion save <working name> --name <name> --theme <theme> --fonts "<Display> + <Body>" --background <background>
$K motion use <name>                # --style <style> for one saved style only
$K motion list                      # passing: shows this library's graphics
```

`use` sets the library and its theme on the default style, or on the profile when there is none. Reels already started keep what they have. For one reel, set `"motion_library": "<name>"` in its `reel.json`.

Say in one or two lines: the name, how many graphics, and that new reels pick from it by what the user says.

## How a reel picks from it

reel-storyboard runs `$K motion list` and matches each line against `use_when` and `listen_for`, then checks `not_when`. So matching is only as good as those three fields: write phrases people say out loud ("it went from ten to fifty"), not topics ("growth"). When a reel picked a wrong graphic, fix the fields of both graphics, not only the reel.

A library shows only its own graphics. To let the storyboard fall back to the 30 ready-made ones, set `"builtin": true` in `library.json`.

## Later

| The user wants | Do |
|---|---|
| more graphics | add entries to `plan.json`, then steps 6 and 7 with `--only` |
| other colors or fonts, same graphics | step 4 with this library, then `$K motion save <name> --name <name> --theme <new theme> --fonts "..."` |
| a second style | a new library from step 2. Each style preset can have its own (`motion use <name> --style <style>`) |
| the ready-made set back | `$K motion use builtin` |
| to give it to somebody | zip the library folder and its theme, with the font licenses. A style pack doesn't include it |
| to remove one | give them the exact command for the folder; never run it |
