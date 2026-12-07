# reel-kit

**Turn a raw vertical talking-head clip into a finished Instagram Reel, YouTube Short or TikTok in your own look.** One command cuts the clip, plans the edit, adds motion graphics, captions and sound effects, cleans and masters the audio per platform, makes the cover, and writes the post copy. It stops for your review at three points (fewer if you want). The run ends with the final MP4s, cover and copy in `final/`, ready for you to post.

A Claude Code plugin.

> **Start here: run `/reel-kit:talking-head` with your clip.** It runs the whole flow and every other skill in this plugin for you. The other skills are there for redoing one part later.

---

## Install

In Claude Code:

```
/plugin marketplace add donnfelker/reel-kit
/plugin install reel-kit@reel-kit
```

For local development, point the marketplace at your clone: `/plugin marketplace add /path/to/your/reel-kit`. Update with `claude plugin update reel-kit`.

Then install the tools the kit calls. `reelkit doctor` checks all of them on macOS, Linux or Windows, prints the install command for each missing one, and reports `"status": "ok"` when nothing required is missing:

```sh
python3 skills/reel-kit/bin/reelkit doctor
```

`reelkit` in this README is `python3 <plugin folder>/skills/reel-kit/bin/reelkit`. The skills run it for you; you only need it to check or change something by hand.

| Tool | Why | macOS | Windows | Linux (apt) |
|---|---|---|---|---|
| Python 3.10+ | the `reelkit` CLI | `brew install python` | `winget install Python.Python.3.12` | `sudo apt install python3` |
| ffmpeg | every cut, mix, master and check | `brew install ffmpeg` | `winget install Gyan.FFmpeg` | `sudo apt install ffmpeg` |
| Node 18+ | `npx hyperframes` renders the motion graphics | `brew install node` | `winget install OpenJS.NodeJS.LTS` | `sudo apt install nodejs npm` |
| Chrome or Chromium | contact sheets, previews, covers (headless) | `brew install --cask google-chrome` | `winget install Google.Chrome` | `sudo apt install chromium` |
| Whisper | word-level transcripts | `pip install mlx-whisper` (Apple Silicon) | `pip install faster-whisper` | `pip install faster-whisper` |

Optional: `yt-dlp` (download a reference reel), `fonttools` (title glyph check), an Auphonic API key. Set `CHROME=/path/to/chrome` if Chrome is somewhere else. The title placement check, cover scoring and cutouts make a per-video `work/.venv` with OpenCV, NumPy and MediaPipe; the skills give the exact command when it's needed.

---

## Your first reel

1. **Record** a vertical (1080x1920) talking-head clip. Retakes in the same file are fine; the kit keeps the last full take.
2. **Run** `/reel-kit:talking-head ~/Videos/my-clip.mov`.
3. **First run only, it sets you up:** your name, where videos live, then **your design system**. Use a design system skill you have, a brand guide, tokens or a website; or share 3 to 6 screenshots you like and it opens a page where you click through palettes, font pairings and card styles on your own footage and pick one; or start with the bundled `clean` look. It is saved, so no later reel asks again. Say "change my look" to redo it.
4. **The brief, once per style:** platforms, motion graphics or talking head only, captions, title style, SFX level, music, cover, CTA. The answers are saved as a named style. Once a style has an approved reel it is confirmed, and nothing is asked before the A-cut again.
5. **The three stops.** Everything between them runs on its own.

   | Stop | You see | You decide |
   |---|---|---|
   | 1. A-cut | the trimmed clip, every cut, loudness, a voice preview (as recorded, natural, broadcast) | approve the cut; voice EQ; despeck, color or framing when they apply |
   | 2. Storyboard | a contact sheet of every scene in your look, with safe zones, the title and hook, every sound effect | approve or change scenes |
   | 3. Render and copy | the mastered MP4s, a frame grid, the cover candidates, the caption and YouTube text | changes; the cover frame; which new graphics to save as templates |

6. **It learns.** Corrections are saved as rules for next time. If you pick the same non-default option on 2 of 3 reels, it offers to make it your default.
7. **It builds a template library.** Every motion graphic is classified (listicle, quote, stat, progress, comparison, definition, process, screenshot, code, call to action, hook). On an early reel it offers to build the library in one go: 20 to 30 drafts in your look on one gallery page, and you tick the ones to keep (`reel-templates`). At Stop 3 it asks which new ones to save; the next reel reuses them.
8. **It times itself.** Stop 3 shows how long the run took and which stage was slowest (`reelkit timings`).

### Fewer stops

`stops` in your profile lists the stops that ask. A skipped stop picks the saved or recommended answer, says what it chose, and goes on. Its checks still run: a failed check stops the run there and asks.

```sh
reelkit stops --set fast          # storyboard and render only
reelkit stops --set unattended    # no stops: clip to final/ with no questions
reelkit stops --set default       # all three
reelkit stops --set acut,render   # any list of acut, storyboard, render
```

---

## Workspaces

A workspace is any folder with a `.reel-kit/` inside, for example one per client or channel. It holds that workspace's profile, styles, themes, templates, learnings and API keys, complete on its own. A run uses the nearest `.reel-kit/` above the video folder, and video folders go inside the workspace.

```sh
reelkit workspace init ~/Clients/acme                  # bundled defaults
reelkit workspace init ~/Clients/beta --from acme      # a copy of an existing workspace
reelkit workspace list
reelkit state                                          # the state folder in use
```

```
<workspace>/.reel-kit/
  profile.json        name, videos_root, platforms, stops, default_style, writing rules
  styles/<name>/      style.json: the brief answers for one kind of reel
  themes/             colors, fonts and layout
  design-system/      DESIGN.md and reference screenshots
  templates/          saved motion-graphic templates
  thumbnails/         cover layouts from reference images
  sfx/                sound effects you added, library.json, SOURCES.md (where each came from, its license)
  eq/                 your own voice EQ presets
  learnings.md        corrections from past reels (they override the defaults)
  projects.jsonl      one line per finished reel
  .env                API keys (git-ignored)
```

A clip from outside every workspace (Downloads, say) makes the kit ask which workspace it belongs to. `$REEL_KIT_HOME` (default `~/.config/reel-kit`) keeps the workspace list. Coming from a version before 2.0? `reelkit migrate --profile` copies your old `$REEL_KIT_HOME` profile into a first workspace and changes nothing in the old folder.

---

## The video folder

`reelkit new <clip>` makes one folder per reel and moves the clip into `raw/` (on another drive it copies, checks the SHA-256, and gives you the delete command for the original).

```
<videos_root>/<YYYYMMDD-slug>/
  reel.json      state, brief, status (any stage resumes from here)
  raw/           the original clip(s)
  work/          everything in between: transcripts/ audio/ captions/ project/ renders/ thumbnail/ ...
  review/        what the stops show: contact sheet, storyboard.md, frame grids, previews, checks-<stage>.json
  final/         the files to post
    <slug>-instagram.mp4   <slug>-instagram.txt    (Facebook posts these too)
    <slug>-youtube.mp4     <slug>-youtube.txt      (title and description; when YouTube is a platform)
    <slug>-tiktok.mp4      <slug>-tiktok.txt       (when TikTok is a platform)
    <slug>.srt             captions file
    <slug>-cover.jpg       1080x1920 cover
    <slug>-thumb.jpg       1280x720 YouTube thumbnail
    README.md              what each file is, length, loudness
    versions/              earlier deliveries (v1, v2...), never overwritten
```

Nothing is overwritten: renders get timestamps, a new delivery moves the old one to `final/versions/v<n>/`, and anything that must be deleted is handed to you as an exact command.

---

## Stages

Every stage reads named files and writes named files, so any stage runs alone once its inputs exist, and each ends with `reelkit verify <stage>` (a stop is never shown with a failed check). Full contracts and every check: [docs/stages.md](docs/stages.md).

| Stage | Skill | Command | Writes |
|---|---|---|---|
| ingest | talking-head | `reelkit new <clip>` | the video folder, `raw/`, `reel.json` |
| reference (optional) | `reel-reference` | `reelkit reference <url or file>` | `work/reference/<name>/`, a reference sheet in `review/` |
| templates (optional) | `reel-templates` | `reelkit template coverage`, `template gallery`, `template add` | `review/template-gallery.png`, templates in the workspace |
| A-cut | `reel-acut` | `transcribe`, `paragraphs`, `acut` | `work/acut-norm.mp4`, `work/transcripts/acut.words.json` |
| audio | `reel-audio` | `voice` | `work/audio/voice.wav` |
| captions | `reel-captions` | `captions` | `work/captions/captions.json`, `<slug>.srt` |
| storyboard | `reel-storyboard` | `titlecheck`, `validate`, `sheet` | `work/scenes.json`, `review/contact-sheet.png`, `review/storyboard.md` |
| build | `reel-build` | `picture`, `build` | `work/project/`, SFX and music stems |
| render and master | `reel-build`, `reel-audio` | `render` | a master per platform in `work/renders/`, a frame grid |
| thumbnail | `reel-thumbnail` | `thumbnail candidates`, `thumbnail make` | `final/<slug>-cover.jpg`, `-thumb.jpg` |
| copy, deliver, record | `reel-publish` | `lint`, `deliver` | `final/`, `projects.jsonl`, `DECISIONS.md` |

### Which skill do I use?

| I want to... | Skill |
|---|---|
| **Go from a raw clip to a finished reel (start here)** | `talking-head` |
| Match a reel's look from a link or file | `reel-reference` |
| Set up, change, import or export my look | `reel-design-system` |
| Build a library of motion graphics templates to reuse | `reel-templates` |
| Trim a raw clip, drop retakes, level the voice | `reel-acut` |
| Caption style, position, SRT, caption previews | `reel-captions` |
| See the plan as a contact sheet before anything renders | `reel-storyboard` |
| Build and render the reel, or change a plate | `reel-build` |
| Add B-roll, punch-ins, screenshots in a phone frame | `reel-broll` |
| Cut myself out over the graphics (split windows) | `reel-cutout` |
| Voice cleanup or Auphonic, a broadcast-mic sound, SFX or music levels, match a retake, masters | `reel-audio` |
| Make the cover and YouTube thumbnail | `reel-thumbnail` |
| Write the caption and YouTube copy, hand over the files, record what was decided | `reel-publish` |
| Use the `reelkit` CLI or its file formats, or add a plate type | `reel-kit` |

---

## Configuration

Settings are read in this order, later wins: bundled defaults, the workspace profile, the style, then the reel's `reel.json`. A rule in `learnings.md` beats them all. Every key with its default: [docs/configuration.md](docs/configuration.md).

```sh
reelkit style list                 # your styles; the default is marked
reelkit style show [name]          # every key, with defaults filled in
reelkit style new talks --from main
reelkit style default talks
```

### Audio

Voice first, then SFX and music placed against it, a plain sum, and one master per platform at -14 LUFS and -1.0 dBTP on the encoded file. Targets, order and the reasons: [docs/audio.md](docs/audio.md).

| Provider (`audio.provider`) | What it does |
|---|---|
| `local` (default) | ffmpeg cleanup: high-pass, de-click, noise reduction, EQ preset, de-esser, compressor, level, gentle gate, true-peak limiter. No account needed. |
| `auphonic` | Auphonic's leveler and noise reduction with your free-plan API key (`AUPHONIC_API_KEY` in the environment or `.reel-kit/.env`), then the same level and limiter |
| `none` | level and limiter only |

EQ presets (`audio.preset`): `natural` (no tone change) or `broadcast` (fuller lows, softer highs, closer to a studio dynamic mic). Add your own as `.reel-kit/eq/<name>.txt`.

### Sound effects

A small set ships with the kit (whooshes, pops, typing), peak-normalized and placed automatically on every plate, at most 3 per 10 s, at `sfx_level` under the voice (`subtle`, `standard`, `punchy`). When a reel needs a sound the set doesn't have, the agent finds one in a free library, checks its license, and adds it:

```sh
reelkit sfxadd ding.mp3 ding --role ding --to 0.6 --source "<url> (Pixabay Content License)"
```

Sources and licenses: [skills/talking-head/references/sfx.md](skills/talking-head/references/sfx.md).

### Cut cues and the opener

Two style keys shape the edit before you see it:

- `cut_cues`: phrases you say out loud to mark a bad take ("scratch that", "let me start over"). The A-cut drops the take that ends with one and lists it with the other cuts at Stop 1.
- `opener`: the name of a saved template every reel opens with, on screen inside the first 3 s (`opener_within`). `reelkit verify storyboard` fails a storyboard that misses it. Leave it unset and the check only gives advice.

### Reference styles

Show the kit a reel whose look you want (a link or a saved file) and `reel-reference` measures it: cut cadence, shot looks, motion, colors, loudness and speech pace. It samples frames into a reference sheet; Claude reads the captions, titles and graphics from the sheet and maps it all onto a named style (including `pacing`). It takes the style, never the footage, logos or fonts. `reelkit reference --compare <name>` puts it beside your own footage. Downloading a link needs `yt-dlp`.

### Style packs

Share a style with another workspace or another person:

```sh
reelkit style export main --author "Your Name"     # writes main.reelstyle.zip
reelkit style import main.reelstyle.zip --as client-main
```

A pack holds the style, its theme and fonts, DESIGN.md, plate templates, added SFX with their sources, the thumbnail style, a custom EQ preset, music, and a manifest with a SHA-256 per file. Fonts, SFX and music go in only with a shareable license or after you confirm you own them (`--confirm-owned <file>`). Learnings, the profile, keys and history never go in. Import never overwrites and refuses a pack that is unsafe or changed.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| A tool is missing or the wrong version | `reelkit doctor`, then run the install command it prints |
| "no Chrome or Chromium found" | install one, or set `CHROME=/path/to/chrome` |
| "no Whisper found" | `pip install mlx-whisper` on Apple Silicon, `pip install faster-whisper` elsewhere |
| "no reel.json in this folder or its parents" | run the command from the video folder, or start one with `reelkit new <clip>` |
| A clip outside every workspace stops with "which workspace?" | answer it, or run `reelkit new <clip> --workspace <name>` |
| "uses the old layout" warning | run `reelkit migrate` in that folder; it records the old paths and moves nothing |
| A check failed at a stop | read `review/checks-<stage>.json`; each row has the value, the target and why. Fix and run `reelkit verify <stage>` again |
| A sound effect is not audible or too loud | change `sfx_level`, or `--trim` on that sound; then `reelkit build` and `reelkit render --picture <picture_ts.mp4>` to remix without re-rendering the picture |
| Auphonic says the key is missing | put `AUPHONIC_API_KEY=<key>` in `<workspace>/.reel-kit/.env`, or use `--provider local` |
| Text runs into the app's buttons | check the platforms in the style; the contact sheet shades each platform's safe zones red |
| Wrong profile or style is used | `reelkit state` shows the state folder in use; `reelkit style show` shows the style |

To report a problem, see [CONTRIBUTING.md](CONTRIBUTING.md#reporting-a-problem).

---

## Repo layout

```
reel-kit/
  .claude-plugin/       marketplace.json + plugin.json (this repo is both)
  skills/
    talking-head/       the orchestrator; themes/, assets/ (fonts, SFX), scripts/, templates/, references/
    reel-kit/           the reelkit CLI (bin/reelkit, reelkit/*.py), platforms/, templates/
    reel-design-system/ reel-templates/ reel-reference/ reel-acut/ reel-audio/ reel-captions/ reel-storyboard/
    reel-build/ reel-broll/ reel-cutout/ reel-thumbnail/ reel-publish/
  docs/                 configuration, audio, stages, extending the kit
  scripts/validate.py   skills, manifests, portability, privacy (run before every commit)
```

Contributing: [CONTRIBUTING.md](CONTRIBUTING.md), and [docs/contributing.md](docs/contributing.md) for adding a stage, plate, provider or platform. Agents working in this repo: [AGENTS.md](AGENTS.md).

## License

Code: MIT. Bundled fonts (Montserrat, Inter, Roboto Mono): SIL Open Font License, files in `skills/talking-head/assets/fonts/`.
