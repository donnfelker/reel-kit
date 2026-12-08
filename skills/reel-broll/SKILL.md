---
name: reel-broll
description: Plan and bake B-roll for a talking-head reel: match each spoken claim to a clip, screenshot or photo, set the cut cadence (every 2 to 3 s), crop and pan horizontal or odd-size clips to 1080x1920, punch-ins on A-roll, phone-frame screenshots over blurred A-roll, quick montages - into one seekable picture track. Use when the user wants B-roll, cutaways, "show the workout here", or a B-roll versus plain comparison. Not for a new reel: /reel-kit:talking-head runs this stage as part of the whole flow.
---

# Reel B-roll

> Part of the `/reel-kit:talking-head` flow, which runs this skill at the right stage. For a new reel, start with `/reel-kit:talking-head`; use this skill directly only to redo this one part. `$STATE` is the user's state folder (`$K state` prints it). When you start this stage and when you stop for the user, write `reel.json` → `status` (`stage`, `waiting_on`, `updated`) so `/reel-kit:talking-head` can resume.

B-roll is an option, not a default: some creators love it on one reel and reject it on the next. Check `learnings.md`, and offer both a B-roll cut and a plain cut when it's unclear. `K=${CLAUDE_PLUGIN_ROOT}/skills/reel-kit/bin/reelkit`.

## Plan (in scenes.json, during reel-storyboard)

1. **List the claims** in `work/transcripts/acut.transcript.md`. Every claim gets a picture:
   - the clip the user named;
   - else the closest clip in `raw/`;
   - else a plate: a motion graphic that fits the claim (reel-storyboard step 3), a card or a counter.

   Make a claim-to-clip table and show it to the user with the contact sheet.
2. **Cadence:**
   - Change the picture every 2 to 3 s (a reel that worked ran 0.8 to 4.25 s, mean 2.55).
   - On talking-head stretches, alternate wide and `"zoom": 1.15` so the picture still changes, only if the user approved punch-ins (they move the subject); otherwise leave those stretches wide.
   - End on A-roll for the closing line.
3. **Full screen vs a card:** for Instagram Reels, full-bleed B-roll keeps the most motion on screen. Use a card window only when the user wants their face on screen throughout (that's the split layout in reel-cutout).
4. **Sources:** one entry per clip in `sources`, with a `vf` that fills 1080x1920.

   | Clip | `vf` |
   |---|---|
   | vertical 1080x1920 | `"null"` |
   | vertical, a different size (480x852) | `"scale=1080:1920:flags=lanczos"` |
   | vertical, crop in | `"scale=1728:3072,crop=1080:1920:788:640"` |
   | horizontal, pan | `"crop=608:1080:{x}:0,scale=1080:1920"` + scene `"pan": [450, 1250]` (monitor to face) |
   | anything (default) | cover-crop to center |

   Frame rates are normalized to 30 (a 29.35 fps phone clip is fine). `validate` fails when a scene needs more of a clip than it has.
5. **Screenshots:** use a `blur` scene, with a `phone` plate over it. `zoom_at` an anchor on the key word zooms the screen content.
6. **Photos:** use a `photo` scene with `"zoom": [1.0, 1.08]`. To "zoom out to show more of me", reverse it (`[1.10, 1.0]`).
7. **Montage:** 3 short scenes of about 0.8 s, each with `"montage": n`, so they get rising pops instead of whooshes. Close it with a card.

## Finding footage

When the claims need clips the user doesn't have, find them:
- Only clips whose license allows commercial use in videos: the Mixkit **Stock Video Free License** (a clip that offers a 1080p download; a clip under the "Restricted License" is personal use only at 720p and is never used), Pexels and Pixabay (their APIs need the user's free key in `.env`).
- Save them in `raw/broll/` with `raw/broll/SOURCES.json` (file, page URL, license), and list them at Stop 2 so the user can check them before posting.
- Pick by the line: a picture of the exact thing said beats a mood shot.
- **Real beats stock.** A window that shows the actual thing (the user's screenshots: the tool running, their dashboard, their logs) matches a reference far better than stock footage. Ask for them first. When the user can't capture one, mock a terminal with `$K termshot lines.txt --out raw/screens/x.png` (`$ ` prompt, `! ` red, `+ ` green, `~ ` dim, `* ` accent), using made-up values only (IPs from 192.0.2.x, 198.51.100.x, 203.0.113.x). Blur IPs, names and keys in real screenshots before using them.
- Mix the shapes so it doesn't look boxy: some clips in a `window`, some cutouts (`"frame": "cutout"`). Cut out a person from a still with `npx hyperframes remove-background`; for objects use transparent PNGs with a license that allows it (Microsoft Fluent Emoji 3D is MIT). Check each cutout on magenta before using it: a cutout whose source frame cut off arms or objects (hard straight edges on more than the bottom) is not used; a person cut straight across the waist gets `"fade": "bottom"`.

## Bake and check

```sh
$K validate && $K picture && $K sheet
```
- The sheet now shows real frames from `work/picture.mp4`. Look at every B-roll still: crop on the subject, nothing important past x 1020, no letterboxing.
- After the user approves at Stop 2, build and render (reel-build). The B-roll whooshes are placed automatically on cuts that no plate covers.

## Gotchas

- Keep the picture track in one baked file. Seeking six clips with mixed sizes and frame rates inside HyperFrames is unreliable.
- A claim with no picture breaks the brief. A line about walking the dog stays on A-roll until a dog-walk clip is added.
- `picture` rebakes `work/picture.mp4` only when scenes, band or source files changed, so running it again in reel-build is safe (`up to date` when nothing changed). To keep an old version, bake a new one with `--out work/picture-v2.mp4` and `$K build --video work/picture-v2.mp4`.
