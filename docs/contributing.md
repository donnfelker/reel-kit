# Extending the kit

How to add a stage, a plate type, a caption style, an audio provider or a platform profile. The PR steps (branch, test, validate, version bump) are in [CONTRIBUTING.md](../CONTRIBUTING.md); the repo rules (nothing personal, paths, versioning) are in [AGENTS.md](../AGENTS.md).

Test every change with a throwaway state folder so your own profile isn't read or written:

```sh
export REEL_KIT_HOME=$(mktemp -d)
python3 scripts/validate.py                       # must print 0 errors
python3 skills/reel-kit/bin/reelkit --help        # the CLI loads
python3 skills/reel-kit/bin/reelkit themepreview clean
```

No sample clip ships with the repo. For a quick one: `ffmpeg -f lavfi -i testsrc=s=1080x1920:r=30:d=10 -f lavfi -i sine=d=10 -shortest clip.mp4`.

## Where things go

| You are adding | Put it in |
|---|---|
| a check, plate type, caption style or default every reel needs | `skills/reel-kit/reelkit/` |
| a theme, font, SFX or voice EQ preset | `skills/talking-head/` (`themes/`, `assets/fonts/`, `assets/sfx/`, `scripts/eq/`) |
| a platform's safe zones | `skills/reel-kit/platforms/<name>.json` |
| a new user-facing step | a new skill in `skills/<name>/`, plus a stage in talking-head |
| one creator's preference | not the repo: their `learnings.md` or style |

## A stage

1. **Contract first.** Decide the files it reads and writes. Add any new file or folder to `core.LAYOUT` in `skills/reel-kit/reelkit/core.py` and read it as `paths(root).<key>`. Never write a folder name into a module.
2. **Code.** One module in `skills/reel-kit/reelkit/<stage>.py`. Read settings through `style.get(reel, key, default)` so the order bundled < profile < style < `reel.json` holds. Never overwrite: new names for new versions (`core.fresh`, `core.stamp`).
3. **Command.** Add a subparser and its branch in `cli.py`. The help line says what it writes.
4. **Checks.** Add the stage to `STAGES` in `verify.py` and write `v_<stage>(r, p, f=None)`. Each `r.check(name, target, fn, tier)` returns `(value, pass)`; raise `Skip("why")` when the row can't run yet. Tier `essential` for rows with no extra decode, `final` for rows a platform rejects on, `full` for the rest. Keep the whole stage under 10 s on a 60 s reel.
5. **Skill.** `skills/<name>/SKILL.md` with `name` (same as the folder) and `description` (what it does and when to use it, 1 to 1024 chars). Under 500 lines; detail goes in `references/`. Plugin paths as `${CLAUDE_PLUGIN_ROOT}/skills/<skill>/...`.
6. **Chain it.** Add the stage to the run table in `skills/talking-head/SKILL.md`, the routing table in `README.md`, the plugin description in `.claude-plugin/marketplace.json`, and a row in [stages.md](stages.md).
7. A new skill or command is a y bump.

## A plate type

1. In `skills/reel-kit/reelkit/plates.py`: its CSS, `html_for` (live for the build, static for the contact sheet), `js_for` (GSAP) and `sfx_for`.
2. Add the type to `scenes.PLATES`. If it is the usual type for a plate category, set it in `templates.TYPES` and in "Plate categories" in the reel-kit SKILL.md.
3. Colors and fonts only from the theme: `var(--paper|ink|accent|line|muted|dark|shadow)` and the families `Display`, `Body`, `Mono`.
4. Positions from `layout.py` so `validate` and the zone check see it. Passing: `reelkit validate` and `reelkit verify storyboard` show 0 errors on a reel that uses it, and the contact sheet matches the render frame for frame.

## A motion graphic

A new chart, list or diagram that any reel can fill with its own data. One-off pictures stay a `board` in that reel.

1. In `skills/reel-kit/motion/motion.js`: add `G['<id>']`. It draws the frame for any `seek(t)`, so the contact sheet and the render match. Colors and fonts come only from the theme variables.
2. In `skills/reel-kit/motion/catalog.json`: its name, group, category, `use_when`, `listen_for`, `not_when` (naming the closer fit), fields, item limits and an example. The agent chooses from this text.
3. In `reelkit/motion.py` → `_rules`: stop on data it can't draw honestly.
4. Add its row to `skills/reel-kit/references/motion.md`. Passing: `reelkit motion gallery` draws it with the fewest and the most items, and nothing is cut off.

## A caption style

In `skills/reel-kit/reelkit/captions.py`: add the style to `STYLES`, its defaults to `PER_STYLE`, its class to `CLS` and its rules to `CSS`. Its word animation goes in `skills/reel-kit/templates/captions.html`, keyed on `CFG.mode` (one template serves every style). Passing: `reelkit captions --preview` draws a strip for it and `reelkit verify captions` shows `0 failed`.

## An audio provider

1. In `audio.py`, add a branch to `_process(src, dst, provider, preset, target, length)` that turns the 48 kHz mono `src` into a processed WAV. The shared tail (fixed gain to the target, true-peak limiter, exact length) runs after it, so the provider must not change the length.
2. Add it to the `--provider` choices in `cli.py` and to the provider table in the reel-audio skill and [audio.md](audio.md).
3. API keys come from `core.secret(NAME)`: the environment, then `<workspace>/.reel-kit/.env`. Never print or log the value. Add the key as an optional item in `doctor.py`.
4. Passing: `reelkit verify audio` shows length change ≤ 1 frame and the voice at -14 ± 1 LUFS.

## A platform profile

1. Copy `skills/reel-kit/platforms/youtube-shorts.json` to `<name>.json`. Set `name`, `label`, `zones` (`[soft, hard]` px from each edge of 1080x1920: soft where the UI ends on most phones, hard where it ends on the largest) and a `notes` line per edge. Add `grid` (`w`, `h`, `note`) only when the profile page crops the cover.
2. Add short aliases to `ALIAS` in `layout.py`.
3. When it needs its own master or delivery name, see `PLATFORM_TAG` in `audio.py` and `_key` in `ingest.py`; otherwise it gets the Instagram master.
4. Add a row to the platforms table in [configuration.md](configuration.md#platforms) and `skills/talking-head/references/layout.md`. Passing: `reelkit sheet` draws its zones and `reelkit verify storyboard` checks against them.

## Bundled assets

- **SFX:** only with a license that allows redistribution (CC0, Pixabay, Mixkit). Peak-normalize to -15.7 dBFS, add it to `assets/sfx/library.json` with its role, and note the source in `skills/talking-head/references/sfx.md`.
- **Fonts:** SIL OFL or Apache only, with the license file next to the font.
