---
name: reel-publish
description: Finish a reel for posting: write the Instagram/Facebook caption and YouTube title and description in the creator's voice, lint them against the writing rules and length limits, post or schedule it after review the way the user publishes (directly, through Postiz/Blotato/another scheduler, or by hand; asked once and saved), then log the project and its decisions in DECISIONS.md in the videos folder. Use when a reel is rendered and the user wants copy, to post it, or a record of what was decided. Not for a new reel: /reel-kit:talking-head runs this stage as part of the whole flow.
---

# Reel publish and decision record

> Part of the `/reel-kit:talking-head` flow, which runs this skill at the right stage. For a new reel, start with `/reel-kit:talking-head`; use this skill directly only to redo this one part. `$STATE` is the user's state folder (`$K state` prints it). When you start this stage and when you stop for the user, write `reel.json` → `status` (`stage`, `waiting_on`, `updated`) so `/reel-kit:talking-head` can resume.

`K=${CLAUDE_PLUGIN_ROOT}/skills/reel-kit/bin/reelkit`. Copy rules live in talking-head `references/stages.md`, Stage 13. This file is the order and the commands.

## 1. Copy

1. Load the profile's `voice_skill`, if set, and read its voice guide. If it's unset, write plainly in the creator's own words from the transcript, and offer once to save a voice skill or writing notes to the profile.
2. Write `instagram-caption.txt` from the final A-cut transcript and the storyboard, following the Stage 13 structure:
   - a hook line under 125 characters;
   - the problem;
   - one block per point;
   - any on-screen text, verbatim;
   - the CTA and a save/share line;
   - about 5 hashtags.

   The same text is the Facebook Page post.
3. Write `youtube.txt` with `TITLE` and `DESCRIPTION` sections:
   - **Title:** the user's words, or the pinned title, in Title Case, 100 characters max.
   - **Description:** `#Shorts` first in the hashtags when the reel is under 3 minutes.
4. Lint both files:
   ```sh
   $K lint instagram-caption.txt --limit 2200
   $K lint youtube.txt --limit 5000
   ```
   Fix every problem (dashes, banned words, length). No invented personal claims: say the creator did or built something only if they said so on camera or told you.
5. Copy the caption to the clipboard (`pbcopy` on macOS, `wl-copy` or `xclip -selection clipboard` on Linux), show both files, and stop. Users sometimes edit them by hand, so re-read them before posting.

## 2. Publish (only after the user confirms platforms and timing at Stop 4)

Ask with AskUserQuestion (talking-head `references/questions.md`, Stop 4): where (`multiSelect`, the profile's platforms) and when (post now, schedule, or post it myself).

Re-read both copy files first; the user may have edited them. The file to post is the final master (the `_sm7b_ig-master` MP4 if that's what shipped). Skip any platform the user says it's already on. Post now unless they asked for a time.

### 2a. How this user publishes (asked once, then remembered)

Read `$STATE/profile.json` → `publish`. If it's missing or `null`, ask once with AskUserQuestion, then **write the answer to `profile.publish` before going on** and tell the user it's saved (to change it later: "change how I publish", or edit `profile.json`).

| Choice | Saved as |
|---|---|
| **Claude posts it to each platform directly** (drives their signed-in browser) | `{"method": "direct"}` |
| **A scheduling tool** (Postiz, Blotato, Buffer or another) | `{"method": "scheduler", "tool": "<name>", "via": "mcp" \| "api" \| "cli", ...}` |
| **I'll post it myself** | `{"method": "manual"}` |

For a scheduling tool, ask how Claude reaches it and save that too:
- `via: mcp`: the MCP server name (`"mcp": "postiz"`).
- `via: api`: the API base URL (`"api"`) and the path to a file holding the key (`"key_file"`). Never ask for the key itself in chat and never write it into the profile.
- `via: cli`: the command name.

If the profile still has an old top-level `postiz` block, offer its URL and key file as the defaults when they pick Postiz.

### 2b. Check the connection (read-only, before uploading anything)

- **mcp:** ToolSearch for the server's tools and list its connected accounts.
- **api:** `test -f <key_file>` (no `2>` redirects to home paths), then one read-only call such as listing accounts.
- **cli:** `command -v <cli>` and its list-accounts command.
- **direct:** load the claude-in-chrome tools in one ToolSearch call (follow the claude-in-chrome skill), check the open tabs, and confirm the user is signed in to each platform.

Match the connected accounts to the requested platforms. If anything fails, say so in one line with what to fix, and do the **manual** handoff for this run. Don't switch to another method on your own.

### 2c. Post

- **Postiz:**
  1. Upload: `$K upload <final>.mp4` prints the hosted path. The Postiz MCP only takes URLs, so the kit posts the file to `<api>/public/v1/upload`. The key comes from `publish.key_file` (then the old `postiz.key_file`); it goes to curl on stdin and is never printed.
  2. ToolSearch `select:mcp__postiz__integrationList,mcp__postiz__integrationSchedulePostTool,mcp__postiz__postsListTool`, run `integrationList`, then `integrationSchedulePostTool` with one entry per platform: `type: "now"` unless a time was asked for, the caption as `<p>` paragraphs, `attachments: [{"path": <uploaded path>}]`. YouTube gets the `youtube.txt` title and description as a public Short.
  3. `postsListTool` to confirm it queued.
- **Any other scheduler (Blotato, Buffer, ...):** read its docs first (its MCP tool descriptions, or context7/web for the API), upload the MP4 the way it expects, and create one post per platform: Instagram and Facebook as Reels with `instagram-caption.txt`, YouTube as a public Short with `youtube.txt`. When it works, save the steps that worked to `profile.publish.notes` so the next run doesn't have to work them out again.
- **Direct:** per platform, in a new tab: Instagram (instagram.com, Create, Reel), the Facebook Page (Meta Business Suite, Reel), YouTube (studio.youtube.com, Upload; it becomes a Short when under 3 minutes). Upload the MP4 with `file_upload`, paste the copy, set the Reel/Short options, screenshot the filled form, then publish (the user already approved the post at the publish stop). If a page looks different from what you expect or a step fails twice, stop and ask. Don't keep retrying.
- **Manual:** show the file (`open -R <final>.mp4` on macOS, `xdg-open <folder>` on Linux), copy the caption (`pbcopy < instagram-caption.txt` on macOS, `wl-copy` or `xclip -selection clipboard` on Linux), print the YouTube title and description. Done.

### 2d. Report

Each post's status and link. Record `published` (method and links) in `projects.jsonl` (section 3).

## 3. Record

1. Append the project line to `$STATE/projects.jsonl`:
   - date, folder, title, preset, theme, captions, title slot;
   - options used, templates used and saved, length;
   - what changed after review, and where it was published.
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
4. Set `reel.json` → `status` to `{"stage": "done"}`.
5. Run the talking-head retro: if the same non-default choice was picked on 2 of the last 3 projects, propose making it the default.
