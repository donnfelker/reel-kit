# Questions at the stops

Every decision the user makes at a stop is asked with the **AskUserQuestion** tool, unless the user said to ask another way or the answer is already known. In a host without that tool, ask the same questions as a numbered list, one decision per number, with the same context.

## Rules

1. **Report first, then ask.** The stop message is the report (paths, numbers, what was cut, the checks) as plain text. Then the decisions go through AskUserQuestion. Never mix a decision into the report.
2. **One decision per question.** Never put two choices in one question (despeck is not part of the voice question; the CTA is not part of the hooks question).
3. **Up to 4 questions per call,** most important first. More decisions mean a second call after the first is answered.
4. **Every question explains itself.** Someone who has never used the kit should be able to answer it. Say what the choice changes in the finished reel, in plain words. Never use a kit name without its meaning: "Full", "Simple", "SM7B", "despeck", "pills", "plate", "A-roll", "B-roll", "cutout", "LUFS".
5. **Every option has a description** of what the user gets. Put the recommended or saved default first and add "(Recommended)" or "(your default)" to its label.
6. **Text answers** (title text, CTA keyword): offer 2 or 3 concrete suggestions pulled from the transcript as options; the user can type their own with "Other".
7. **Skip a question only when the answer is known:** the user already said it in this conversation, or a learning or a saved default (`profile.defaults`, never `"ask"`) settles it. Then say it in the report as one line of its own: "Voice EQ: on (your saved default). Say if you want it off."
8. **Things that don't apply get their own line in the report,** with the reason: "Despeck: not needed. It removes lint and white specks on dark clothing, and this shirt has none."
9. Write each answer where it belongs right away (`reel.json`, `scenes.json`, `profile.json` after a "make this my default"), and log a non-default choice in `learnings.md` if it corrects the kit.

## Stop 1 (A-cut) question bank

Ask in this order. Skip per rule 7. Typical first call: motion graphics, title style, title text, voice. Second call: the rest that apply.

| Header | Question (with context) | Options (label: description) | Ask when |
|---|---|---|---|
| Graphics | "How much on-screen graphics should this reel have?" | **Motion graphics (Full)**: animated cards, counters and diagrams that pop in on key lines, each with a whoosh or pop sound, plus captions and a title. More engaging, takes longer to build. / **Talking head only (Simple)**: just you, captions and a title card. Faster, cleaner. | always |
| Title | "Which title style?" | **Large intro title**: big text for the first 3 to 5 s, then it slides away (works as the hook and the thumbnail). / **Small pinned title**: a small card at the top for the whole reel (or until a time you pick). / **No title**: captions only. | always |
| Title text | "What should the title say? (exact words and capitalization)" | 2 or 3 suggestions from the transcript; "Other" to type it | a title style other than none |
| Voice | "Should the voice get the broadcast-mic EQ?" | **Yes, broadcast EQ**: makes a lav or phone mic sound closer to a studio mic like the Shure SM7B: fuller lows, less boxiness, softer harsh highs. / **No, keep it natural**: clean up noise and level it, no tone change. Play `review/voice-preview.wav` first (as recorded, natural, broadcast). | always (show the saved default first) |
| Caption position | "Where should the captions sit? (a preview strip shows each on your frame when one is made)" | **Lower (Recommended)**: just above the platform's caption and username area, under your face. / **Middle**: centered on the frame. / **Upper**: in the top third, under the title. / **Over the face**: across the face; bold, but it covers you. | no `layout.captions` saved in the style; writes `layout.captions.position` |
| Captions | "Which caption style?" | **Word-pop captions**: 2 or 3 words at a time in a rounded box, the word being said lights up in your accent color. / **One word at a time**: a single large white word, no box. / **Line**: a phrase on 1 or 2 lines in a box, like subtitles. / **Karaoke**: the phrase stays and each word lights up as you say it. (Run `$K captions --preview` and show `review/captions-<style>.png` so they choose by sight.) | no saved choice |
| Despeck | "White specks showed up on your dark shirt (lint or dust). Remove them?" | **Yes, clean them up**: finds tiny bright dots on dark fabric in every frame and paints them out; nothing else in the shot changes. / **No, leave it** | only if specks were seen on dark clothing; otherwise a report line (rule 8) |
| Color | "Color grade the video?" | **No grade (Recommended)**: keep the camera's color. / **Warm grade**: a little warmer and richer; you'll see a before/after first (grades can make skin look red). | no saved choice |
| Extra footage | "Add other footage over parts of the talk?" | **No, keep it on me**: only you on screen. / **B-roll**: cut away to clips, screenshots or photos that match what you're saying (you supply them). / **Cutout split**: you're cut out of the background and framed over the graphics. | no saved choice, or the transcript names things to show |
| Framing | "Your head sits at y <top> to <chin> (the title area starts at the top safe line, y 285 for Instagram). Should I move the video?" | **Leave it as shot (Recommended)**: you stay where you are; the title or cards may overlap your cap or chin on some frames. / **Move the video**: say how (shift down N px with the room stretched into the gap, or zoom and move up); I show a before/after still first. | only when the face is outside y 350 to 1100 or the title check fails the top slot; never move the video without a yes |
| Hooks | "Do you have hook recordings for this reel?" | **No hooks**: the reel opens with the first line you said. / **Yes, I recorded hooks**: separate short openers; I'll cut, rank and show them so you can pick one (or several versions). | always |
| CTA | "What should viewers comment (the call to action)?" | the keyword heard in the transcript, other candidates, "No CTA" | always, unless already said |
| Take | "Which take of <section> should I use?" | each kept or alternate take with its start time and first words | only when alternate full takes exist |

Approval of the cut itself is the first line of the stop message ("Approve the cut, or tell me what to change"), not a question in the bank; asking the options at the same time saves a round trip.

## Other stops

- **Stop 2 (Storyboard):** one question: "Approve the storyboard?" (**Approve and build** / **Change something**: say which frame). Open questions from `reel.json` → `questions` each become their own question with options.
- **Hook pick:** one question listing the ranked hooks (spoken line as the label, why it ranks there as the description); `multiSelect` when they may want several versions.
- **Stop 3 (Render and copy):** "Save any of these graphics as templates for future reels?" (`multiSelect`, one option per new graphic: "h1: listicle card, 'Write the hook first'"). "Any changes to the video or the copy?" (**Looks good** / **Change something**).
