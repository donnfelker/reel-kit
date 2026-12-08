"""reel.json + scenes.json: load, resolve word anchors, validate. The storyboard and the build both read these,
so the contact sheet shows exactly what renders."""
import pathlib
from .core import die, load, paths, probe
from . import transcript as tx

KINDS = {"aroll", "broll", "blur", "photo"}
PLATES = {"card", "counter", "phone", "page", "split", "board", "window", "motion"}


class Reel:
    def __init__(self, root):
        self.root = pathlib.Path(root)
        self.p = paths(self.root)
        self.r = self.p.reel
        if self.r.get("title_style") is None:          # the style's title style, in memory only
            from .style import value
            if value(self.r, "title_style"):
                self.r["title_style"] = value(self.r, "title_style")
        self.acut = self.p.acut
        if not self.acut.exists():
            die(f"reel.json acut {self.acut} not found")
        self.duration = float(self.r.get("duration") or round(probe(self.acut)["video"]["duration"] - 0.05, 2))
        self.words = tx.load_words(self._transcript())
        self.keys = {tx.norm(k) for k in self.r.get("keys", [])}
        te = self.r.get("title_end")
        if te is None and self.r.get("title_style") == "intro":
            te = 4.0          # an intro title holds 3 to 5 s unless told otherwise
        self.title_end = self.duration if te is None else min(self.duration, self.t(te))
        sp = self.p.scenes
        self.sc = load(sp) if sp.exists() else None
        self.scenes, self.plates, self.sources = [], [], {}
        if self.sc:
            self._resolve()

    def _transcript(self):
        if self.r.get("transcript"):
            p = self.root / self.r["transcript"]
        else:
            stem = self.acut.stem.replace("-norm", "")
            cands = [self.p.transcripts / f"{s}{e}" for s in (stem, "acut") for e in (".words.json", ".json")]
            p = next((c for c in cands if c.exists()), None)
            if not p:
                die(f"no transcript for {self.acut.name}; run: reelkit transcribe {self.acut} --name {stem}")
        if p.suffix == ".json" and not p.name.endswith(".words.json"):
            wp = p.with_name(p.stem + ".words.json")
            if not wp.exists():
                tx.write(p, fixes=self.r.get("word_fixes"))
            p = wp
        return p

    def t(self, spec):
        return tx.at(self.words, spec)

    def _resolve(self):
        self.sources = self.sc.get("sources", {})
        for s in self.sc["scenes"]:
            s = dict(s)
            s["s"], s["e"] = self.t(s["s"]), self.t(s["e"])
            self.scenes.append(s)
        for k, p in enumerate(self.sc.get("plates", [])):
            p = dict(p)
            if p.get("template"):   # a saved template: its look, this reel's times and copy
                from .templates import expand
                p = expand(p)
            p.setdefault("id", f"p{k}")
            for f in ("s", "e", "zoom_at", "land", "cut_at"):
                if f in p:
                    p[f] = self.t(p[f])
            p["slides"] = [dict(sl, s=self.t(sl.get("s", p["s"])), e=self.t(sl.get("e", p["e"]))) for sl in p.get("slides", [])]
            if p["type"] == "board":   # board items, lines and moves carry their own anchors
                p["items"] = [dict(it, at=self.t(it.get("at", p["s"])), **({"until": self.t(it["until"])} if "until" in it else {})) for it in p.get("items", [])]
                p["lines"] = [dict(ln, at=self.t(ln.get("at", p["s"]))) for ln in p.get("lines", [])]
                for f in ("gather_at", "drift_at"):
                    if f in p:
                        p[f] = self.t(p[f])
                if "sheet_at" in p:
                    p["sheet_at"] = [self.t(x) for x in p["sheet_at"]]
            if p["type"] == "motion":
                from . import motion
                p["land"] = self.sc["plates"][k].get("land", p.get("land"))     # resolve() reads the anchors itself
                motion.resolve(p, self.t)
            self.plates.append(p)

    def path(self, rel):
        return self.root / rel

    def needs_bake(self):
        """A picture track is needed when any scene is not plain wide A-roll."""
        return bool(self.r.get("band")) or any(s["kind"] != "aroll" or s.get("zoom", 1) != 1 for s in self.scenes)

    def validate(self):
        errs, warns = [], []
        S, D = self.scenes, self.duration
        if S:
            if abs(S[0]["s"]) > 0.02:
                errs.append(f"first scene starts at {S[0]['s']}, not 0")
            if abs(S[-1]["e"] - D) > 0.15:
                errs.append(f"last scene ends at {S[-1]['e']}, duration is {D}")
            for a, b in zip(S, S[1:]):
                if abs(a["e"] - b["s"]) > 0.02:
                    errs.append(f"gap/overlap between scenes at {a['e']} and {b['s']}")
            for s in S:
                if s["kind"] not in KINDS:
                    errs.append(f"scene {s['s']}: kind {s['kind']!r} not in {sorted(KINDS)}")
                if s["e"] - s["s"] < 0.4:
                    warns.append(f"scene {s['s']}: only {s['e'] - s['s']:.2f} s")
                if s["kind"] == "broll":
                    src = self.sources.get(s.get("src"))
                    if not src:
                        errs.append(f"scene {s['s']}: source {s.get('src')!r} not in sources")
                    elif not self.path(src["file"]).exists():
                        errs.append(f"source file missing: {src['file']}")
                    else:
                        need = s.get("in", 0) + (s["e"] - s["s"])
                        have = probe(self.path(src["file"]))["duration"]
                        if need > have:
                            errs.append(f"scene {s['s']}: needs {src['file']} to {need:.2f} s, clip is {have:.2f} s")
                if s["kind"] == "photo" and not self.path(s.get("image", "")).exists():
                    errs.append(f"scene {s['s']}: image missing {s.get('image')}")
        ids = set()
        for p in self.plates:
            if p["type"] not in PLATES:
                errs.append(f"plate {p['id']}: type {p['type']!r} not in {sorted(PLATES)}")
            if p["id"] in ids:
                errs.append(f"duplicate plate id {p['id']}")
            ids.add(p["id"])
            if not (0 <= p["s"] < p["e"] <= D + 0.01):
                errs.append(f"plate {p['id']}: {p['s']} to {p['e']} outside 0 to {D}")
            for f in ("image", "cutout"):
                if f in p and not self.path(p[f]).exists():
                    errs.append(f"plate {p['id']}: {f} missing {p[f]}")
            if p["type"] == "motion":
                from . import motion
                me, mw = motion.validate(p)
                errs += me; warns += mw
                over = [s for s in S if s["s"] < p["e"] - 0.05 and s["e"] > p["s"] + 0.05 and s["kind"] != "blur"]
                if over:
                    warns.append(f"plate {p['id']}: a motion graphic covers the middle of the frame; put a blur scene under all of it (scene {over[0]['s']:.2f} is {over[0]['kind']})")
        # a blur with nothing on it reads as a broken frame: each blur stretch needs something visible
        shown = []
        for p in self.plates:
            first = p["s"]
            if p["type"] == "board" and p.get("items"):
                first = max(p["s"], min(self.t(i["at"]) if i.get("at") is not None else p["s"] for i in p["items"]))
            shown.append((first, p["e"]))
        for s in S:
            if s["kind"] != "blur":
                continue
            t, gaps = s["s"], []
            for a, b in sorted(shown):
                if b <= t or a >= s["e"]:
                    continue
                if a - t > 0.5:
                    gaps.append((t, a))
                t = max(t, b)
            if s["e"] - t > 0.5:
                gaps.append((t, s["e"]))
            for a, b in gaps:
                errs.append(f"blur scene {s['s']}: nothing on screen from {a:.2f} to {b:.2f} s (start the blur at the first item, or bring an item in sooner)")
        cards = [p for p in self.plates if p["type"] in ("card", "counter")]
        for a in cards:
            for b in cards:
                if a["id"] < b["id"] and a["s"] < b["e"] and b["s"] < a["e"]:
                    warns.append(f"cards {a['id']} and {b['id']} overlap in time (same zone)")
        ts = self.r.get("title_style")
        if ts not in (None, "pinned", "intro", "none"):
            errs.append(f"title_style {ts!r}: use pinned, intro or none")
        if ts == "intro" and not 2.5 <= self.title_end <= 6.5:
            warns.append(f"intro title shows for {self.title_end:.2f} s; 3 to 5 s reads best")
        if ts == "intro":
            for p in self.plates:
                if p["s"] < self.title_end - 0.05 and p["type"] != "split":
                    warns.append(f"plate {p['id']} starts at {p['s']:.2f} s, under the intro title (0 to {self.title_end:.2f} s): start it after the title leaves, or shorten title_end")
        if ts == "intro" and not self.r.get("title_y"):
            warns.append("intro title has no title_y: run `reelkit titlecheck` (it sizes the card from reel.json)")
        from . import layout
        le, lw = layout.validate(self)
        errs += le; warns += lw
        if S:
            lens = [s["e"] - s["s"] for s in S]
            warns.append(f"info: {len(S)} scenes, {min(lens):.2f} to {max(lens):.2f} s, mean {sum(lens) / len(lens):.2f} s")
        return errs, warns

    def at_time(self, t):
        scene = next((s for s in self.scenes if s["s"] <= t < s["e"]), self.scenes[-1] if self.scenes else None)
        return scene, [p for p in self.plates if p["s"] <= t < p["e"]]
