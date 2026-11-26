---
name: reel-publish
description: Finish a reel for posting by hand: write the Instagram/Facebook caption and YouTube title and description in the creator's voice, lint them against the writing rules and length limits, hand over the final MP4 and copy, then log the project and its decisions in DECISIONS.md in the videos folder. The kit does not post or schedule; the user posts the files in final/. Use when a reel is rendered and the user wants copy or a record of what was decided. Not for a new reel: /reel-kit:talking-head runs this stage as part of the whole flow.
---

# Reel copy, handoff and decision record

> Part of the `/reel-kit:talking-head` flow, which runs this skill at the right stage. For a new reel, start with `/reel-kit:talking-head`; use this skill directly only to redo this one part. `$STATE` is the user's state folder (`$K state` prints it). When you start this stage and when you stop for the user, write `reel.json` → `status` (`stage`, `waiting_on`, `updated`) so `/reel-kit:talking-head` can resume.

`K=${CLAUDE_PLUGIN_ROOT}/skills/reel-kit/bin/reelkit`. Copy rules live in talking-head `references/stages.md`, Stage 13. This file is the order and the commands.

## 1. Copy

1. Load the profile's `voice_skill`, if set, and read its voice guide. If it's unset, write plainly in the creator's own words from the transcript, and offer once to save a voice skill or writing notes to the profile.
2. Write `final/<slug>-instagram.txt` (`slug` from `reel.json`) from the final A-cut transcript and the storyboard, following the Stage 13 structure:
   - a hook line under 125 characters;
   - the problem;
   - one block per point;
   - any on-screen text, verbatim;
   - the CTA and a save/share line;
   - about 5 hashtags.

   The same text is the Facebook Page post.
3. Write `final/<slug>-youtube.txt` with `TITLE` and `DESCRIPTION` sections:
   - **Title:** the user's words, or the pinned title, in Title Case, 100 characters max.
   - **Description:** `#Shorts` first in the hashtags when the reel is under 3 minutes.
   When TikTok is a platform, also write `final/<slug>-tiktok.txt`: the Instagram caption trimmed to 2,200 characters, 3 to 5 hashtags.
4. Lint the files:
   ```sh
   $K lint final/<slug>-instagram.txt --limit 2200
   $K lint final/<slug>-youtube.txt --limit 5000
   $K lint final/<slug>-tiktok.txt --limit 2200   # when TikTok is a platform
   ```
   Fix every problem (dashes, banned words, length). No invented personal claims: say the creator did or built something only if they said so on camera or told you.
5. Copy the caption to the clipboard (`$K clip final/<slug>-instagram.txt`; works on macOS, Windows and Linux), show both files, and stop. Users sometimes edit them by hand, so re-read them before the handoff.

## 2. Hand off

The kit does not post or schedule. The run ends with files the user posts by hand.

1. Re-read both copy files; the user may have edited them.
2. `$K deliver`. It copies the newest master, the copy files, the SRT and thumbnails into `final/<slug>-*`, moves an earlier delivery to `final/versions/v<n>/` and writes `final/README.md`. Then `$K verify deliver`. Passing: `0 failed` (each platform has its `.mp4` and `.txt`, each `.mp4` meets loudness, true peak, length and resolution).
3. Show the final MP4 (`$K reveal final/<slug>-instagram.mp4`).
4. Copy the caption to the clipboard (`$K clip final/<slug>-instagram.txt`) and print the YouTube title and description.
5. One line on where each file goes: Instagram and Facebook as a Reel with `<slug>-instagram.txt`, YouTube as a Short (under 3 minutes) with `<slug>-youtube.txt`. Once posted, fill in the Posted lines of `final/README.md`.

Passing: the user has the MP4 path and both copy files in one message. Go straight on to section 3.

## 3. Record

1. Append the project line to `$STATE/projects.jsonl`:
   - date, folder, title, preset, theme, captions, title slot;
   - options used, templates used and saved, length;
   - what changed after review.
2. Add a section for the video at the top of `<videos_root>/DECISIONS.md` (profile `videos_root`), newest first. Number the decisions (D1, D2...); each says what was decided, why (quote the user where possible) and which files it touched. Cover:
   - takes and retakes, and A-cut choices;
   - versions compared;
   - B-roll and plate choices;
   - title placement;
   - captions;
   - audio;
   - post copy.

   Run `$K lint <videos_root>/DECISIONS.md` afterward.
3. Make sure every correction from this run is in `$STATE/learnings.md` (talking-head, Learning loop); add any that were missed.
4. Set `reel.json` → `status` to `{"stage": "done", "end": "final"}` (the run ends as files in `final/`; `draft` and `scheduled` need uploading, which the kit doesn't do). If the reel's style is unconfirmed and the user approved the reel, run `$K style confirm <name>`.
5. Run the talking-head retro: if the same non-default choice was picked on 2 of the last 3 projects, propose making it the default.
