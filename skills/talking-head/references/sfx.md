# SFX

## The bundled set (use these first)

In `assets/sfx/`, peak-normalized to -15.7 dBFS. The build copies what it uses into `work/project/assets/sfx/` and plays it at `data-volume="1"`.

| Key | File | Use |
|---|---|---|
| w1, w2, w5, w6, w8 | `assets/sfx/w{1,2,5,6,8}.wav` | whooshes: plate in/out; w6 for mid-card swaps |
| pop0 to pop4 | `assets/sfx/pop{0..4}.wav` | one per item in a run, each a semitone higher |
| typing | `assets/sfx/typing.wav` (0.95 s) | while text types on screen |

Lookup order, first match wins: the profile's `sfx_dir`, then `$STATE/sfx/` (sounds added with `sfxadd`), then the bundled set. A user file with a bundled name (`w1.wav`) replaces that sound for that user. `$K sfxlist` shows every name and where it comes from.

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
   $K sfxadd work/sfx-src/ding.mp3 ding --to 0.6 --source "https://pixabay.com/sound-effects/<page> (Pixabay Content License)"
   ```
   It writes `$STATE/sfx/ding.wav` at -15.7 dBFS peak and logs the source and license in `$STATE/sfx/SOURCES.md`. Every later reel can use it.
4. Use it by name in `scenes.json`: `"sfx": [{"t": "@done-0.05", "name": "ding"}]`.
5. Run the SFX audibility check after the render (reel-build) like any other sound.

Pitched pops: one pop sample pitched with `asetrate=44100*{1, 1.0595, 1.1225, 1.1892, 1.2599},aresample=48000`, then `sfxadd` each.
