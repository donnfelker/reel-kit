# reel-kit

**Turn a raw vertical talking-head clip into a finished Instagram Reel / YouTube Short in your own look.** One command cuts the clip, plans the edit, adds motion graphics, captions and sound effects, masters the audio for Instagram, writes the post copy and publishes it. It stops for your review at four points and never posts without asking.

A Claude Code plugin. Built so a team can produce reels for one creator in that creator's design system.

> **Start here: run `/reel-kit:talking-head` with your clip.** It is the only command you need. It kicks off the whole flow and runs every other skill in this plugin for you: design system setup, A-cut, storyboard and contact sheet, motion graphics, sound effects, audio leveling, captions, mastering, copy and publishing. The other skills are there for redoing one part later.

---

## Install

In Claude Code:

```
/plugin marketplace add donnfelker/reel-kit
/plugin install reel-kit@reel-kit
```

The repo is private: each teammate needs read access on GitHub and a working `gh auth login` or SSH key.

For local development, point the marketplace at your clone:

```
/plugin marketplace add ~/source/reel-kit
```

Then install the tools the kit calls (see [Requirements](#requirements)).

---

## Getting started: the first reel (always start with `/reel-kit:talking-head`)

1. **Record** a vertical (1080x1920) talking-head clip. Retakes in the same file are fine; the kit keeps the last full take.
2. **Run:**
   ```
   /reel-kit:talking-head ~/Videos/my-clip.mov
   ```
3. **First run only, it sets you up:**
   - a few profile questions (name, where videos live, platforms);
   - **your design system.** Pick one:
     - you have a design system skill installed: it reads it and turns it into a reel theme;
     - you have a brand guide, tokens or a website: it reads that;
     - you don't have one: share 3 to 6 screenshots of reels or brands you like, and it proposes 2 or 3 looks, previews each on your own footage, and builds the one you pick;
     - or use the bundled `clean` look for now.

   The answer is saved, so no later reel asks again. Say "change my look" to redo it.
4. **The four stops.** Everything between them runs on its own.

   | Stop | You see | You decide |
   |---|---|---|
   | 1. A-cut | the trimmed clip, every cut, loudness | approve the cut; pick options: preset, title style (none, pinned for the whole reel, or a large intro title for the first 3 to 5 s), captions, voice EQ |
   | 2. Storyboard | a contact sheet of every scene in your look | approve or change scenes |
   | 3. Render + copy | the mastered MP4, a frame grid, the caption and YouTube text | changes, or which platforms |
   | 4. Publish | the post plan | post now, schedule, or skip |

5. **It learns.** Corrections are saved as rules for next time. If you pick the same non-default option on 2 of 3 reels, it offers to make it your default.
6. **It builds a template library.** Every motion graphic is classified (listicle, quote, stat, progress, comparison, definition, process, screenshot, code, call to action, hook). At Stop 3 it asks which new ones you liked and saves them as templates. The next reel with a listicle or a quote reuses your saved template instead of designing it again, so each reel is faster and cheaper than the last.

### What every run does

Nothing is skipped. `/reel-kit:talking-head` does each step in order, or says in one line why a step doesn't apply.

| # | Step | Stop? |
|---|---|---|
| 1 | Load your saved design system, or set one up on the first run | first run only |
| 2 | A-cut: transcribe, drop retakes, keep natural pauses, level the dialogue | **Stop 1**: approve the cut; choose motion graphics (Full) or title and captions only (Simple) |
| 3 | Storyboard: one scene per beat, classify each graphic, reuse saved templates, check title placement, make the contact sheet | **Stop 2**: approve the plan |
| 4 | Build: motion plates, sound effects on every plate, captions, title card | |
| 5 | Render, check every sound effect is audible, master for Instagram (-14.5 LUFS, -1.5 dBTP), QA | |
| 6 | Write the caption and YouTube copy | **Stop 3**: review; save new templates |
| 7 | Post or schedule, then record the reel and offer new defaults | **Stop 4**: confirm before anything goes out |

---

## Which skill do I use?

`/reel-kit:talking-head` runs everything and loads the others when it needs them. Call a stage skill directly to redo one part.

| I want to... | Skill |
|---|---|
| **Go from a raw clip to a posted reel (start here)** | `talking-head` |
| Set up, change, import or export my look | `reel-design-system` |
| Trim a raw clip, drop retakes, level the voice | `reel-acut` |
| See the plan as a contact sheet before anything renders | `reel-storyboard` |
| Build and render the reel, or change a plate or caption style | `reel-build` |
| Add B-roll, punch-ins, screenshots in a phone frame | `reel-broll` |
| Cut myself out over the graphics (split windows) | `reel-cutout` |
| Fix levels, match a retake, "sound like an SM7B", master for Instagram | `reel-audio` |
| Write the caption and YouTube copy, then post or schedule | `reel-publish` |
| Use the `reelkit` CLI or its file formats, or add a plate type | `reel-kit` |

## How the skills fit together

```
                      ┌──────────────────────────────┐
                      │        talking-head          │  one command, four stops
                      └──────────────┬───────────────┘
        ┌──────────┬─────────────────┼──────────────┬──────────────┐
        ▼          ▼                 ▼              ▼              ▼
   reel-acut  reel-storyboard    reel-build     reel-publish   reel-design-system
     Stop 1   (+ reel-broll,     (+ reel-audio)  Stops 3, 4     first run, or
              reel-cutout)                                      "change my look"
               Stop 2
        └──────────┴─────────────────┼──────────────┴──────────────┘
                                     ▼
                      ┌──────────────────────────────┐
                      │   reel-kit: the reelkit CLI  │  A-cut, scenes, plates,
                      │   + file formats             │  captions, SFX, render, QA
                      └──────────────────────────────┘
```

---

## Your data stays out of the plugin

The plugin is generic. Everything about one creator lives in their **state folder**, `$REEL_KIT_HOME` (default `~/.config/reel-kit`):

```
~/.config/reel-kit/
  profile.json        name, platforms, defaults, design_system, publish method, writing rules
  learnings.md        corrections from past reels (they override the defaults)
  projects.jsonl      one line per finished reel
  themes/             reel themes (colors + font files)
  design-system/      DESIGN.md and reference screenshots, if one was made or imported
  templates/          motion-graphic templates you saved (listicle, quote, stat, progress...)
  sfx/                sound effects you added, with SOURCES.md (where each came from, its license)
```

Every run reads this folder first and writes back as it goes, so later reels skip the questions you already answered and reuse what you already approved.

`reelkit state` prints the folder in use. A folder from the older `talking-head-reel` skill (`~/.config/talking-head-reel`) is still read if it's the only one.

### Working as a team for one creator

Every teammate needs the creator's look. Pick one:

- **Same design system skill:** everyone installs the creator's design-system skill; the first run saves its name.
- **Export and import:** the creator runs `reel-design-system` and asks to export; teammates ask it to import that folder.
- **Shared state folder:** set `REEL_KIT_HOME` to a synced folder for the whole team. Learnings and defaults are then shared too.

---

## Sound effects

A small set ships with the kit (whooshes, pops, typing), normalized and placed automatically on every plate. When a reel needs a sound the set doesn't have, the agent finds one in a free library (Pixabay, Mixkit, Freesound CC0, Sonniss), checks its license, and adds it to your library:

```sh
reelkit sfxadd ding.mp3 ding --to 0.6 --source "https://pixabay.com/sound-effects/... (Pixabay Content License)"
```

Sources and licenses: [skills/talking-head/references/sfx.md](skills/talking-head/references/sfx.md).

---

## Requirements

| Tool | Why | Install (macOS) |
|---|---|---|
| ffmpeg | every cut, mix and master | `brew install ffmpeg` |
| Node 18+ | `npx hyperframes` renders the motion graphics | `brew install node` |
| Python 3.10+ | the `reelkit` CLI | built in, or `brew install python` |
| Google Chrome or Chromium | contact sheets and previews (headless) | chrome.google.com; set `CHROME=/path` if it's elsewhere |
| mlx-whisper (Apple Silicon) or whisper / faster-whisper | word-level transcripts | `pip install mlx-whisper` |

The title placement check and cutouts make a per-video venv (`work/.venv`) with OpenCV, NumPy and MediaPipe; the skills give the exact command when it's needed.

---

## Repo layout

```
reel-kit/
  .claude-plugin/       marketplace.json + plugin.json (this repo is both)
  skills/
    talking-head/       the orchestrator; themes/, assets/ (fonts, SFX), scripts/, templates/, references/
    reel-kit/           the reelkit CLI (bin/reelkit, reelkit/*.py) and file formats
    reel-design-system/ set up and save each creator's look
    reel-acut/ reel-storyboard/ reel-build/ reel-broll/ reel-cutout/ reel-audio/ reel-publish/
  scripts/validate.py   skills, manifests, portability, privacy (run before every commit)
```

Contributing: [CONTRIBUTING.md](CONTRIBUTING.md). Agents working in this repo: [AGENTS.md](AGENTS.md).

## License

Code: MIT. Bundled fonts (Montserrat, Inter, Roboto Mono): SIL Open Font License, files in `skills/talking-head/assets/fonts/`.
