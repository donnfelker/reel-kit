# Writing a graphic

A graphic is two files in `$STATE/motion/<library>/graphics/`, both named by its id (lowercase, dashes): `<id>.js` draws it, `<id>.json` says when to use it. `base.js` holds what the whole library shares. Read `base.js` and one approved graphic before you write a new one.

The code is the `RKMotion` engine in `${CLAUDE_PLUGIN_ROOT}/skills/reel-kit/motion/motion.js`. Its ready-made graphics are working examples of every technique; copy a technique, never the look.

## The drawing: `<id>.js`

```js
(function () {
const { tx, at, bk } = RKMotion.h;
RKMotion.add('big-claim', p => ({
  html: LIB.bg(p) +
    `<rect class="bar f-accent" x="110" y="700" width="860" height="250" rx="24"/>` +
    tx(540, 862, p.text, 120, 'on', { a: 'middle', f: 'fd', w: 780, o: 'data-o=".45"' }) +
    (p.sub ? tx(540, 1050, p.sub, 52, 'w', { a: 'middle', w: 860, o: `data-u="${p.land}"` }) : ''),
  seek: (t, $) => { $('.bar')[0].style.transform = `scaleX(${Math.max(.001, at(t, 0, .5))})`; $('.bar')[0].style.transformOrigin = '110px 825px' },
}));
})();
```

`RKMotion.add(id, make)`: `make(p)` gets the plate's data and returns

| Key | What it is |
|---|---|
| `html` | SVG markup on a 1080x1920 stage, as a string |
| `seek(t, $)` | draws the moment `t` (seconds from the plate's start). `$('.bar')` is the list of elements that match |
| `exit(k, $)` | optional: the style's own way out, `k` from 0 to 1 over the last 0.3 s. Without it the graphic fades and shrinks a little |

`p` holds the fields you named in the JSON, plus `p.dur` (length), `p.land` (the payoff) and `p.items[i].at` (the moment each item is said). Build every entrance on `at` and `land`, so it lands on the spoken word.

**`seek(t)` is the rule that matters most.** The video is rendered by jumping to any time in any order. Set everything from `t` alone, every time. Nothing carried over from the last call, no `Math.random`, timers, dates, CSS animations or transitions, and nothing from the network.

### Helpers (`RKMotion.h`)

| Helper | Use |
|---|---|
| `at(t, a, b, ease)` | 0 to 1 between times `a` and `b`. Eases: `eo` (out, the default), `eio` (in and out), `bk` (overshoot), `lin`. An ease of your own gets values below 0 and above 1: clamp it with `c1` |
| `lerp(a, b, k)`, `c1(k)`, `along(t, cues)` | mix two numbers, clamp to 0 to 1, how far along a list of times |
| `tx(x, y, text, size, color, {a, f, w, l, o, k})` | text that shrinks to fit: `a` anchor, `f` font class, `w` widest in px, `l: 2` may wrap to 2 lines, `o` extra attributes, `k` extra class |
| `pill(...)`, `tick(...)`, `line(...)`, `pan(...)`, `head(p)` | a label that hugs its text, a check mark, a stroke, the ready-made panel and heading |
| `num(p, v, like)` | a number with commas, `prefix` and `suffix` |
| `dom(html)` | HTML and CSS inside the graphic, for phones, laptops and app screens. Use it once and put everything HTML in it. `perspective()` rotations work |
| `esc(text)` | escape text you place yourself. `tx` does it already |
| `hotIndex(items, i)`, `maxIndex(items)` | which item to stress: the one with `"hot": true` in the plate, else number `i`; the biggest `value` |
| `uid()` | an id for a gradient, mask or clip-path. A fixed id clashes when the graphic is on the page twice |

Attributes that animate on their own: `data-p="t"` pops in at `t`, `data-u` slides up, `data-l` slides in from the left, `data-o` fades in, `data-d="from,to"` draws a path.

`RKMotion.css('...')` adds CSS once. Prefix your classes with the library's name; the engine already uses `.b`, `.cd`, `.n3`, `.pi`, `.py` and `.bg0` and sets where they scale from. Static transforms go in that CSS or in an SVG `transform` attribute, not in an inline `style`: the engine resets inline transforms when fonts load.

### Colors, fonts, space

- **Colors** are the theme's: classes `f-paper`, `f-ink`, `f-accent`, `f-muted`, `f-soft` (fill), `s-...` (stroke), `c-...` (text), and `var(--paper)`, `var(--ink)`, `var(--accent)`, `var(--line)`, `var(--muted)`, `var(--dark)` plus any extra color the theme has. Never a hex value. `on` is the text color that reads on the accent (`var(--rk-on)` in CSS); `w` is white with a shadow, for text straight on the video. These classes color SVG only: inside `dom()`, use `color: var(--ink)` and `background: var(--paper)`. The ready-made panel (`pan`) is `paper`, so it disappears on a `paper` background: use another color there.
- **Fonts** are classes: `fd` (Display), `fb` (Body), `fm` (Mono). Never a font name.
- **Space:** everything stays in x 60 to 1020 and y 395 to 1220, so the kit can place it clear of the title and captions. Text is 30 px or bigger, labels 42 or more. A graphic that needs another area sets `"box": [x, y, w, h]` in its JSON.
- **Background:** `LIB.bg(p)` goes first. Anything that is meant to run past the box gets `data-decor`.

## The facts: `<id>.json`

```json
{"name": "Big claim", "group": "Type", "category": "quote",
 "shows": "A bar sweeps in and the claim lands on it.",
 "use_when": "The speaker makes one short, strong claim.",
 "listen_for": ["this is the only thing that matters", "nobody tells you this", "stop doing this"],
 "not_when": "It's longer than 4 words (marker-quote).",
 "requires": ["text"],
 "fields": {"text": "the claim, up to 4 words", "sub": "one line under it", "land": "the word where the second line comes in"},
 "example": {"text": "SHIP IT", "sub": "before it feels ready"}}
```

| Key | Rule |
|---|---|
| `name`, `group`, `shows` | plain words the user would say |
| `category` | one of `reelkit template categories` |
| `use_when`, `listen_for`, `not_when` | how the storyboard finds it. `listen_for` is 3 to 5 things people really say; `not_when` names the graphic that fits better |
| `fields`, `requires` | every field the drawing reads, and the ones it can't do without. `value`, `from`, `to`, `of`, `min`, `max` and `lead` are always numbers |
| `items` | `{"min": 2, "max": 5, "requires": ["label"], "label_max": 18, "fields": {...}}` when it takes a list |
| lengths | `check` warns past these: an item's `label` over `label_max`, its `text` over 12 characters, its `sub` over 28, its `out` over 32 |
| `like` | a ready-made graphic with the same field names (`reelkit motion show <it> --library builtin`). Its data rules then apply: a funnel can't grow, a share can't pass its total |
| `example` | short made-up copy with real shape. Nothing from the user's footage, and no times |
| `timing` | `{"dur": 3.2, "land": 1.8, "at": [0.3, 0.9]}`: when things land in the preview. Needed for a copied graphic, optional for the rest |
| `source` | `{"video", "from", "to", "crop"}`, as `motion frames` prints it, on a copied graphic. It turns on `motion compare` |

## Check it

```sh
$K motion check --library <name> --only <id>,<id>
```

Passing: `failed` is empty, every warning is fixed or meant, and on the sheet (entering, mid-motion, landing, settled) the parts arrive one after another and the last frame shows the point with the sound off. Also try it with the longest words and the most items it allows: put them in `example`, check, then put the real example back.
