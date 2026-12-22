# Stages

Every stage reads named files and writes named files, so any stage runs alone once its inputs exist. `/reel-kit:talking-head` only chains them. Run commands from the video folder (the one with `reel.json`). `reelkit` is `skills/reel-kit/bin/reelkit`; paths come from `core.LAYOUT`.

Each stage ends with `reelkit verify <stage>`. It writes `review/checks-<stage>.json` (value, target, pass per row), prints the table and exits 1 on a failure. Passing looks like `0 failed`. A row that can't run yet is listed as skipped with the reason.

## Contracts

| Stage | Skill | Command | Reads | Writes | Verify |
|---|---|---|---|---|---|
| ingest | talking-head | `reelkit new <clip>` | a clip | `<videos_root>/<YYYYMMDD-slug>/`, `raw/<clip>`, `reel.json` | `ingest` |
| reference (optional) | reel-reference | `reelkit reference <url or file>` | a reel to match | `work/reference/<name>/reference.json`, `review/reference-<name>-<n>.png`, a style's `pacing` | |
| brief (new style only) | talking-head | `reelkit style new <name>` | profile | `$STATE/styles/<name>/style.json` | |
| acut | reel-acut | `reelkit transcribe`, `reelkit paragraphs --retranscribe --draft`, `reelkit acut` | `raw/*`, `work/keep_config.json` | `work/acut.mp4` and `.wav`, `work/acut-norm.mp4` and `.wav`, `work/acut.keep.json`, `work/transcripts/acut.words.json` | `acut` |
| audio | reel-audio | `reelkit voice` | `work/acut-norm.wav`, `audio` settings | `work/audio/voice.wav` | `audio` |
| captions | reel-captions | `reelkit captions` | `work/transcripts/acut.words.json`, `word_fixes`, caption settings, layout | `work/captions/captions.json`, `work/captions/<slug>.srt`, `final/<slug>.srt` (until the first delivery) | `captions` |
| storyboard | reel-storyboard | `reelkit titlecheck`, `reelkit sfx --write`, `reelkit validate`, `reelkit sheet` | `reel.json`, A-cut, transcript, style | `work/scenes.json`, `review/contact-sheet.png`, `review/storyboard.md` | `storyboard` |
| build | reel-build | `reelkit picture`, `reelkit build` | `work/scenes.json`, `work/audio/voice.wav`, `work/captions/captions.json` | `work/picture.mp4`, `work/project/` (with `build.json`), `work/audio/sfx.wav`, `work/audio/music.wav` | `build` |
| render, mix, master | reel-build, reel-audio | `reelkit render --name <slug>_<theme>` | `work/project/`, the stems | `work/renders/picture_<ts>.mp4` and `.json`, `mix_<ts>.wav`, `<name>_ig-master_<ts>.mp4` and `.wav` (plus `_yt-master_`), `review/<name>_grid_<ts>.png` | `master`, `render` |
| thumbnail | reel-thumbnail | `reelkit thumbnail candidates`, `reelkit thumbnail make --frame <s>` | A-cut, `thumbnail` option, theme | `review/thumbnail-candidates.png`, `work/thumbnail/`, `final/<slug>-cover.jpg`, `final/<slug>-thumb.jpg` (YouTube) | `thumbnail` |
| copy | reel-publish | `reelkit lint <file>` | transcript, storyboard, `writing_rules` | `final/<slug>-instagram.txt`, `final/<slug>-youtube.txt` | |
| deliver | reel-publish | `reelkit deliver` | masters, copy, SRT, thumbnails | `final/` (below), earlier delivery in `final/versions/v<n>/` | `deliver` |
| record | reel-publish | | `reel.json` | `$STATE/projects.jsonl`, `DECISIONS.md` in the videos folder, `$STATE/learnings.md` | |

`skills/reel-kit/schemas/` has a JSON Schema for `reel.json`, `acut.keep.json`, `scenes.json`, `build.json` and `picture_<ts>.json`.

`reel.json` `status` holds where the run is (`{"stage", "waiting_on", "updated"}`), so any stage can resume. A run ends with `{"stage": "done", "end": "final"}`.

## Video folder

```
<videos_root>/<YYYYMMDD-slug>/
  reel.json          state, brief, status
  raw/               the original clip(s)
  work/              transcripts/ audio/ cutout/ captions/ project/ renders/ storyboard/ reference/ thumbnail/
                     keep_config.json, acut.mp4 + .wav, acut-norm.mp4 + .wav, picture.mp4, scenes.json
  review/            what the stops show: contact sheet, storyboard.md, frame grids, previews, checks-<stage>.json
  final/             <slug>-instagram.mp4 + .txt, <slug>-youtube.mp4 + .txt, <slug>.srt,
                     <slug>-cover.jpg, <slug>-thumb.jpg, README.md, versions/
```

Facebook posts the Instagram files. A folder made before 2.0 (`storyboard/`, `project/` or `transcripts/` at the top) works after `reelkit migrate`, which records the old paths in `reel.json` and moves nothing.

## Verify checks

| Stage | Row | Passing | Level |
|---|---|---|---|
| ingest | each raw clip present, size | same bytes as recorded | essential |
| | SHA-256 | matches the recorded hash | full |
| | video and audio streams | both | essential |
| acut | A-cut file | present | essential |
| | word diff: missing words | 0 | essential |
| | tail after last word | 0.05 to 0.5 s | essential |
| | longest kept pause | 0.6 ± 0.05 s | full |
| | black frames, frozen frames | 0 spans (black ≥ 0.1 s, frozen ≥ 1 s) | full |
| | last frame not black | luma ≥ 20 | essential |
| | audio ≤ video length | true | essential |
| captions | captions.json | present | essential |
| | groups over max_words | 0 | essential |
| | timings in order, no overlap | 0 out of order | essential |
| | groups inside the A-cut | all | essential |
| | captions match the transcript | 0 word errors | essential |
| | `<slug>.srt` | one cue per group (when `delivery` writes it) | essential |
| audio | length change vs A-cut | ≤ 1 frame (0.033 s) | essential |
| | voice loudness | -14 ± 1 LUFS | full |
| | noise floor in pauses | ≤ -55 dBFS | full |
| | sample peak | < 0 dBFS | full |
| storyboard | validate errors | 0 | essential |
| | title clears the head (titlecheck) | inside a passing slot | full |
| | contact sheet, storyboard.md | present, newer than scenes.json | essential |
| | elements inside the platforms' safe zones | 0 outside | essential |
| | zone overlap | 0 | essential |
| | opener: the picture changes early | a plate, B-roll, punch-in or intro title by `opener_within` (3 s); with the style's `opener` set, the first plate uses that template. Without `opener` a miss is reported as skipped (advice), never a failure | essential |
| build | build.json | present, newer than scenes.json | essential |
| | plates built vs scenes.json | all | essential |
| | missing local assets | 0 | essential |
| | SFX count | ≤ 3 per 10 s (`sfx_budget`) | essential |
| | HyperFrames check errors | 0 | full |
| master | integrated loudness | -14 ± 0.5 LUFS | final |
| | true peak | ≤ -1.0 dBTP | final |
| | length | build length ± 0.15 s, ≤ 180 s | final |
| | resolution | 1080x1920 at 30 fps | final |
| | every SFX audible | ≥ 10 dB over the residue | full |
| | every SFX under the voice | placed margin ± 3 dB | full |
| render | the four final-file rows above | as above | final |
| | frame count | duration × 30 ± 1 | essential |
| | black frames, frozen frames | 0 spans (frozen ≥ 2 s) | full |
| | last frame not black, audio ≤ video | as in acut | essential |
| | captions match the transcript | 0 word errors (when burned in) | essential |
| thumbnail | thumbnail.json, cover and thumb sizes | present; 1080x1920 and 1280x720 | final |
| | text height at 200 px wide | ≥ 12 px | essential |
| | cover text inside the grid crop | inside | essential |
| | contrast per text and color pair | ≥ 4.5:1 | essential |
| deliver | final/README.md, each platform's MP4 | present | final |
| | each MP4's final-file rows | as in master | final |
| | each platform's `.txt`, the SRT, cover and thumb | present | essential |

Levels: `full` runs every row, `essential` skips the `full` rows, `off` keeps only the `final` rows. Set with `checks` ([configuration.md](configuration.md#checks)). Each file is decoded once per verify, so a stage takes a few seconds on a 60 s reel.
