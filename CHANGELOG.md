# Changelog

## 1.2.0 (2026-11-14)

- Title styles: `none`, `pinned`, or a large `intro` title for the first 3 to 5 s with an exit and a whoosh; captions wait for it; `titlecheck` sizes the card from reel.json and adds a chest slot.
- Plate templates: `reelkit template save/list/show/categories`; the storyboard classifies and reuses them, Stop 3 offers to save new ones.
- No-skip checklist and a saved-state table in talking-head; stage skills write resume status.
- Whisper fallback to openai-whisper off Apple Silicon.
- Fixed: `reelkit qa` crashed (read the wrong argument).

## 1.0.0 (2026-11-14)

First release as a plugin.

- `talking-head` (was `talking-head-reel`) and the stage skills `reel-acut`, `reel-storyboard`, `reel-build`, `reel-broll`, `reel-cutout`, `reel-audio`, `reel-publish` and the `reel-kit` library, moved from personal skills into one plugin.
- New `reel-design-system`: use an existing design system (skill, brand guide, site) or build one from screenshots, preview it on the creator's footage, save it once, export or import it for a team.
- State folder is now `$REEL_KIT_HOME` (default `~/.config/reel-kit`); `~/.config/talking-head-reel` is still read when it's the only one.
- New CLI commands: `themepreview`, `sfxadd`, `sfxlist`, `state`.
- SFX lookup: profile `sfx_dir`, then `$REEL_KIT_HOME/sfx`, then the bundled set. Free-library sources and licenses documented.
- Copy lint reads the creator's `writing_rules` from the profile instead of a hard-coded list.
- Chrome is found on macOS or Linux, or set with `CHROME`.
- Removed every creator-specific name, color and font from skills and templates; `scripts/validate.py` blocks them from coming back.
