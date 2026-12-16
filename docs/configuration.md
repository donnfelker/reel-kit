# Configuration

Every setting the kit reads, with its default. Defaults here come from the code (`skills/reel-kit/reelkit/*.py`), the bundled `clean` theme and `profile.example.json`.

## Where settings live

| File | Holds | Made by |
|---|---|---|
| `<workspace>/.reel-kit/profile.json` | who you are, where videos go, which stops ask, the default style | first run (Stage 0), `reelkit stops`, `reelkit style default` |
| `<workspace>/.reel-kit/styles/<name>/style.json` | the look and the brief answers for a kind of reel | the brief, `reelkit style new` |
| `<workspace>/.reel-kit/themes/<name>.json` | colors, fonts, layout | reel-design-system |
| `<workspace>/.reel-kit/thumbnails/<name>.json` | a cover layout from a reference image | reel-thumbnail |
| `<workspace>/.reel-kit/eq/<name>.txt` | your own voice EQ (one ffmpeg filter chain) | you |
| `<workspace>/.reel-kit/sfx/library.json` | sounds you added, their roles and trims | `reelkit sfxadd` |
| `<workspace>/.reel-kit/.env` | API keys (`NAME=value` lines) | you |
| `<video folder>/reel.json` | one reel's state, and overrides for that reel only | `reelkit new`, every stage |

The state folder (`$STATE` in the skills) is the nearest `.reel-kit/` above the video folder. Outside every workspace it is `$REEL_KIT_HOME` (default `~/.config/reel-kit`). `reelkit state` prints the one in use.

**Order, later wins:** bundled default, then the profile, then the style, then `reel.json`. A rule in `learnings.md` beats all of them (the skills follow it and say so).

## Profile (`profile.json`)

| Key | Default | What it does |
|---|---|---|
| `schema` | `2` | file version |
| `creator` | `"Your Name"` | your name or channel; the first run asks for it |
| `design_system` | `null` | `{"kind", "skill", "path", "theme"}`: where your look came from and the theme the code reads |
| `theme` | `"clean"` | the theme when `design_system.theme` is not set |
| `voice_skill` | `null` | a voice or ghostwriter skill loaded for the post copy |
| `writing_rules` | `{"no_dashes": false, "banned": [], "notes": ""}` | `reelkit lint` checks the copy against these |
| `videos_root` | the workspace folder (example file: `~/Videos/reels`) | where `reelkit new` makes video folders |
| `folder_name` | `"YYYYMMDD-slug"` | the video folder name pattern (fixed; kept for reference) |
| `platforms` | `["instagram"]` | used when the style sets none |
| `default_style` | `null` | the style a new reel uses; `null` means the brief runs and makes one |
| `stops` | `["acut", "storyboard", "render"]` | which stops ask you ([Stops](#stops)) |
| `checks` | `null` (full) | default check level ([Checks](#checks)) |
| `ai_review` | `false` | an advisory read of the frame grid and contact sheet at Stop 3; never blocks |
| `sfx_dir` | `null` | an extra SFX folder, searched first |
| `audio` | `{"provider": "local", "preset": "natural", "sfx_level": "standard", "music": false}` | audio defaults ([Audio](#audio)) |
| `hyperframes_version` | `"0.9.13"` | the HyperFrames CLI version `npx` runs |
| `defaults` | see below | older profiles kept choices here; the style wins |

`defaults` in the example file: `preset` `full`, `captions` `pills`, `caption_words` 3, `title_style` `ask`, `grade` `none`, `despeck` `offer-if-seen`, `hooks` `ask`. The code still reads `caption_words` (captions `max_words`), `title_style` (copied into a new style when it is `pinned`, `intro` or `none`) and `voice_eq` (profiles before 2.1; now `audio.preset`).

Any style key below also works in the profile, for profiles made before styles existed.

## Style (`styles/<name>/style.json`)

| Key | Default | Values |
|---|---|---|
| `confirmed` | `false` | `true` after the first approved reel; a confirmed style asks nothing before the A-cut |
| `theme` | `"clean"` | a theme in `$STATE/themes/` or the bundled `clean` |
| `platforms` | `["instagram"]` | `instagram`, `facebook`, `tiktok`, `youtube`, `stories` (see [Platforms](#platforms)) |
| `goal` | `null` | what reels in this style are for (teach, sell, story) |
| `audience` | `null` | who they are for |
| `cta` | `null` | the same call to action on every reel |
| `motion` | `"full"` | `full` (motion graphics) or `talking-head` (A-roll, title and captions only) |
| `motion_library` | `null` | your own motion graphics library: a name in the workspace's `motion/`, or a folder. `builtin` or `null` uses the 30 ready-made ones. `reelkit motion use <name>` sets it |
| `broll` | `"offer"` | `offer`, `none`, `always` |
| `hooks` | `"offer"` | `offer` or `none`; from a hooks recording, else cut from the body |
| `title_style` | `"pinned"` | `pinned`, `intro`, `none` |
| `captions` | `{"style": "word-pop"}` | a style name or a settings object ([Captions](#captions)) |
| `layout` | `{}` | same shape as the theme `layout` ([Layout](#layout)) |
| `sfx_level` | `"standard"` | `none`, `subtle`, `standard`, `punchy`, or dB under the voice |
| `sfx_roles` | `{}` | cue to sound name ([SFX](#sfx)) |
| `music` | `false` | a music file path, or `false` |
| `audio` | `{}` | `provider`, `preset` and the other [Audio](#audio) keys |
| `thumbnail` | `null` (same as `frame`) | `frame`, `reference:<name>`, `none` ([Thumbnail](#thumbnail)) |
| `reference` | `null` | the reference link the style was built from |
| `pacing` | `null` | `{"cut_every": s, "broll_share": 0..1, "wpm": n}` from reel-reference; the storyboard aims for it |
| `cut_cues` | `["let me restart", "let me start over", "let me try that again", "let me redo that", "scratch that"]` | spoken phrases that end a bad take; `reelkit paragraphs` drops a paragraph that ends with one and flags one that has it earlier. `[]` turns it off |
| `opener` | `null` | a saved template name the first plate must use, or `"any"` (some picture change is required); `null` makes the opener check advice only |
| `opener_within` | `3.0` | seconds: the opener is on screen by this time |
| `checks` | `null` (full) | `full`, `essential`, `off` |

Commands: `reelkit style list | show [name] | new <name> [--from <name>] | confirm <name> | default <name>`.

## Theme (`themes/<name>.json`)

The bundled `skills/talking-head/themes/clean.json` is the schema for every theme.

| Key | `clean` value | What it does |
|---|---|---|
| `fonts` | `Display` Montserrat 100 to 900, `Body` Inter 100 to 900, `Mono` Roboto Mono 100 to 700 | font families and files; compositions use only these three names |
| `display_weight` | `900` | weight of titles and display text |
| `caption_case` | `"uppercase"` | caption case when the caption style leaves `case` unset |
| `card` | not set (`lifted`) | how text cards sit on the picture: `lifted` (thin border, soft shadow), `flat`, `outline` (ink border) or `accent-line` (accent bar along the bottom) |
| `colors` | `paper #FFFFFF`, `ink #111111`, `accent #E63B2E`, `line #E2E2E2`, `muted #5C5C5C`, `dark #111111`, `shadow rgba(0,0,0,.35)` | the only colors compositions use (`var(--paper)` and so on) |
| `layout` | below | default positions |
| `captions` | not set | caption settings for this theme (optional) |

## Layout

`layout` in the theme, then the style's `layout`, then `reel.json` `layout`. Defaults from `clean`:

| Key | Default | Values |
|---|---|---|
| `captions.position` | `"lower"` | `lower` (16 px above the bottom hard line), `middle`, `upper`, `over-face`, `custom` |
| `captions.y` | `null` | a y in px; needed for `custom`, wins over the position |
| `captions.max_width` | `860` | px |
| `title.slot` | `"auto"` | `auto` (from `reelkit titlecheck`, else top), `top`, `bottom`, `chest` (y 1000 when no `title_y`) |
| `title.y` | `null` | a y in px; wins over the slot |
| `cards.zone` | `"lower"` | `lower`, `upper`, `center` |
| `column` | `[80, 940]` | the x range every element stays inside |

`reel.json` `caption_y`, `title_y` and `card_y` still work and win over the slots. Positions for each value: `skills/talking-head/references/layout.md`.

## Platforms

Safe zones are in `skills/reel-kit/platforms/<name>.json` as `[soft, hard]` px from each edge of 1080x1920. Several platforms use the largest zone on each edge. Past a hard line `validate` fails; the soft line is drawn on the sheet only.

| Profile (alias) | Top | Bottom | Right |
|---|---|---|---|
| `instagram-reels` (`instagram`, `reels`) | 220, 270 | 430, 670 | 65, 130 |
| `facebook-reels` (`facebook`) | 220, 270 | 430, 670 | 65, 130 |
| `instagram-stories` (`stories`) | 250, 250 | 250, 250 | 0, 0 |
| `tiktok` | 130, 160 | 480, 485 | 120, 140 |
| `youtube-shorts` (`youtube`, `shorts`) | 110, 110 | 420, 420 | 140, 140 |

Instagram Reels also has the grid crop: the middle 1080x1350, all the profile grid shows. Titles and cover text stay inside it.

## Captions

`captions` as a style name or an object. Order, later wins: per-style defaults, theme, profile, style, `reel.json`.

| Key | Default | Values |
|---|---|---|
| `style` | `"word-pop"` | `word-pop`, `one-word`, `line`, `karaoke`, `none` (`pills` and `oneword` still work) |
| `max_words` | word-pop 3, one-word 1, line 8, karaoke 6 | words per group; `caption_words` is the same setting |
| `max_lines` | word-pop 1, one-word 1, line 2, karaoke 2 | 1 or 2 |
| `frame` | word-pop `box`, one-word `stroke`, line `box`, karaoke `stroke` | `box` or `stroke` |
| `font` | word-pop `display`, one-word `body`, line `body`, karaoke `display` | `display`, `body`, `mono`, or a theme family |
| `size` | 62, 88, 54, 60 (same order) | px for one line before fitting |
| `case` | word-pop and karaoke: the theme's `caption_case`; one-word and line: `as-spoken` | `as-spoken`, `upper`, `lower` |
| `highlight` | the theme accent | a CSS color |
| `delivery` | `"both"` | `burned`, `srt`, `both` |
| `fillers` | `"shown"` | `shown` or `hidden` (drops um, uh, erm, hmm and similar) |

Groups break at `max_words`, at `. , ? !` and at a pause over 0.35 s. `reel.json` `word_fixes` fixes Whisper's mishearings; `keys` keeps words in the highlight color. Position comes from `layout.captions`, not from here.

## Audio

`audio` in the profile, then the style's `audio` (plus its top-level `sfx_level` and `music`), then `reel.json` `audio`. Targets and order: [audio.md](audio.md).

| Key | Default | Values |
|---|---|---|
| `provider` | `"local"` | `local`, `auphonic`, `none` |
| `preset` | `"natural"` | `natural`, `broadcast` (`sm7b` is an alias), or `$STATE/eq/<name>` |
| `voice_lufs` | `-14.0` | voice level after the chain |
| `sfx_level` | `"standard"` | `none`, `subtle` (20 dB under the voice), `standard` (15), `punchy` (10), or a number of dB |
| `sfx_budget` | `3` | sounds per 10 s |
| `music` | `false` | a music file you have the rights to (none is bundled) |
| `music_level` | `22` | dB under the voice |
| `music_duck` | `6` | dB lower while speech plays |
| `master_lufs` | `-14.0` | master integrated loudness |
| `true_peak` | `-1.0` | dBTP ceiling, measured on the encoded file |
| `platforms` | `{}` | per-platform overrides, for example `{"youtube": {"master_lufs": -14, "true_peak": -1}}` |

Auphonic needs `AUPHONIC_API_KEY`, read from the environment first, then `<workspace>/.reel-kit/.env`.

## SFX

| Setting | Where | Default |
|---|---|---|
| Lookup order | `sfx_dir` in the profile, then `$STATE/sfx/`, then the bundled set | first match wins |
| Level | `sfx_level` (style or `audio`) | `standard`, 15 dB under the voice |
| Budget | `audio.sfx_budget` | 3 per 10 s; plate and title exits drop first, then B-roll cut whooshes |
| Per-sound trim | `trim_db` in `library.json` (`reelkit sfxadd --trim`) | 0 dB |
| Roles | `sfx_roles` in the profile, style or `reel.json` | the bundled cues below |

Bundled cues: `transition_in` w8, `transition_out` w1, `transition_swap` w6, `transition_cut` w5 and w2, `pop` pop0 to pop4, `typing` typing. `impact`, `riser`, `ding` and `ambience` have no bundled sound; set one with `sfx_roles` after `reelkit sfxadd`. Every file is peak-normalized to -15.7 dBFS. Sources and licenses: `skills/talking-head/references/sfx.md`.

## Thumbnail

The `thumbnail` key (style, profile or `reel.json`) picks the option: `frame` (default), `reference:<name>` or `none`. A reference layout is `$STATE/thumbnails/<name>.json` over these defaults:

| Key | Default | Values |
|---|---|---|
| `text_size` | `130` | px on the 1080 wide cover (raised to the readable minimum: 93 cover, 110 YouTube) |
| `max_words` | `5` | words of cover text |
| `placement` | `"bottom"` | `top`, `middle`, `bottom` of the grid crop |
| `font` | `"display"` | `display`, `body`, `mono` |
| `treatment` | `"outline"` | `outline` or `card` |
| `accent` | `"last"` | `last`, `first`, `none`, or the word itself |
| `case` | `"upper"` | `upper` or `as-is` |
| `colors` | `text paper`, `outline ink`, `card paper`, `card_text ink`, `accent accent` | theme color names or hex |

Cover text: `reel.json` `thumbnail_text`, else the title.

## Stops

`stops` in the profile lists the stops that ask you. A skipped stop still runs its `reelkit verify`; a failed check stops the run there and asks.

| Preset (`reelkit stops --set`) | Stops |
|---|---|
| `default` | `acut`, `storyboard`, `render` |
| `fast` | `storyboard`, `render` |
| `unattended` | none: clip to `final/` with no questions |

A comma list works too: `reelkit stops --set acut,render`. The brief for a new style is not a stop and runs even when `stops` is empty.

## Checks

`checks` in `reel.json`, else the style, else the profile, else `full`. `reelkit verify <stage> --checks <level>` sets it for one run.

| Level | Runs |
|---|---|
| `full` | every row |
| `essential` | rows that need no extra decode (files, counts, transcripts, stream lengths) plus the final-file rows |
| `off` | only the final-file rows: loudness, true peak, length and resolution on `render`, `master` and `deliver` |

Fixed limits: 1080x1920 at 30 fps, length at most 180 s, noise floor in pauses at most -55 dBFS, master within 0.5 LU of its target, voice within 1 LU. Every row per stage: [stages.md](stages.md).

## Environment

| Variable | Default | What it does |
|---|---|---|
| `REEL_KIT_HOME` | `~/.config/reel-kit` (the older `~/.config/talking-head-reel` if it is the only one) | machine-wide folder: `workspaces.json`, and the state outside every workspace |
| `CHROME` | found on the usual macOS, Windows and Linux paths | Chrome or Chromium for screenshots |
| `AUPHONIC_API_KEY` | none | Auphonic voice processing (environment first, then `.reel-kit/.env`) |

## Per reel (`reel.json`)

`reel.json` holds the run state (`status`, `slug`, `ingest`, `folder_layout`) and any key above for this reel only: `style`, `platforms`, `captions`, `layout`, `audio`, `sfx_roles`, `thumbnail`, `checks`. Reel-only keys include `title`, `title_style`, `title_y`, `title_end`, `keys`, `word_fixes`, `thumbnail_text`, `band` and `ai_review`. Full format: `skills/reel-kit/SKILL.md`.
