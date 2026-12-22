# AGENTS.md

Guidelines for AI agents working in this repository.

## What this repo is

A Claude Code plugin marketplace with one plugin, `reel-kit`, at the repo root (`.claude-plugin/marketplace.json` lists `"source": "./"`). It turns raw talking-head clips into finished vertical reels. Skills are in `skills/`; the shared Python CLI is `skills/reel-kit/bin/reelkit`.

## The one rule: nothing personal in the plugin

The plugin must work for any creator. Each creator's name, design system, fonts, colors, voice, writing rules, publish setup, learnings and added SFX live in their state folder (`$REEL_KIT_HOME`, default `~/.config/reel-kit`), never in `skills/`.

- No creator names, brand color names, brand fonts, hostnames or API URLs in skills, references, templates or code.
- Worked examples are fine when they teach a technique; refer to "the creator" or "the user", never by name.
- A preference that came from one person's review is a default only if it's good for most creators. Otherwise it goes in that person's `learnings.md`.
- `scripts/private-terms.txt` lists terms that must never appear. Add to it when you remove a new one.

## Layout

```
.claude-plugin/{marketplace.json, plugin.json}
skills/<skill>/SKILL.md         required; frontmatter name matches the folder
skills/<skill>/references/      detail loaded on demand
skills/<skill>/scripts/         executable helpers
skills/talking-head/themes/     the bundled `clean` theme (schema for every theme)
skills/talking-head/assets/     bundled OFL fonts and SFX
skills/reel-kit/reelkit/        the CLI: core.py (paths, state, SFX lookup), cli.py (commands), one module per stage
skills/reel-kit/schemas/        JSON Schemas for the files the kit writes; keep them no stricter than the code
scripts/validate.py             run before every commit
tests/                          pytest; the media tests need ffmpeg and ffprobe
```

## Paths inside skills

- In SKILL.md and references, write plugin paths as `${CLAUDE_PLUGIN_ROOT}/skills/<skill>/...`. Never `~/.claude/skills/...` or an absolute path.
- Python finds its siblings from `__file__` (`core.KIT`, `core.THR`). Don't hard-code a plugin location.
- User state comes from `core.STATE` (env `REEL_KIT_HOME`, then `~/.config/reel-kit`, then the legacy `~/.config/talking-head-reel`).

## Commands

```sh
python3 scripts/validate.py                     # frontmatter, manifests, portability, private terms, Python syntax
python3 skills/reel-kit/bin/reelkit --help      # CLI loads
python3 -m pytest tests                         # needs pytest and jsonschema; skips the media tests without ffmpeg and ffprobe
REEL_KIT_HOME=$(mktemp -d) python3 skills/reel-kit/bin/reelkit themepreview clean   # render check with a clean state
```

Test changes with a throwaway `REEL_KIT_HOME` so your own profile isn't read or written.

## Adding to the kit

- **A plate type, caption style or check every video needs:** in `skills/reel-kit` (see its SKILL.md, "Adding to the kit"), not in a per-video script.
- **A new skill:** `skills/<name>/SKILL.md` with `name` and `description` (1 to 1024 chars, say what it does and when to use it). Add it to the routing table in `README.md` and to the plugin description in `.claude-plugin/marketplace.json`.
- **A bundled SFX:** only with a license that allows redistribution (CC0, Pixabay, Mixkit). Peak-normalize to -15.7 dBFS and note the source in `skills/talking-head/references/sfx.md`.
- **A bundled font:** SIL OFL or Apache only, with its license file next to it.

## Versioning

**Rule: every commit that changes anything users get (anything under `skills/`, `.claude-plugin/`, or the README install steps) bumps the version.** No exceptions for small fixes. Claude Code only picks up a change with `claude plugin update` when the version goes up, and installs are cached by version, so an unbumped change never reaches anyone. Bump in the same commit as the change, never in a catch-up commit later.

Bump both files, to the same x.y.z (the validator checks they match):
- `.claude-plugin/plugin.json` → `version`
- `.claude-plugin/marketplace.json` → `metadata.version`

Which part to bump:
- x: breaking changes (state folder layout, file formats, renamed skills)
- y: a new skill or command
- z: fixes and wording

Add a line to `CHANGELOG.md` in the same commit.

## Writing style for skills

- Direct and instructional. Short sentences. Tables for reference data, code blocks for commands.
- SKILL.md under 500 lines; move detail into `references/`.
- No em or en dashes mid-sentence. Plain words.
- Every check says what passing looks like (a number or a visible result), not "verify it looks right".
