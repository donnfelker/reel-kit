# SFX

## The bundled set and its roles

In `assets/sfx/`, peak-normalized to -15.7 dBFS. `assets/sfx/library.json` lists each sound's role, trim and license line, and the **cues**: which sound the kit uses at each moment.

| Key | Role | Trim (dB) | Cue |
|---|---|---|---|
| w8 | transition | 0 | `transition_in`: a plate enters |
| w1 | transition | -1 | `transition_out`: a plate or the title leaves; a split window enters |
| w6 | transition | -2 | `transition_swap`: mid-plate change, phone zoom |
| w5, w2 | transition | -4, 0 | `transition_cut`: cuts into or out of B-roll, photo or blur (alternating) |
| pop0 to pop4 | pop | -5 | `pop`: one per item in a run, each a semitone higher; pop3 on a counter landing |
| typing | typing | -6 | `typing`: 0.95 s under typed text |

Roles with no bundled sound yet: `impact`, `riser`, `ding`, `ambience`. Growing the bundled set is not done yet; add sounds per user with `sfxadd` (below). The original source of the bundled files was not recorded, which matters before sharing them in a style pack.

**Swapping sounds:** `sfx_roles` in the profile or `reel.json` (a style pack sets the same key) maps a cue to a sound name, or a list for `pop` and `transition_cut`: `"sfx_roles": {"transition_in": "soft-whoosh", "pop": ["click1", "click2"]}`.

**Levels:** every sound plays at `voice − sfx_level + trim` (its loudest 400 ms against the voice's integrated loudness), never through the voice chain. Harsh sounds (clicks, pops, typing) carry a negative trim so they sit lower than whooshes.

## Where the events come from

- **Automatic** (`auto: true`): plate in and out, swaps, pops, typing, counter and motion graphic landings, B-roll cuts, the title's exit. `$K sheet` writes them into `scenes.json` → `sfx` with a `why`, lists them in `storyboard.md` (time, sound, why) and draws them as a track on the contact sheet. The user approves them at Stop 2 and the build uses that list as written. `$K sheet` rewrites the automatic entries each run and keeps manual ones.
- **Manual:** `{"t": "@done-0.05", "name": "ding"}` or `{"t": 12.4, "cue": "ding"}`, optional `"gain_db"`. Never dropped by the budget.
- **Turning one off:** `"sfx": false` on its plate, board item or scene, or `"title_sfx": false`, then `$K sheet` again. An edit to an automatic entry lasts only until the next `$K sheet`; to keep a changed sound, remove `"auto"` from it and turn its source off.
- **Budget:** at most `sfx_budget` (default 3) sounds in any 10 s; the pops and typing of one plate count once. Over budget, `$K build` drops plate and title exits first, then B-roll cut whooshes, and lists what it dropped. If it is still over, `$K verify build` fails with the time: turn a sound off there.
- `$K sfx` prints the list (kept and dropped) at any time.

Lookup order for a name, first match wins: the profile's `sfx_dir`, then `$STATE/sfx/` (sounds added with `sfxadd`), then the bundled set. A user file with a bundled name (`w1.wav`) replaces that sound for that user. `$K sfxlist` shows every name and where it comes from.

## When the set doesn't have the sound

Ask before adding a new kind of sound to a reel; the bundled whooshes and pops are the house style. When the user wants one (a ding on a checklist, a riser into the payoff, a camera shutter, a cash register), get it from a free library:

| Library | License (check the page at download time) | Notes |
|---|---|---|
| [Pixabay sound effects](https://pixabay.com/sound-effects/) | Pixabay Content License: free for commercial use, no attribution | The first place to look. No audio API; search the site, download the MP3. |
| [Mixkit](https://mixkit.co/free-sound-effects/) | Mixkit Sound Effects Free License: free for commercial use, no attribution | Short, clean UI and transition sounds. |
| [Freesound](https://freesound.org) | per sound: filter to **CC0**; CC-BY needs a credit line; skip CC-BY-NC for anything commercial | Has an API (`https://freesound.org/apiv2/`, needs the user's own key). |
| [Sonniss GDC bundles](https://sonniss.com/gameaudiogdc) | royalty-free, commercial use allowed | Big archives; good for risers and impacts. |
| [Zapsplat](https://www.zapsplat.com) | free tier needs attribution | Use only if the user is fine with a credit line. |

Don't use the BBC Sound Effects archive for posted reels: its free license is non-commercial.

Steps:
1. Search with the words for the sound and its length ("short whoosh", "ui pop", "notification ding"). Prefer files under 1.5 s with a clean start.
2. Download it into `work/sfx-src/` in the video folder. If the site needs a click-through or sign-in, give the user the link and ask them to drop the file there.
3. Add it to the user's library, trimmed and normalized:
   ```sh
   $K sfxadd work/sfx-src/ding.mp3 ding --to 0.6 --role ding --trim -3 --source "https://pixabay.com/sound-effects/<page> (Pixabay Content License)"
   ```
   It writes `$STATE/sfx/ding.wav` at -15.7 dBFS peak, logs the source and license in `$STATE/sfx/SOURCES.md`, and records the role and trim in `$STATE/sfx/library.json`. A role with no sound yet (ding, riser, impact, ambience) now uses it. Every later reel can use it.
4. Use it in `scenes.json`: `"sfx": [{"t": "@done-0.05", "name": "ding"}]` or `{"t": "@done-0.05", "cue": "ding"}`.
5. `$K verify master` checks it like any other sound: audible, and under the voice by its margin.

Pitched pops: one pop sample pitched with `asetrate=44100*{1, 1.0595, 1.1225, 1.1892, 1.2599},aresample=48000`, then `sfxadd` each.
