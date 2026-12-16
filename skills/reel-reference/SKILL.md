---
name: reel-reference
description: Build a reel style from a reference reel the user wants to match ("make my reel look like this"). Takes a link (anything yt-dlp downloads) or a file the user saved, measures cut cadence, shot looks, motion, frame colors, loudness, music bed, words per minute and pauses, samples frames into a reference sheet, then maps what it measured and what it reads on the frames (caption position, case, highlight, font class, title treatment, plates, B-roll share) onto a named style. Shows the reference beside the user's footage for approval, then confirms the style and can make it the default. Use when the user shares a reel, Short or TikTok and says "match this", "copy this look", "make it feel like this", or gives a reference link in the brief.
---

# Reel reference

> Optional stage. `/reel-kit:talking-head` runs it when the brief's Reference answer is a link or file. It also runs alone, inside or outside a video folder.

`K=${CLAUDE_PLUGIN_ROOT}/skills/reel-kit/bin/reelkit`. `$STATE` is the active state folder (`$K state` prints it).

| Reads | Writes |
|---|---|
| a URL or a video file | `work/reference/<ref>/` (`reference.json`, `frames/`, the download and captions, `sheet-<n>.html`), `review/reference-<ref>-<n>.png`, `review/reference-<ref>-compare.png`, `$STATE/styles/<name>/style.json` |

Outside a video folder everything goes in `--out` (default `./reference-<ref>/`), sheets included.

**This sets the style around the graphics** (captions, title, pace, colors). When what the user likes is the motion graphics themselves ("I want graphics like these"), run `/reel-kit:reel-motion-library` too: it redraws them and builds a set to use in every reel. Its step 2 uses the measurement from step 1 here, so don't measure twice.

**The rule: take the style, never the footage, logos or fonts.** Nothing from the reference is copied into the reel. Colors become theme tokens, fonts become the closest bundled OFL font, layout becomes numbers.

## 1. Measure

```sh
$K reference "<url or file>" --name <ref>
```

- A link downloads with yt-dlp (1080p or less) plus the platform captions when there are any. Needs `yt-dlp` (`$K doctor`, optional items).
- When the site blocks the download (a sign-in, bot check, private post), the command says why. Retry once with `--cookies-from-browser chrome` (or safari, firefox) on the user's own machine. If that fails too (common on Instagram, TikTok, Threads, Facebook, X and LinkedIn), work down the ladder in `${CLAUDE_PLUGIN_ROOT}/skills/reel-reference/references/fetch-fallbacks.md`: Open Graph video, a no-key mirror for X, the user's logged-in browser, paid APIs only with a key set and the user's yes, Wayback, and last, the user saves the file. Passing: a local video file you then measure with `$K reference <file> --name <ref>`.
- Transcript: platform or sidecar captions first (`.vtt`/`.srt` next to a local file), else Whisper. Without either, speech measures are skipped and the command says so.
- Passing: the JSON shows `frames` > 0 and one `sheets` entry per 18 frames. Frames are one after every cut plus 2 per second, at most 120.

`reference.json` holds:

| Group | Keys | How |
|---|---|---|
| `video` | `cuts`, `cuts_per_min`, `shot_median`, `shot_shortest`, `shot_longest`, `cut_times` | ffmpeg scene score >= 0.3 at 10 fps |
| `video` | `same_look_cuts`, `new_look_cuts` | YUV mean of the shots either side of a cut. Same look: a jump cut or a punch-in (ffmpeg can't tell them apart; look at the frames). New look: B-roll, a plate, another camera |
| `video` | `main_look_share`, `other_look_share` | time in the most common look (rough A-roll share) and the rest (rough B-roll plus plates share) |
| `video` | `motion`, `motion_median` | median frame-to-frame change: calm < 2, moderate < 6, busy above |
| `speech` | `wpm`, `pause_median`, `pauses_per_min`, `pause_longest`, `hook_first_3s` | from the transcript; caption timing is per cue, so pauses are rough with captions |
| `audio` | `lufs`, `true_peak`, `music_bed` | ebur128; music bed is "likely" when the pauses between words stay above -45 dBFS |
| `frames[]` | `t`, `cut`, `shot`, `main_look`, `motion`, `sat`, `palette` (5 hex), `said` | per sampled frame |

Not measured: SFX (ask the user, or listen), and anything on the frames below.

## 2. Read the sheet

Read every `review/reference-<ref>-<n>.png`. Write down, with the frame times that show it:

| Look at | Record as |
|---|---|
| Captions | position (lower, middle, upper, over-face, or a y in px on 1080x1920), words per group, case (upper, as-spoken), highlight color of the spoken word, frame (box, stroke, none), font class (heavy sans, condensed, rounded, serif, mono) |
| Title | none, pinned all reel, or intro only; where; size against the frame; case |
| Plates | cards, lists, counters, screenshots, full-screen text; how often (count the new-look cuts that are graphics) |
| B-roll | the new-look shots that are footage, not graphics; share of time |
| Punch-ins | same-look cuts where the face gets bigger |
| Colors | graphic colors from `palette` on frames with plates or captions; skip skin, walls and sky |

### The visual timeline (required)

The numbers above say how often it cuts; the timeline says **how the video is built**: what fills the frame and what sits over it, shot by shot, in order. A style without it can't be matched (a storyboard falls back to full-screen B-roll the reference may never use).

`$K reference` writes `timeline.json` next to `reference.json`: one row per shot with its times, its words (`said`) and the frame times on the sheet (`frames`). Look at every frame of each row and fill it in:

| Field | Values | Read it as |
|---|---|---|
| `base.kind` | `aroll`, `punch_in`, `broll_full`, `photo_kb` (a still with a slow push), `split` (graphic on one half, speaker on the other), `cutout` (the speaker's head breaks out of a frame), `plate_full`, `title_full`, `screen_full` | what fills the frame when nothing is on top |
| `base.content` | plain words | "speaker, closer (jump cut)", "white canvas top, speaker bottom" |
| `layers[]` | `kind`: `broll_window` (footage in a card), `image_window`, `screenshot_window`, `meme_window`, `motion_plate`, `diagram`, `title`, `text`, `sticker`, `lower_third`, `cta` | anything over the base, each with its own `s` and `e` (windows pop in mid-shot, so a layer can be shorter than its row) |
| `layers[].placement` | `full`, `top`, `top_left`, `top_right`, `center`, `lower`, `left`, `right` | where it sits on the 1080x1920 frame |
| `layers[].in`, `out` | `cut`, `pop`, `slide`, `whoosh`, `fade`, `zoom`, `type`, `draw`, `none` | how it arrives and leaves |
| `layers[].content` | plain words | what it shows and why it is there ("meme on the punchline word", "credit for the tool's author") |
| `captions` | `lower`, `middle`, `upper`, `over-face`, `none` | |
| `notes` | plain words | the job of the beat (cold open, breath, explainer, result, CTA) |

Split a row when the base changes without a cut. Then save it to the style (after `style new`, step 3):

```sh
$K reference --flow <ref> --style <name>      # outside a video folder add --out <the reference folder>
```

It refuses a row with an empty or unknown kind, then writes `$STATE/styles/<name>/flow.json` (the rows plus the mix: share of time per base kind and per layer kind at its placement, and the opening sequence) and `style.json` → `flow`. Then write `$STATE/styles/<name>/flow.md` in plain words:

- **The rule of the look**, in 2 to 4 sentences (for example: "the speaker never leaves the screen; every picture is a window over the top third, on its word, for about 1 s").
- **The flow**, numbered, one line per beat with its times: what is on screen, where, how it enters, and the job of the beat.
- **The mix** as a table (from `flow.json`), including the kinds that are **0%** (no full-screen B-roll is a rule, not a gap).
- **To apply it to a new reel**: 3 to 5 rules the storyboard follows.

Passing: `--flow` prints the mix with no refusal, and `flow.md` has all four parts.

## 3. Map onto a style

`<ref>` in steps 1 and 2 is only a working name for the measurement files (a short slug of the creator's handle, or `ref`). The style's name is the user's choice.

**Ask the name first.** Before `style new`, ask with AskUserQuestion what to save the style as. Recommend 2 or 3 short names from what you saw (the look, not the creator's name, for example `whiteboard-explainer` or `mid-captions-fast`), first one marked (Recommended); the user can type their own. Use their answer as `<name>` from here on. If a style with that name exists, say so and ask again.

```sh
$K style new <name>
```

Then edit `$STATE/styles/<name>/style.json`:

| Measured or read | Style key |
|---|---|
| caption style | `captions.style`: `word-pop` (2 to 3 words, box), `one-word` (1 word, stroke), `line` (a phrase, 1 or 2 lines), `karaoke` (phrase stays, word lights up), `none` |
| caption group size, case, highlight | `captions.max_words`, `captions.case` (`upper` or `as-spoken`), `captions.highlight` (hex) |
| caption position | `layout.captions.position` (`lower`, `middle`, `upper`, `over-face`, `custom` with `layout.captions.y`) |
| title | `title_style` (`pinned`, `intro`, `none`) and `layout.title.slot` (`auto`, `top`, `bottom`, `chest`) |
| plates | `motion`: `full` when plates appear, `talking-head` when none |
| B-roll | `broll`: `always` when `other_look_share` >= 0.2 and the sheet shows footage, `none` when < 0.05, else `offer` |
| pacing | `pacing`: `{"cut_every": <shot_median>, "broll_share": <other_look_share>, "wpm": <wpm>}`. The storyboard aims for it |
| SFX | `sfx_level`: `none` (no sounds on cuts), `subtle`, `standard`, `punchy` (a hit on most cuts). Ask the user when you can't hear it |
| music | `music`: keep `false` and tell the user the reference has a bed when `music_bed` is likely; they pick a licensed track |
| colors and fonts | a theme (below), named in `theme` |
| the link | `reference`: the URL or file |

**Theme.** Copy `${CLAUDE_PLUGIN_ROOT}/skills/talking-head/themes/clean.json` to `$STATE/themes/<name>.json` and change only `name`, `colors` (`accent` = the caption highlight or main graphic color; `paper` and `ink` from the cards), `caption_case` and `layout`. Fonts: pick the closest bundled OFL font by class and keep the file paths as they are.

| Font class seen | Bundled font |
|---|---|
| heavy or geometric sans (most reels) | Montserrat (Display, weight 800 to 900) |
| neutral or condensed sans | Inter (Body) |
| mono or code | Roboto Mono (Mono) |

When none is close (a serif, a script, a rounded face), say which class it is and offer an OFL font of that class from Google Fonts that the user adds through `/reel-kit:reel-design-system`. Never use the reference's own font file.

Passing: `$K style show <name>` prints the keys you set, and `$K themepreview <name>` writes a PNG without errors.

## 4. Review

In a video folder:

```sh
$K reference --compare <ref>
```

`review/reference-<ref>-compare.png` puts reference frames above the user's footage at the hook, then at each sixth of the length. Also show `$K themepreview <name>` and, with `reel.json` → `style` set to `<name>`, `$K captions --preview` (the caption style on their own frames).

Outside a video folder, show the theme preview and the first reference sheet.

Show the user, in one message: the sheet(s), the comparison, `flow.md` (the rule of the look and the flow), and a short table of what you took (key, value, the measure or frame it came from). Then ask with AskUserQuestion. Say first, in plain words, what a style is: a saved set of choices (captions, title, B-roll, pace, colors) that a reel uses instead of asking the brief questions. Then say that this one is a draft, and nothing uses it until they pick it. The options:

| Label | Description (say it this plainly) |
|---|---|
| Save it | Keep `<name>` so a reel can use it. Nothing changes in your current reels or your default. |
| Save and use for every reel | Keep it and make it the default, so new reels start with this look and skip the brief. |
| Change something first | Tell me what is off (captions, title, colors, pace, sound) and I'll redo that part. |
| Throw it away | Delete the draft style and its theme. Your other styles stay as they are. |

## 5. Confirm

On approval:

```sh
$K style confirm <name>
$K style default <name>        # only for "Save and use for every reel"
```

In a reel, set `reel.json` → `style` to `<name>`. Then go back to the flow.
