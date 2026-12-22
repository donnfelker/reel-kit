# Contributing

1. Branch from `main`.
2. Make the change. Test it on a real clip with a throwaway state folder:
   ```sh
   export REEL_KIT_HOME=$(mktemp -d)
   ```
3. Run `python3 scripts/validate.py` and `python3 -m pytest tests` (needs `pytest`, `jsonschema`, ffmpeg and ffprobe). Both must pass, with no skipped tests.
4. Bump the version in `.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json` (see AGENTS.md, Versioning) and add a line to `CHANGELOG.md`.
5. Open a PR that says what changed, why, and which reel you tested it on (length, preset, what you checked).

## What makes a good change

- **A fix from a real reel.** If a render needed a manual fix, put the fix in the kit so the next reel doesn't need it.
- **A default that's good for most creators.** One creator's taste goes in their `learnings.md`, not here.
- **No personal data.** Names, brand colors, fonts, hosts and keys never go in the repo (AGENTS.md, "The one rule").

## Reporting a problem

Open an issue with: the command or stage, what you expected, what happened (the error or a frame grab), and `reelkit state` output with any private values removed.
