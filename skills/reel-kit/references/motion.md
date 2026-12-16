# Choosing a motion graphic

The kit has ready-made motion graphics: charts, lists, numbers, steps and comparisons. Each takes the reel's own words and numbers, lands each part on a spoken word, and draws in the user's theme. They are a starting set, not a limit: saved templates come first, and a `board` covers anything no graphic fits.

**When the user has their own library** (`motion_library` in the style, the profile or `reel.json`), `$K motion list` shows that library's graphics and the table below doesn't apply. Choose the same way, from its `use_when`, `listen_for` and `not_when`. Everything else on this page (thin data, timing, how many, checks) holds for both. Making or changing a library: `/reel-kit:reel-motion-library`.

`K=${CLAUDE_PLUGIN_ROOT}/skills/reel-kit/bin/reelkit`. Run from the video folder.

```sh
$K motion list [--group g] [--category c]   # name, what it shows, when to use it, phrases to listen for, when not to
$K motion show <graphic>                    # its fields, limits and an example plate to copy
$K motion gallery [--category c]            # all of them in this reel's look: review/motion-gallery.png, review/motion/gallery.html
```

## How to choose

Choose by what the line means, never by which graphic looks best.

1. Read the beat in `work/transcripts/acut.transcript.md`. Say in a few words what the speaker is doing: comparing amounts, listing, counting, giving steps, weighing a trade-off.
2. Find that row below. Check the "Not when" of the candidate with `$K motion show`: it names the closer fit.
3. Check the data. Every number, label and step on screen was said on camera or given by the user. If the line doesn't have what the graphic needs, take a simpler one (next section).
4. If two still fit, take the one this reel hasn't used yet.
5. Write the reason in the storyboard: "wk: Bars that grow, because Friday being double the rest is the point".

A beat that is a story, a feeling or an opinion needs no graphic. Leave the speaker on screen.

## What the speaker is doing

| The line | Graphic | Name |
|---|---|---|
| **Amounts** | | |
| compares 2 to 7 amounts of one thing | `bars-grow` | Bars that grow |
| says something overtook the rest | `bars-race` | Bar race |
| follows one thing over time, 3 to 8 known points | `line-climb` | Line that climbs |
| says one thing replaced another, or names a turning point | `lines-cross` | Two lines that cross |
| says more of this means more (or less) of that | `scatter-trend` | Dots with a trend line |
| **Parts and shares** | | |
| splits a whole into 2 to 5 parts | `donut-split` | Donut that fills |
| splits the same whole differently, before and after | `stack-shift` | Stacked bars that shift |
| says X out of Y people | `dots-share` | 7 out of 10 |
| loses people at each step | `funnel-drop` | Funnel |
| **One number** | | |
| says one number that is the whole point | `count-up` | Number that counts up |
| says an exact number where every digit counts | `odometer-roll` | Rolling digits |
| says it was this, now it's that | `before-after-num` | Before and after number |
| says how far along something is | `ring-progress` | Progress ring |
| gives a score that is good or bad | `gauge-needle` | Gauge |
| counts days or reps in a row, up to 42 | `streak-grid` | Streak calendar |
| **Lists** | | |
| lists 2 to 6 points | `bullets-focus` | Bullets with focus |
| lists things to do or have ready | `checklist-tick` | Checklist that ticks |
| gives 2 to 5 tips and talks for a while on each | `cards-numbered` | Numbered cards |
| ranks three, last to first | `countdown-three` | Top three countdown |
| names a few short things quickly | `pills-unroll` | Dots that open into pills |
| says this instead of that | `strike-swap` | Cross it out, swap it in |
| contrasts good and bad habits, or myth and fact | `do-dont` | Do and don't |
| **Steps and structure** | | |
| gives steps or events in order | `timeline-steps` | Vertical timeline |
| describes something that repeats or feeds itself | `loop-cycle` | Loop |
| asks one yes or no question with two outcomes | `decision-tree` | Yes or no tree |
| plans jobs that overlap | `gantt-plan` | Plan on a calendar |
| builds one level on another | `pyramid-build` | Pyramid |
| **Judgement and words** | | |
| says one thing outweighs several others | `scale-tip` | Scale that tips |
| sorts options by two questions at once | `matrix-place` | Effort and payoff grid |
| says the sentence people will screenshot | `quote-marker` | Quote with a highlighter |

## When the data is thin

Never invent a number to fill a chart. Step down instead:

| The graphic wants | The line has | Use |
|---|---|---|
| points over time (`line-climb`) | the start and the end | `before-after-num` |
| a value per bar (`bars-grow`) | only names | `bullets-focus` |
| before and after per item (`bars-race`) | one point in time | `bars-grow` |
| every part of the whole (`donut-split`) | one percentage | `ring-progress` |
| counts per step (`funnel-drop`) | only the steps | `timeline-steps` |

Two graphics can show an idea with no figures: `lines-cross` without `values`, and `scatter-trend` with `trend`. They draw no axis numbers, so they claim none. Use them only when the speaker states the idea.

Ask the user for a missing number only when the beat is weak without it.

## When to use another plate

| Want | Plate |
|---|---|
| the speaker sharp and in view, one short line | `card` |
| the speaker sharp and in view, one number | `counter` |
| a real app, site or message | `phone` or `window` |
| a prompt, command or code to copy | `page` |
| a picture of something no graphic above shows (folders, chat, a search box, files flying into a box) | `board` |
| a look the user already saved | its template, always first |

## The plate

```json
{"id": "wk", "type": "motion", "graphic": "bars-grow", "category": "chart",
 "s": "@week-0.2", "e": "@beats+1.5", "title": "Views by day", "suffix": "k",
 "items": [{"label": "Mon", "value": 34, "at": "@monday"},
           {"label": "Wed", "value": 41, "at": "@wednesday"},
           {"label": "Fri", "value": 88, "at": "@friday"}],
 "land": "@beats"}
```

Fields most graphics share (`$K motion show` lists each one's own):

| Field | What it does |
|---|---|
| `items[].at` | the word that part lands on. Without it, parts spread evenly; anchor them whenever the words are said |
| `land` | the payoff: the winner lights up, the total lands, the needle stops |
| `title` | a short heading on the graphic. Leave it out when the reel's title or the line already says it |
| `prefix`, `suffix` | `$`, `%`, `k` around a number |
| `y`, `scale` | the top in px and the size. Leave both out: it moves clear of the title and captions by itself |
| `sheet_at` | extra contact-sheet frames, when the steps need approving one by one |
| `sfx` | `false` for a silent one |

**Timing.** Start about 0.2 s before the first word it shows. Give it 1.5 s plus 0.35 s per item, or longer. Hold at least 0.8 s after `land` before `e`; the exit takes the last 0.3 s.

**Under it.** Put a `blur` scene under the same seconds. The graphic fills the middle of the frame, so a sharp face behind it fights with it.

**Copy.** Use the speaker's words, cut short. `validate` warns when a label is too long for its graphic.

## How many

- About one graphic per 8 to 12 s of talking, unless the style's `pacing` or `flow` says otherwise. Show the speaker between them.
- Don't use the same graphic twice in a reel, except a run that belongs together.
- Check the last reels in `$STATE/projects.jsonl` and their storyboards. If the line fits another graphic as well, vary it.
- One idea per graphic. Two ideas are two beats.

## Check

- `$K validate` prints `ok`. It stops on data the graphic can't draw honestly: a funnel that grows, progress past its goal, a highlighted phrase that isn't in the quote.
- On `review/contact-sheet.png`, every label is readable, nothing sits on the title or captions, and the last frame of each graphic shows the point with the sound off.
- Every number on the sheet is in the transcript or came from the user.
