---
name: reel-design-system
description: Set up the look every reel uses: colors, fonts, caption and card style and save it so every later reel reuses it without asking. Use an existing design system (an installed design or brand skill, a brand guide, CSS tokens, a website), or build one from screenshots of videos and brands the user likes. Writes a reel theme, previews it on the user's own footage, and saves the choice to the profile. Use on the first reel, when the user says "set up my brand", "use my design system", "change my look", "make a new theme", or shares screenshots of a style they want, or to export/import a design system so a team builds reels in one look.
---

# Reel design system

> Part of the `/reel-kit:talking-head` flow, which runs this skill at the right stage. For a new reel, start with `/reel-kit:talking-head`; use this skill directly only to redo this one part. `$STATE` is the user's state folder (`$K state` prints it). When you start this stage and when you stop for the user, write `reel.json` → `status` (`stage`, `waiting_on`, `updated`) so `/reel-kit:talking-head` can resume.

Every color and font in a reel comes from one theme file. This skill makes that theme from the user's design system (or builds a design system with them), shows it on their footage, and saves the decision so no later reel asks again.

`K=${CLAUDE_PLUGIN_ROOT}/skills/reel-kit/bin/reelkit`. `$STATE` is the active state folder: the nearest workspace `.reel-kit/` above the video folder, else `$REEL_KIT_HOME`, else `~/.config/reel-kit` (`$K state` prints it). `$SKILL` is this skill's folder.

## 0. Check what's saved

Run `$K state`. If `design_system` is set, say in one line what it is (skill, file or created, and the theme name) and stop, unless the user asked to change it. Other skills call this one only when `design_system` is missing.

## 1. Ask once

Ask with AskUserQuestion, one question:

| Option | Next |
|---|---|
| **I have a design system skill** (list installed skills whose name or description mentions design, brand, style or theme, as the first options) | step 2a |
| **I have a brand guide or tokens** (a file, a folder, a Figma export, a CSS file, a website URL) | step 2b |
| **I don't have one, help me make one** | step 3 |
| **Use the default look for now** (the bundled `clean` theme) | save `{"kind": "bundled", "theme": "clean"}` and stop |

## 2. From an existing design system

### 2a. A skill

1. Load the skill and read it, plus any token, color or typography reference files it points to.
2. Map it onto the theme (step 4). Keep the skill's own names for colors in the theme's `about` line, not in the CSS variable names.
3. Save `{"kind": "skill", "skill": "<plugin:skill name>", "theme": "<name>"}`. Later stages load this skill for plate copy and layout taste (reel-storyboard, reel-build); the theme is what the code reads.

### 2b. A file, folder or URL

1. Read it (fetch a URL; for a website, read its CSS custom properties and computed fonts).
2. Copy the source file or a saved copy of the page into `$STATE/design-system/source/`.
3. Map it onto the theme (step 4) and write `$STATE/design-system/DESIGN.md` (step 5).
4. Save `{"kind": "file", "path": "$STATE/design-system/DESIGN.md", "source": "<original path or URL>", "theme": "<name>"}`.

## 3. Build one from screenshots

1. Ask for 3 to 6 screenshots of reels, shorts, thumbnails or brands whose look they like (file paths, or drag them into the chat). One of their own videos helps too: it shows skin tone, wardrobe and background, which the colors must work against.
2. Read every image. For each, note in a table: background or card color, text color, accent color and how much of it there is, type style (geometric sans, grotesk, condensed, serif, handwritten), weight, case, caption style (pill, plain word, outlined, boxed), card shape and corner radius, shadow, and energy (calm or loud).
3. Find what repeats across them and what clashes. Ask at most one follow-up question about a real conflict (for example: "two use a yellow accent, two use red. Which?").
4. **Give them many to pick from, on one page.** Picking is faster than describing. Write `$STATE/design-system/options.json` with 6 to 10 palettes (each a name and the 7 colors of step 4), 6 to 12 font pairings (a display, a body and a mono file each; SIL OFL or Apache so the theme can be shared, Google Fonts is the default source; download the files into `$STATE/design-system/fonts/`), and the card styles to try:
   ```json
   {"palettes": [{"name": "warm", "colors": {"paper": "#FFF8F0", "ink": "#1A1A1A", "accent": "#E4572E", "line": "#E8DDD0", "muted": "#5F574F", "dark": "#161310", "shadow": "rgba(0,0,0,.35)"}}],
    "fonts": [{"name": "geometric", "display": "$STATE/design-system/fonts/<Display>.ttf", "body": "$STATE/design-system/fonts/<Body>.ttf", "display_weight": 800}],
    "cards": ["lifted", "flat", "outline", "accent-line"], "caption_case": ["uppercase", "none"]}
   ```
   - Spread the options out: the palettes and pairings the screenshots point to, plus a few they don't (a serif, a mono display, a dark surface). Options that look alike waste the page.
   - `$K themeexplore $STATE/design-system/options.json --still <their clip or a screenshot>` writes `previews/explore/explore.html`: their frame with a title, captions and cards, and a button per palette, pairing, card style and caption case that changes it live. Passing: the JSON lists `combinations` and an empty `low_contrast` (fix or drop a palette listed there; the rules are in step 4).
   - Look at `explore.png` yourself first, then open the page for the user (`$K reveal`). They click through, press **Copy my pick** and paste the line back (`look: palette=warm fonts=geometric card=lifted case=uppercase`).
5. Write the theme from the pick: `$K themeexplore $STATE/design-system/options.json --pick "<the line>" --name <name>`. It copies the fonts and their licenses beside the theme and prints the contrast of ink, accent and muted on paper. Then `$K themepreview <name> --still <their clip>` and show it. "Close, but..." means new options around the pick and the page again. Delete nothing; a rejected theme stays in `$STATE/themes/`. With only 2 or 3 clear directions (or no browser to open the page in), write the themes by hand (step 4) and show a `themepreview` of each side by side instead.
6. Write `$STATE/design-system/DESIGN.md` (step 5), copy the reference screenshots into `$STATE/design-system/references/`, and save `{"kind": "created", "path": "$STATE/design-system/DESIGN.md", "theme": "<name>"}`.

## 4. The theme file

Schema: `${CLAUDE_PLUGIN_ROOT}/skills/talking-head/themes/clean.json`. Write `$STATE/themes/<name>.json`:

```json
{"name": "<name>", "about": "<one line: where it came from>",
 "fonts": [{"family": "Display", "file": "$STATE/themes/<name>-fonts/<Display>.ttf", "weight": "100 900"},
           {"family": "Body", "file": "$STATE/themes/<name>-fonts/<Body>.ttf", "weight": "100 900"},
           {"family": "Mono", "file": "$STATE/themes/<name>-fonts/<Mono>.ttf", "weight": "100 700"}],
 "display_weight": 900, "caption_case": "uppercase", "card": "lifted",
 "colors": {"paper": "", "ink": "", "accent": "", "line": "", "muted": "", "dark": "", "shadow": "rgba(0,0,0,.35)"}}
```

| Role | What it colors | Rule |
|---|---|---|
| `paper` | cards, caption pills, title card | the brand's light surface |
| `ink` | text on paper | contrast with paper at least 7:1 |
| `accent` | the active caption word, numbers, highlights | one color; at least 3:1 on paper |
| `line` | card and pill borders | a quiet tint of ink on paper |
| `muted` | sub lines, eyebrows | at least 4.5:1 on paper |
| `dark` | dark panels, terminal blocks, cutout pills | near-black from the brand |
| `shadow` | card shadows | ink at 35 to 45% alpha |

`card` is how text cards sit on the picture: `lifted` (a thin border and a soft shadow; the default when the key is absent), `flat` (no border, no shadow), `outline` (an ink border, no shadow) or `accent-line` (an accent bar along the bottom).

Fonts:
- `Display` is for titles, captions and big numbers; it needs a heavy weight (800 or 900). `Body` is for sub lines and symbols. `Mono` is for code and prompts.
- Get the font files: from the design-system skill's assets if it has them, else download from the Google Fonts repo (`https://github.com/google/fonts`, `ofl/<family>/`), else ask the user for the files. Copy them into `$STATE/themes/<name>-fonts/` with their license file.
- A variable font covers `"100 900"` in one file. A family with a separate Black file gets two `Display` entries (see the schema).
- Check the Display font has the glyphs the user writes in titles (arrows, ✓). The kit sets missing symbols in Body.

If a brand color has no light surface (an all-dark brand), use the dark color as `paper`, a light color as `ink`, and check every contrast rule again.

Verify: `$K themepreview <name> --still <their clip>`, then open the PNG.

## 5. DESIGN.md

For a design system made in step 2b or 3, `$STATE/design-system/DESIGN.md` holds what the theme file can't: the reasoning and the taste rules a future run needs.

```markdown
# <Name> design system
Source: <skill, file, URL or "made from screenshots on YYYY-MM-DD">
## Colors      role, hex, where it's used, contrast numbers
## Type        each font, weights used, case, licence
## Captions    pill or one word, case, which words get the accent
## Cards       radius, border, shadow, density
## Do / Don't  the rules taken from the references ("one accent per frame", "no outlines on text")
## References  the screenshots in references/, one line each on what was taken from it
```

## 6. Save the decision

Write `design_system` into `$STATE/profile.json` (create the profile from `${CLAUDE_PLUGIN_ROOT}/skills/talking-head/templates/state/profile.example.json` if it doesn't exist) with `"updated": "<YYYY-MM-DD>"`, and set the profile's `theme` to the same name. Tell the user, in one line, that every reel uses it from now on and how to change it ("change my look", or run this skill again).

## Share it with a team

Each person running the plugin has their own `$STATE`, so a team building reels for one creator needs that creator's design system:

A style pack is one named style in a zip: `style.json`, its theme and fonts with their license files, DESIGN.md, the saved plate templates, the user-added SFX with sources (and the cue map), the thumbnail style, a custom voice preset, the music file, and `manifest.json` (name, author, schema, kit version, sha256 per file, the themepreview hash). Learnings, the profile, publish settings, keys, `.env` and `projects.jsonl` never go in.

- **Export:** `$K style export <name> [--out <dir>] [--author "<name>"]` writes `<name>.reelstyle.zip`. Files the user added go in only with a shareable license: SFX and music whose source names CC0, Pixabay or Mixkit, fonts with an OFL or Apache license file next to them. For anything else, ask the user if they own it or may share it; on yes, export again with `--confirm-owned <file>` per file (recorded as `license: "owned"` with the date). A refused font is swapped for the bundled one of the same role. Show the user every entry in `left_out` from the output.
- **Import:** `$K style import <file>.reelstyle.zip [--as <name>]`. It never overwrites: a taken style name gets `-2` (or stops when `--as` is taken), and a different theme, template or sound of the same name is installed under a new name. A pack from a newer kit stops with "update the plugin". Unsafe zip paths (absolute, `..`) and files that don't match their sha256 stop the import before anything is written.
- **Check:** passing is `"check": {"pass": true}` in the import output: the themepreview PNG sha256 equals the manifest's, or, when Chrome can't render or the PNG differs (another Chrome build or OS), the theme digest (colors, weights, layout, font bytes) equals the manifest's. Then `$K themepreview <theme>`, `$K style confirm <name>` and `$K style default <name>`, and save `design_system` as in step 6 with `"kind": "imported"`.
- **A design system skill** works as is if everyone installs the same skill; save its name as in 2a.
- **One shared folder:** a team can share a workspace (a synced or git folder with `.reel-kit/` inside; `.env` stays out of git) so profile, themes and learnings are shared. Then one person's learnings change everyone's reels; say so before suggesting it.
