<p align="center"><picture><source media="(prefers-reduced-motion: reduce)" srcset="docs/readme/hero.still.webp"><img src="docs/readme/hero.webp" width="100%" alt="reel-kit. You record. Claude Code edits. A blue print of your video turns into the finished reel. The reel plays with its title, captions and motion graphics."></picture></p>

**reel-kit edits your videos for you.** Record yourself talking. Claude Code cuts your mistakes, adds motion graphics, captions and sound, and gives you a finished reel to post. You don't need any editing experience.

<p align="center"><img src="docs/readme/steps.webp" width="100%" alt="Three steps: record, hand it over to Claude Code, post."></p>

1. **Record.** Talk to the camera. If you mess up, say it again and keep going.
2. **Hand it over.** Give Claude Code the video. It does the editing.
3. **Post.** You get the finished video, a cover and the post copy.

<p align="center"><img src="docs/readme/ba.webp" width="100%" alt="The raw clip with its bad takes crossed out, and the sound wave going from 3:16 down to 1:12."></p>

## 30 different built-in motion graphics

<p align="center"><picture><source media="(prefers-reduced-motion: reduce)" srcset="docs/readme/gx.still.webp"><img src="docs/readme/gx.webp" width="100%" alt="A moving preview of all 30 built-in motion graphics, each with its name."></picture></p>
<p align="center"><img src="docs/readme/gl.webp" width="100%" alt="All 30 built-in motion graphics: Bars that grow, Bar race, Line that climbs, Two lines that cross, Donut that fills, Progress ring, Stacked bars that shift, Funnel, 7 out of 10, Dots with a trend line, Gauge, Streak calendar, Bullets with focus, Checklist that ticks, Numbered cards, Top three countdown, Cross it out, swap it in, Dots that open into pills, Do and don't, Number that counts up, Rolling digits, Before and after number, Vertical timeline, Loop, Yes or no tree, Plan on a calendar, Pyramid, Scale that tips, Quote with a highlighter, Effort and payoff grid."></p>

**It picks the graphic from what you said.** Each part lands on the word that names it, in your colors and fonts. The numbers are the ones you say or give it, never made up.

| You say something like | It draws |
|---|---|
| "seven out of ten" | A row of people, and seven light up |
| "Friday got twice the views" | Bars that grow, with the winner in your accent color |
| "and then it took off" | A line that climbs while the number counts up |
| "here are the four rules" | A list where the point you are on stands out |
| "first this, then that" | A timeline that fills in step by step |
| "stop saying" | The old phrase crossed out and the new one in its place |

30 graphics come ready-made. When none of them fits, Claude builds one for your reel, and you can save it as a template.

### Or make your own set of 50

Show Claude Code a video whose graphics you like, or give it the graphics you already have.

1. **It copies 3 or 4 of them** and plays each copy next to the original, so you can check the match.
2. **You make them yours.** Change how they look and move, then pick from 30 font pairings, plus colors and backgrounds, all shown on your own graphics. Or keep the exact look.
3. **It builds 50** in that style: charts, diagrams, app screens, demos, devices, illustrations, text and lists. You keep the ones you like and say what to change.
4. **It saves them under a name you choose.** Your next reels pick from your set by what you say.

Type `/reel-kit:reel-motion-library` to start.

<p align="center"><picture><source media="(prefers-reduced-motion: reduce)" srcset="docs/readme/mg.still.webp"><img src="docs/readme/mg.webp" width="100%" alt="Four motion graphics playing: files fly into a folder, a map draws itself, documents pop in, and notes land one by one."></picture></p>

## Install

### In the Claude desktop app

1. Click **Customize** in the sidebar (some versions call it **Plugins**) and open your plugins.
2. Click **Add**, then **Add marketplace**.
3. Enter `donnfelker/reel-kit`.
4. Select **reel-kit** from the list and click **Add**.
5. Open the **Code** tab and start a new session on your computer (a local session, not a cloud one). Type `/reel-kit` and you'll see its commands.

### In the terminal

Start Claude Code and type these two lines:

```
/plugin marketplace add donnfelker/reel-kit
/plugin install reel-kit@reel-kit
```

### Then check your computer

Paste this into Claude Code. It tells you what is missing and the command that installs it.

```
Run reelkit doctor and help me install anything missing
```

Your first transcript downloads about 1.6 GB of Whisper weights from Hugging Face (`mlx-community/whisper-large-v3-turbo` on Apple Silicon, faster-whisper's `large-v3-turbo` elsewhere) into `~/.cache/huggingface/hub`. No token or account is needed, and later reels reuse it. `reelkit doctor` tells you whether it's already there.

## Make your first reel

Give it a vertical video of you talking.

```
/reel-kit:talking-head ~/Videos/my-clip.mov
```

<p align="center"><img src="docs/readme/chat.webp" width="100%" alt="A sample conversation. You give Claude Code your video. It cuts your mistakes, shows you how the reel will look, then gives you the finished video, cover and post copy."></p>

Claude Code shows you the cut, then how the reel will look, then the finished video. Say yes, or say what to change. You never open an editor.

To redo one part later, just ask: "make the captions one word at a time", "try a different cover", "turn the sound effects down".

## Make it look like you

**Your look is set up once.** On the first run, bring a brand guide, a website or a design skill. Or share 3 to 6 screenshots you like and click through palettes and fonts on your own footage. Or start with the bundled `clean` look. It is saved, so the next reel does not ask. Say "change my look" to redo it.

## What you get

| In `final/` | What it is |
|---|---|
| `<slug>-instagram.mp4` `-youtube.mp4` `-tiktok.mp4` | One finished video per platform you chose |
| `<slug>-instagram.txt` `-youtube.txt` `-tiktok.txt` | Post copy, ready to paste |
| `<slug>-cover.jpg` | 1080x1920 cover |
| `<slug>-thumb.jpg` | 1280x720 YouTube thumbnail |
| `<slug>.srt` | Captions file |

You post the files yourself. reel-kit does not upload or schedule.

## Reference

<details>
<summary><b>All 30 ready-made motion graphics, and when each one is used</b></summary>
<br>

**Charts**

| Graphic | Used when |
|---|---|
| Bars that grow<br>`bars-grow` | The speaker compares 2 to 7 amounts of the same thing, and how much bigger one is than the rest is the point. |
| Bar race<br>`bars-race` | A ranking changed: something overtook the rest, and you know the value before and after for each. |
| Line that climbs<br>`line-climb` | One thing rose or fell over time, with 3 to 8 known points: followers, revenue, weight, sales. |
| Two lines that cross<br>`lines-cross` | One thing replaces another, or there is a turning point: old way and new way, cost and income, effort and results. |
| Donut that fills<br>`donut-split` | A whole splits into 2 to 5 parts: time, money, traffic, attention. |
| Progress ring<br>`ring-progress` | How far along one thing is toward a goal, or one percentage that should feel like progress. |
| Stacked bars that shift<br>`stack-shift` | The same whole is divided differently before and after: a week, a budget, a plate of food. |
| Funnel<br>`funnel-drop` | A group gets smaller at each step: views to buyers, applicants to hires, ideas to finished work. |
| 7 out of 10<br>`dots-share` | A share of people, said as X out of Y, or a percent of people that rounds cleanly. |
| Dots with a trend line<br>`scatter-trend` | Two things move together: the more of this, the more (or less) of that. |
| Gauge<br>`gauge-needle` | A score, rating or level where the place on the scale says good or bad: speed, risk, quality, stress. |
| Streak calendar<br>`streak-grid` | Days, sessions or reps in a row, 3 to 42 of them, where showing up is the point. |

**Bullets and lists**

| Graphic | Used when |
|---|---|
| Bullets with focus<br>`bullets-focus` | 2 to 6 points, said one after another, that the viewer should still see together at the end. The default for a plain list. |
| Checklist that ticks<br>`checklist-tick` | Things to do, check or have ready, and the list is the takeaway the viewer will save. |
| Numbered cards<br>`cards-numbered` | 2 to 5 steps or tips where each gets several seconds of talking and needs the screen to itself. |
| Top three countdown<br>`countdown-three` | A ranked list told from last to first, where the winner is a payoff worth waiting for. |
| Cross it out, swap it in<br>`strike-swap` | Say this instead of that: 1 to 3 phrases, habits or tools, each with its replacement. |
| Dots that open into pills<br>`pills-unroll` | 2 to 5 very short items, a few words each, said quickly: ingredients, tools, what you need. |
| Do and don't<br>`do-dont` | Good and bad habits side by side, or any two lists that argue with each other: myth and fact, amateur and pro. |

**Numbers**

| Graphic | Used when |
|---|---|
| Number that counts up<br>`count-up` | One number is the point of the line, and it deserves the whole screen. |
| Rolling digits<br>`odometer-roll` | An exact, specific number where every digit counts: views, dollars, a date, a price. |
| Before and after number<br>`before-after-num` | One measure changed and you know both ends: hours, price, weight, followers. |

**Steps and flows**

| Graphic | Used when |
|---|---|
| Vertical timeline<br>`timeline-steps` | 2 to 5 steps or events in time order: a routine, a story, what to do and when. |
| Loop<br>`loop-cycle` | A process that feeds itself or repeats: a habit, a weekly cycle, a flywheel. |
| Yes or no tree<br>`decision-tree` | The viewer should ask one question and act on the answer. |
| Plan on a calendar<br>`gantt-plan` | A plan with jobs that overlap or take different lengths of time. |
| Pyramid<br>`pyramid-build` | Each level rests on the one below: foundations first, then the result everyone wants. |

**Compare and words**

| Graphic | Used when |
|---|---|
| Scale that tips<br>`scale-tip` | One thing outweighs several others, or a trade-off has a clear winner. |
| Quote with a highlighter<br>`quote-marker` | The line itself is the takeaway: a quote, a rule, the sentence people will screenshot. |
| Effort and payoff grid<br>`matrix-place` | Options are sorted by two questions at once: easy or hard, big or small payoff. |

Run `reelkit motion gallery` to see them all in your own style.

</details>
<details>
<summary><b>Tools it needs, by operating system</b></summary>
<br>

| Tool | Why | macOS | Windows | Linux (apt) |
|---|---|---|---|---|
| Python 3.10+ | the `reelkit` CLI | `brew install python` | `winget install Python.Python.3.12` | `sudo apt install python3` |
| ffmpeg | every cut, mix, master and check | `brew install ffmpeg` | `winget install Gyan.FFmpeg` | `sudo apt install ffmpeg` |
| Node 18+ | `npx hyperframes` renders the motion graphics | `brew install node` | `winget install OpenJS.NodeJS.LTS` | `sudo apt install nodejs npm` |
| Chrome or Chromium | contact sheets, previews, covers (headless) | `brew install --cask google-chrome` | `winget install Google.Chrome` | `sudo apt install chromium` |
| Whisper | word-level transcripts | `pip install mlx-whisper` (Apple Silicon) | `pip install faster-whisper` | `pip install faster-whisper` |

Optional: `uv` (recommended), `yt-dlp` (download a reference reel), `fonttools` (title glyph check), an Auphonic API key. Set `CHROME=/path/to/chrome` if Chrome is somewhere else. The title placement check, cover scoring, despeck and cutouts make a per-video `work/.venv` with OpenCV, NumPy and MediaPipe; the skills give the exact command when it's needed. With `uv` installed (`brew install uv`, `winget install astral-sh.uv` or `pipx install uv`) that venv gets Python 3.12, which every one of those packages has wheels for; without it the skills use `python3 -m venv`.

</details>
<details>
<summary><b>Updating, local development and the <code>reelkit</code> command</b></summary>
<br>

Update with `claude plugin update reel-kit`. For local development, point the marketplace at your clone: `/plugin marketplace add /path/to/your/reel-kit`.

`reelkit` in this README is `python3 <plugin folder>/skills/reel-kit/bin/reelkit`. The skills run it for you; you only need it to check or change something by hand. `reelkit doctor` checks every tool, prints the install command for each missing one, and reports `"status": "ok"` when nothing required is missing.

</details>
<details>
<summary><b>Every skill, and when to use it</b></summary>
<br>

| I want to... | Skill |
|---|---|
| **Go from a raw clip to a finished reel (start here)** | `talking-head` |
| Match a reel's look from a link or file | `reel-reference` |
| Set up, change, import or export my look | `reel-design-system` |
| See the ready-made motion graphics in my look (`reelkit motion gallery`) | `reel-kit` |
| Make my own set of motion graphics, from a video I like or my own files | `reel-motion-library` |
| Save plate layouts to reuse, one at a time | `reel-templates` |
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

</details>
<details>
<summary><b>Fewer stops</b></summary>
<br>

`stops` in your profile lists the stops that ask. A skipped stop picks the saved or recommended answer, says what it chose, and goes on. Its checks still run: a failed check stops the run there and asks.

```sh
reelkit stops --set fast          # storyboard and render only
reelkit stops --set unattended    # no stops: clip to final/ with no questions
reelkit stops --set default       # all three
reelkit stops --set acut,render   # any list of acut, storyboard, render
```

</details>
<details>
<summary><b>Workspaces: one per client or channel</b></summary>
<br>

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
  motion/<name>/      your own motion graphics libraries
  thumbnails/         cover layouts from reference images
  sfx/                sound effects you added, library.json, SOURCES.md (where each came from, its license)
  eq/                 your own voice EQ presets
  learnings.md        corrections from past reels (they override the defaults)
  projects.jsonl      one line per finished reel
  .env                API keys (git-ignored)
```

A clip from outside every workspace (Downloads, say) makes the kit ask which workspace it belongs to. `$REEL_KIT_HOME` (default `~/.config/reel-kit`) keeps the workspace list. Coming from a version before 2.0? `reelkit migrate --profile` copies your old `$REEL_KIT_HOME` profile into a first workspace and changes nothing in the old folder.

</details>
<details>
<summary><b>What is in the video folder</b></summary>
<br>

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

</details>
<details>
<summary><b>Stages and commands</b></summary>
<br>

Every stage reads named files and writes named files, so any stage runs alone once its inputs exist, and each ends with `reelkit verify <stage>` (a stop is never shown with a failed check). Full contracts and every check: [docs/stages.md](docs/stages.md).

| Stage | Skill | Command | Writes |
|---|---|---|---|
| ingest | talking-head | `reelkit new <clip>` | the video folder, `raw/`, `reel.json` |
| reference (optional) | `reel-reference` | `reelkit reference <url or file>` | `work/reference/<name>/`, a reference sheet in `review/` |
| your own graphics (optional) | `reel-motion-library` | `reelkit motion frames`, `compare`, `check`, `page`, `save`, `use` | `motion/<name>/` in the workspace |
| templates (optional) | `reel-templates` | `reelkit template coverage`, `template gallery`, `template add` | `review/template-gallery.png`, templates in the workspace |
| A-cut | `reel-acut` | `transcribe`, `paragraphs`, `acut` | `work/acut-norm.mp4`, `work/transcripts/acut.words.json` |
| audio | `reel-audio` | `voice` | `work/audio/voice.wav` |
| captions | `reel-captions` | `captions` | `work/captions/captions.json`, `<slug>.srt` |
| storyboard | `reel-storyboard` | `titlecheck`, `validate`, `sheet` | `work/scenes.json`, `review/contact-sheet.png`, `review/storyboard.md` |
| build | `reel-build` | `picture`, `build` | `work/project/`, SFX and music stems |
| render and master | `reel-build`, `reel-audio` | `render` | a master per platform in `work/renders/`, a frame grid |
| thumbnail | `reel-thumbnail` | `thumbnail candidates`, `thumbnail make` | `final/<slug>-cover.jpg`, `-thumb.jpg` |
| copy, deliver, record | `reel-publish` | `lint`, `deliver` | `final/`, `projects.jsonl`, `DECISIONS.md` |

</details>
<details>
<summary><b>Configuration: styles, audio, sound effects, style packs</b></summary>
<br>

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

A pack holds the style, its theme and fonts, DESIGN.md, plate templates, added SFX with their sources, the thumbnail style, a custom EQ preset, music, and a manifest with a SHA-256 per file. Fonts, SFX and music go in only with a shareable license or after you confirm you own them (`--confirm-owned <file>`). Learnings, the profile, keys and history never go in. Your own motion graphics library doesn't either, because it is code: send its folder separately. Import never overwrites and refuses a pack that is unsafe or changed.

</details>
<details>
<summary><b>Troubleshooting</b></summary>
<br>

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

</details>
<details>
<summary><b>Repo layout</b></summary>
<br>

```
reel-kit/
  .claude-plugin/       marketplace.json + plugin.json (this repo is both)
  skills/
    talking-head/       the orchestrator; themes/, assets/ (fonts, SFX), scripts/, templates/, references/
    reel-kit/           the reelkit CLI (bin/reelkit, reelkit/*.py), motion/ (the graphics), platforms/, templates/
    reel-motion-library/ the user's own graphics: how to make them, font pairings, the plan of 50
    reel-design-system/ reel-templates/ reel-reference/ reel-acut/ reel-audio/ reel-captions/ reel-storyboard/
    reel-build/ reel-broll/ reel-cutout/ reel-thumbnail/ reel-publish/
  docs/                 configuration, audio, stages, extending the kit
  scripts/validate.py   skills, manifests, portability, privacy (run before every commit)
```

Contributing: [CONTRIBUTING.md](CONTRIBUTING.md), and [docs/contributing.md](docs/contributing.md) for adding a stage, plate, provider or platform. Agents working in this repo: [AGENTS.md](AGENTS.md).

</details>

## License

Code: MIT. Bundled fonts (Montserrat, Inter, Roboto Mono): SIL Open Font License, files in `skills/talking-head/assets/fonts/`.
