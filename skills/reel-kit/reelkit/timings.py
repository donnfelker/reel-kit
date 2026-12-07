"""How long each stage takes. Every timed command appends one line to work/timings.jsonl in the video folder
({"at", "cmd", "stage", "s", "ok"}); `reelkit timings` adds them up per stage, so the slow stage is a number and
not a guess. Outside a video folder nothing is recorded."""
import contextlib, json, time
from .core import find_root, paths

# command -> the stage it belongs to ("verify" uses its own stage argument)
STAGE = {"transcribe": "acut", "paragraphs": "acut", "acut": "acut", "colormatch": "acut", "voice": "audio",
         "captions": "captions", "titlecheck": "storyboard", "validate": "storyboard", "sheet": "storyboard",
         "picture": "build", "build": "build", "render": "render", "master": "render", "thumbnail": "thumbnail",
         "graphics": "copy", "deliver": "deliver", "reference": "reference"}
ORDER = ["reference", "acut", "audio", "captions", "storyboard", "build", "render", "thumbnail", "copy", "deliver"]


@contextlib.contextmanager
def record(cmd, stage=None):
    """Time one command. A failed or stopped command is recorded too ("ok": false)."""
    stage = stage or STAGE.get(cmd)
    t0, ok = time.time(), False
    try:
        yield
        ok = True
    except SystemExit as e:
        ok = e.code in (None, 0)
        raise
    finally:
        root = stage and find_root()
        if root:
            try:
                f = paths(root).timings
                f.parent.mkdir(parents=True, exist_ok=True)
                with open(f, "a") as fh:
                    fh.write(json.dumps({"at": time.strftime("%Y-%m-%dT%H:%M:%S"), "cmd": cmd, "stage": stage,
                                         "s": round(time.time() - t0, 2), "ok": ok}) + "\n")
            except OSError:
                pass          # timing never stops a command


def report(root=None):
    """Per stage: runs, total seconds and the last run; the slowest stage; the total against the reel's length."""
    p = paths(root)
    if not p.timings.exists():
        return {"stages": [], "total_s": 0, "note": "no timings yet: they are recorded as the commands run in this folder"}
    rows = [json.loads(x) for x in p.timings.read_text().splitlines() if x.strip()]
    stages = []
    for st in sorted({r["stage"] for r in rows}, key=lambda s: ORDER.index(s) if s in ORDER else len(ORDER)):
        rs = [r for r in rows if r["stage"] == st]
        cmds = {}
        for r in rs:
            cmds[r["cmd"]] = round(cmds.get(r["cmd"], 0) + r["s"], 1)
        stages.append({"stage": st, "runs": len(rs), "total_s": round(sum(r["s"] for r in rs), 1), "last_s": rs[-1]["s"],
                       "failed": sum(1 for r in rs if not r["ok"]), "commands": cmds})
    total = round(sum(s["total_s"] for s in stages), 1)
    out = {"stages": stages, "total_s": total, "slowest": max(stages, key=lambda s: s["total_s"])["stage"] if stages else None}
    dur = p.reel.get("duration")
    if dur:
        out["reel_s"] = dur
        out["x_reel_length"] = round(total / float(dur), 1)     # 1.0 = the kit took as long as the reel runs
    return out
