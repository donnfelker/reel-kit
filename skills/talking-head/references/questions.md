# Questions at the stops

Every decision the user makes at a stop is asked with the **AskUserQuestion** tool, unless the user said to ask another way or the answer is already known. In a host without that tool, ask the same questions as a numbered list, one decision per number, with the same context.

## Rules

1. **Report first, then ask.** The stop message is the report (paths, numbers, what was cut, the checks) as plain text. Then the decisions go through AskUserQuestion. Never mix a decision into the report.
2. **One decision per question.** Never put two choices in one question (despeck is not part of the voice question; the CTA is not part of the hooks question).
3. **Up to 4 questions per call,** most important first. More decisions mean a second call after the first is answered.
4. **Every question explains itself.** Someone who has never used the kit should be able to answer it. Say what the choice changes in the finished reel, in plain words. Never use a kit name without its meaning: "Full", "Simple", "SM7B", "despeck", "pills", "plate", "A-roll", "B-roll", "cutout", "LUFS".
5. **Every option has a description** of what the user gets. Put the recommended or saved default first and add "(Recommended)" or "(your default)" to its label.
6. **Text answers** (title text, CTA keyword): offer 2 or 3 concrete suggestions pulled from the transcript as options; the user can type their own with "Other".
7. **Skip a question only when the answer is known:** the user already said it in this conversation, or the style, a learning or a saved default (`profile.defaults`, never `"ask"`) settles it. Then say it in the report as one line of its own: "Voice EQ: on (your saved default). Say if you want it off."
8. **Things that don't apply get their own line in the report,** with the reason: "Despeck: not needed. It removes lint and white specks on dark clothing, and this shirt has none."
9. Write each answer where it belongs right away (`reel.json`, `scenes.json`, `profile.json` after a "make this my default"), and log a non-default choice in `learnings.md` if it corrects the kit.

## Brief (only when there is no confirmed style)

A **style** is the brief's answers, saved in `$STATE/styles/<name>/style.json` (`$K style show`). The workspace profile names `default_style`. With a confirmed default style, the brief is skipped and nothing is asked before the A-cut: every answer below comes from the style, and each is one report line at Stop 1 ("Captions: word-pop, lower (your style)").

Without one, ask the brief once, before the A-cut, in this order (up to 4 per call). Then save it:
```sh
$K style new <name>                 # bundled defaults plus the profile's older keys; edit style.json with the answers
$K style default <name>             # when the workspace has no default style yet
```
Set `"style": "<name>"` in `reel.json`. The style stays `confirmed: false` until the user approves the first reel made with it at Stop 3; then run `$K style confirm <name>`. A second look for the same workspace (a client's other brand, say) is `$K style new <name> --from <name>` with only the changed answers asked.

| Header | Question (with context) | Options (label: description) | Writes |
|---|---|---|---|
| Goal | "What are reels in this style for?" | **Teach**: explain how to do something. / **Sell**: lead to an offer or a link. / **Story**: a personal story or opinion. | `goal` |
| Audience | "Who is watching?" | 2 or 3 guesses from the transcript or the profile; "Other" to type it | `audience` |
| CTA | "What should every reel ask viewers to do? (the same line every reel)" | the keyword heard in the transcript, "Follow for more", "No CTA" | `cta` |
| Platforms | "Where will you post these?" (`multiSelect`) | **Instagram Reels** / **TikTok** / **YouTube Shorts** / **Facebook Reels**: each sets a master and its copy (the safe zone is Instagram's unless `safe_zone` says otherwise) | `platforms` |
| Graphics | "How much on-screen graphics should these reels have?" | **Motion graphics (Full)**: animated charts, lists, numbers and diagrams that come in on key lines, each with a whoosh or pop sound, plus captions and a title. More engaging, takes longer to build. / **Talking head only (Simple)**: just you, captions and a title card. Faster, cleaner. | `motion`: `full` or `talking-head` |
| Extra footage | "Add other footage over parts of the talk?" | **Offer it when it fits**: I suggest B-roll (clips, screenshots or photos you supply) where the transcript names something to show. / **Never**: only you on screen. / **Cutout split**: you're cut out of the background and framed over the graphics. | `broll`: `offer`, `none` or `cutout` |
| Hooks | "Should reels open with a hook?" | **Yes, from a hooks recording when I have one, else cut from the body**: I pick 2 or 3 strong lines you said and show them as cold opens; a body hook is heard twice. / **No hooks**: the reel opens with the first line. | `hooks`: `offer` or `none` |
| Title | "Which title style?" | **Large intro title**: big text for the first 3 to 5 s, then it slides away (works as the hook and the thumbnail). / **Small pinned title**: a small card at the top for the whole reel. / **No title**: captions only. | `title_style` |
| Caption position | "Where should the captions sit? (a preview strip shows each on your frame when one is made)" | **Lower (Recommended)**: just above the platform's caption and username area, under your face. / **Middle**: centered on the frame. / **Upper**: in the top third, under the title. / **Over the face**: across the face; bold, but it covers you. | `layout.captions.position` |
| Captions | "Which caption style?" | **Word-pop captions**: 2 or 3 words at a time in a rounded box, the word being said lights up in your accent color. / **One word at a time**: a single large white word, no box. / **Line**: a phrase on 1 or 2 lines in a box, like subtitles. / **Karaoke**: the phrase stays and each word lights up as you say it. | `captions.style` |
| Sound effects | "How loud should the sound effects be?" | **Standard (Recommended)**: a whoosh or pop you notice, 15 dB under your voice. / **Subtle**: 20 dB under. / **Punchy**: 10 dB under. / **None**: no sound effects. | `sfx_level` |
| Music | "Music under your voice?" | **No music**: voice and sound effects only. / **Yes, I have a track**: give the file; it sits 22 dB under your voice and dips while you talk. | `music`: false or the file path |
| Thumbnail | "How should the cover and thumbnail be made?" | **Match a reference style you have**: a link, a screenshot or a saved thumbnail style; I copy its text size, placement and treatment. / **Pick a frame from this video and add title text**: I show 3 frames where you look at the camera. / **No thumbnail**: you set it on the platform. A saved thumbnail style is offered first when one exists. | `thumbnail` |
| Reference | "Is there a reel whose look you want to match? (optional)" | **No** / **Yes**: paste a link or a file path; run `/reel-kit:reel-reference` on it, which builds this style from it | `reference` |

The voice preset is not in the brief: it's asked at Stop 1 with the preview, and the answer is saved to the style's `audio.preset`.

## Stop 1 (A-cut) question bank

Stop 1 is: approve the cut, pick the take, hear the voice chain. Ask only these, in this order. Skip per rule 7.

| Header | Question (with context) | Options (label: description) | Ask when |
|---|---|---|---|
| Take | "Which take of <section> should I use?" | each kept or alternate take with its start time and first words | only when alternate full takes exist |
| Voice | "Should the voice get the broadcast-mic EQ?" | **Yes, broadcast EQ**: makes a lav or phone mic sound closer to a studio mic like the Shure SM7B: fuller lows, less boxiness, softer harsh highs. / **No, keep it natural**: clean up noise and level it, no tone change. Play `review/voice-preview.wav` first (as recorded, natural, broadcast). | no `audio.preset` in the style (show the saved one first) |
| Despeck | "White specks showed up on your dark shirt (lint or dust). Remove them?" | **Yes, clean them up**: finds tiny bright dots on dark fabric in every frame and paints them out; nothing else in the shot changes. / **No, leave it** | only if specks were seen on dark clothing; otherwise a report line (rule 8) |
| Color | "Color grade the video?" | **No grade (Recommended)**: keep the camera's color. / **Warm grade**: a little warmer and richer; you'll see a before/after first (grades can make skin look red). | only when the user asked about color, or a learning says to offer it |
| Framing | "Your head sits at y <top> to <chin> (the title area starts at the top safe line, y 150). Should I move the video?" | **Leave it as shot (Recommended)**: you stay where you are; the title or cards may overlap your cap or chin on some frames. / **Move the video**: say how (shift down N px with the room stretched into the gap, or zoom and move up); I show a before/after still first. | only when the face is outside y 350 to 1100 or the title check fails the top slot; never move the video without a yes |

Approval of the cut itself is the first line of the stop message ("Approve the cut, or tell me what to change"), not a question in the bank.

## Motion graphics library (the `templates` stage, after Stop 1)

Ask once per style, only with the Full preset and no `motion_library` in the style. Skip it when the user already named a library or a video they like. First look at `motion_libraries` in `$K state`: each saved one becomes an option ("Use <name>: <n> graphics, <fonts>").

| Header | Question (with context) | Options (label: description) | Writes |
|---|---|---|---|
| Graphics set | "Where should your motion graphics come from? (the charts, lists and numbers that come in while you talk)" | **Use the ready-made ones**: 30 graphics in your fonts and colors. Nothing to set up. / **Make my own set**: show me a video whose graphics you like. I copy a few, we change them into your style, then I build 50 you can use in every reel. You can finish this reel with the ready-made ones first. / **I already have my own**: tell me where the files are. | `motion_library`: `builtin` or the library's name (`$K motion use <name> --style <style>`) |

"Make my own set" and "I already have my own" run `/reel-kit:reel-motion-library`. When the user wants this reel first, build it with the ready-made set, leave `motion_library` unset, and ask again on the next reel.

## Other stops

- **Stop 2 (Storyboard):** the title text and the hook are proposed from the transcript and approved here, with the storyboard. "What should the title say? (exact words and capitalization)": the proposed title first, then 1 or 2 more from the transcript; "Other" to type it (skip when the title style is none). "Which hook opens the reel?": the proposed hook first, the others, and **No hook** (only when the style's `hooks` is `offer`). Then "Approve the storyboard?" (**Approve and build** / **Change something**: say which frame). Open questions from `reel.json` → `questions` each become their own question with options.
- **Hooks:** the hook question at Stop 2 lists the ranked hooks (spoken line as the label, why it ranks there as the description, "cut from the body" on a body hook); `multiSelect` when they may want several versions.
- **Stop 3 (Render and copy):** "Save any of these graphics as templates for future reels?" (`multiSelect`, one option per new graphic: "h1: listicle card, 'Write the hook first'"). "Any changes to the video or the copy?" (**Looks good** / **Change something**). When the reel's style is unconfirmed, "Looks good" also confirms it (`$K style confirm <name>`): say in the report that later reels in this style ask nothing before the A-cut.
