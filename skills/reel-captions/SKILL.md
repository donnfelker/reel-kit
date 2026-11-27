---
name: reel-captions
description: Make the captions of a reel from its A-cut words: group the words, time them, apply word fixes, pick the style (word-pop, one-word, line, karaoke or none), case, highlight, box or outline, and write work/captions/captions.json plus an SRT file. Also draws a preview strip of each style on the user's footage. Use after the A-cut is approved, or when the user wants to change the caption style, fix a caption word or get an SRT. Not for a new reel: /reel-kit:talking-head runs this stage as part of the whole flow.
---

# Reel captions

> Part of the `/reel-kit:talking-head` flow, which runs this skill at the right stage. For a new reel, start with `/reel-kit:talking-head`; use this skill directly only to redo this one part. When you start this stage and when you stop for the user, write `reel.json` → `status` (`stage`, `waiting_on`, `updated`).

Captions are their own stage. They run after the A-cut and before the storyboard, so the contact sheet shows the real captions. The build only draws `work/captions/captions.json`; it never regroups words. `K=${CLAUDE_PLUGIN_ROOT}/skills/reel-kit/bin/reelkit`, run from the video folder.

| Reads | Writes |
|---|---|
| `work/transcripts/acut.words.json`, `reel.json` → `word_fixes`, caption settings | `work/captions/captions.json`, `work/captions/<slug>.srt`, `final/<slug>.srt` (until the first delivery), `review/captions-<style>.png` with `--preview` |

## Steps

1. Fix misheard words first: add them to `reel.json` → `word_fixes` (`{"Cloud": "Claude"}`; a key with a space joins words: `{"tail scale": "Tailscale"}`). Captions and the SRT apply them; the transcript stays as heard.
2. Set the style if the user chose one (settings below). Keep the same style across a user's reels unless they ask for a change.
3. Run `$K captions`. It prints the style, the group count, `over_max` and the files written.
4. When the user is choosing a style, run `$K captions --preview` and show `review/captions-word-pop.png`, `captions-one-word.png`, `captions-line.png` and `captions-karaoke.png`. Each is three frames of their own A-cut with that style drawn the way the build draws it.
5. Run `$K verify captions`. Passing looks like `0 failed`.

## Styles

| Style | What it shows | Defaults |
|---|---|---|
| `word-pop` | groups of up to 3 words on a box; the spoken word pops (scale 1.06) in the highlight color | max_words 3, 1 line, box, Display font, theme case |
| `one-word` | one word at a time, white with a dark outline | max_words 1, outline, Body font, as spoken |
| `line` | a phrase per caption on 1 or 2 lines, no word animation | max_words 8, 2 lines, box, Body font, as spoken |
| `karaoke` | the phrase stays; each word turns the highlight color as it is spoken | max_words 6, 2 lines, outline, Display font, theme case |
| `none` | nothing burned in; the SRT is still written when `delivery` asks for it | |

Groups break at `max_words`, at `.` `?` `!`, at `,` (`line`: once it has 3 words), and at a pause over 0.35 s. A group with more than 24 characters splits into two lines when `max_lines` is 2. Words in `reel.json` → `keys` keep the highlight color for the whole group.

## Settings

Set as `"captions": "<style>"` or `"captions": {...}` in the theme, the profile, the style or `reel.json` (later wins: theme, then profile, then style, then `reel.json`).

| Key | Values | Default |
|---|---|---|
| `style` | `word-pop`, `one-word`, `line`, `karaoke`, `none` (`pills` and `oneword` still work) | `word-pop` |
| `case` | `as-spoken`, `upper`, `lower` | per style (above) |
| `max_words` | words per group; `caption_words` is the same setting | per style |
| `max_lines` | 1 or 2 | per style |
| `highlight` | a CSS color | the theme accent |
| `font` | `display`, `body`, `mono` or a font family in the theme | per style |
| `size` | px for one line before fitting | 62, 88, 54, 60 |
| `frame` | `box` (paper box) or `stroke` (white text, dark outline) | per style |
| `delivery` | `burned`, `srt`, `both` | `both` |
| `fillers` | `shown`, `hidden` (drops um, uh, erm, hmm and similar) | `shown` |

Position is not a caption setting. It comes from `layout.captions` (`position`: lower, middle, upper, over-face or custom; `y`; `max_width`) in the theme or `reel.json`, through the layout module, so the captions and the safe-zone check use the same box. A `lower` group keeps its bottom edge 16 px above the platform's bottom hard line; a two-line group grows upward. Each group in `captions.json` carries its own `x`, `y`, `w`, `h`.

## Checks

`$K verify captions` writes `review/checks-captions.json`:

| Row | Passing |
|---|---|
| captions.json | present |
| groups over max_words | 0 |
| timings monotonic | 0 out of order (each group starts after the last one ends; words in order) |
| groups inside the A-cut | first start >= 0, last end <= the A-cut length |
| captions match the transcript | 0 word errors (word fixes applied, hidden fillers left out) |
| `<slug>.srt` | one cue per group, not older than captions.json (when `delivery` includes srt) |

Safe zones for caption groups are checked by `$K verify storyboard`.

## Changes after review

- A word is wrong: add it to `word_fixes`, run `$K captions`, then rebuild (`$K build`, `$K render`).
- A different style, case or highlight: change `captions` in `reel.json`, run `$K captions`, then re-run the sheet and the build.
- After `$K deliver`, `$K captions` no longer writes into `final/`; run `$K deliver` again and it takes the new SRT from `work/captions/`.
