# Pitfalls

| Symptom | Fix |
|---|---|
| Frozen frames | Re-encode the source with `-g 30` (a-roll and cutout webm) |
| `multiple_root_compositions` | One root `index.html`; one alpha render, cut with ffmpeg |
| `--start/--end` ignored | Only works with mp4; render the whole mov and cut |
| zsh loop doesn't split | `${=p}` or python |
| dcg blocks `rm -rf` / `mv` prompts | Write new timestamped files; hand deletes to the user |
| `&#x27;` in Remotion captions | `html.unescape` the spec and `reel-data.json` |
| Black gap after cold open | Wipe over clip end; H = clip length |
| Caption spacing collapses | Scale 1.06, gap 24 px |
| Player shows old render | Timestamped filenames |
| Thumbnail lacks hook | Card visible at t=0 |
| Styling lost on hook swap | `rehook_hf.py`, not `make_hf_variant.py` |
| Head breaks out at different heights | Offset hook clip by head-height difference |
| Stale plates-only `.mov` | Re-render after any card move |
| `remove-background` is slow | Run once per source, start it early |
| Pinned title cuts into the hair | Don't push it above y 220 to clear the head (it lands under the iPhone cutout); run the title placement check and use its slot, usually bottom when the creator leans in |
| Title hidden by the iPhone cutout | It was above the y 220 safe line; the placement check enforces it |
| White outline title eats the letters | Don't use a heavy text stroke; use a solid paper card |
| Last frame shows the creator reaching for the camera | Tail check (Stage 2, step 5; `tail_s` in the `reelkit acut` report) |
| Two-pass loudnorm finds no JSON | `-loglevel error` hides the JSON; measure with `-nostats` and the default log level |
| dcg blocks a read-only check | It flags `2>` to home paths; use `test -d` / `command -v` |
| Despeck wipes seams or the mic | Add the flatness and isolation tests; preview the mask first |
| Grade looks too red | Default is no grade; get an A/B approval before baking |

