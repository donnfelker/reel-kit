"""Bake the picture track from scenes.json into one -g 30 file (A-cut audio kept): A-roll wide/punch-in,
full-screen B-roll (crop, pan), blurred A-roll behind a phone, full-screen photos with a slow push.
One seekable file is more reliable in HyperFrames than seeking several clips with different sizes and frame rates."""
import hashlib, json, os
from .core import FPS, W, H, ffmpeg, probe, fresh, load

COVER = f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H}"


def _aroll_zoom(z, cy=700):
    """Punch-in around the face (x center, y ~700)."""
    if z == 1:
        return ""
    w, h = round(W * z / 2) * 2, round(H * z / 2) * 2
    return f",scale={w}:{h},crop={W}:{H}:{round(540 * z - 540)}:{round(cy * z - cy)}"


def band_vf(reel, k=0):
    """reel.json "band": {"shift": 110, "h": 330} moves the A-roll down `shift` px to clear a top title.
    With "h", a paper band covers the top. Without it (the default), the room fills the gap: the top of the
    frame is stretched down smoothly, so the picture runs to the top edge. Only set "band" with the user's approval."""
    b = reel.r.get("band") or {}
    s = b.get("shift", 0)
    if not s:
        return ""
    if b.get("h"):
        return f",crop={W}:{H - s}:0:0,pad={W}:{H}:0:{s}"
    # Continuous stretch: the top `src` px of the room are stretched to src + s and the rest moves down s.
    # A pasted, blurred copy of the top strip broke lines (a ceiling fan) at the seam.
    src = int(b.get("stretch", min(320, max(140, 4 * s))))
    return (f",split[bm{k}][bt{k}];[bm{k}]crop={W}:{H - s - src}:0:{src}[bmc{k}];"
            f"[bt{k}]crop={W}:{src}:0:0,scale={W}:{src + s}:flags=lanczos[btc{k}];[btc{k}][bmc{k}]vstack")


def picture_hash(ins, filt):
    """Hash of everything the bake reads: the filter (scene times, zooms, band, pans) and each input file."""
    h = hashlib.sha256(filt.encode())
    for a in ins:
        h.update(str(a).encode())
        if os.path.isfile(a):
            st = os.stat(a)
            h.update(f"{st.st_size}:{st.st_mtime_ns}".encode())
    return h.hexdigest()[:16]


def bake(reel, out=None):
    """Default target work/picture.mp4 is rebaked only when its inputs changed (hash in work/picture.json).
    An explicit --out still refuses an existing path."""
    default = out is None
    out = reel.path("work/picture.mp4") if default else fresh(out)
    ins = ["-i", reel.acut]
    f, cat = [], []

    def inp(args):
        ins.extend(args)
        return ins.count("-i") - 1

    for k, sc in enumerate(reel.scenes):
        n = round(sc["e"] * FPS) - round(sc["s"] * FPS)
        dur = n / FPS
        kind = sc["kind"]
        if kind in ("aroll", "blur"):
            v = f"[0:v]trim=start_frame={round(sc['s'] * FPS)}:end_frame={round(sc['e'] * FPS)},setpts=PTS-STARTPTS"
            v += _aroll_zoom(sc.get("zoom", 1.0), sc.get("cy", 700)) + band_vf(reel, k)
            if kind == "blur":
                v += ",gblur=sigma=30,colorchannelmixer=rr=.45:gg=.45:bb=.45"
        elif kind == "broll":
            src = reel.sources[sc["src"]]
            vf = src.get("vf") or COVER
            if "pan" in sc:   # vf has {x}: pan from x0 to x1 across the scene
                x0, x1 = sc["pan"]
                vf = vf.replace("{x}", f"'{x0}+({x1}-{x0})*min(t/{dur:.3f},1)'")
            i = inp(["-ss", f"{sc.get('in', 0):.3f}", "-t", f"{dur + 0.5:.3f}", "-i", reel.path(src["file"])])
            v = f"[{i}:v]fps={FPS},setpts=PTS-STARTPTS,{vf},trim=end_frame={n},setpts=PTS-STARTPTS"
        else:   # photo: still with a slow push (zoom [from, to])
            z0, z1 = sc.get("zoom", [1.0, 1.08])
            i = inp(["-loop", "1", "-framerate", str(FPS), "-t", f"{dur + 0.2:.3f}", "-i", reel.path(sc["image"])])
            v = (f"[{i}:v]{COVER},scale={W * 2}:{H * 2},zoompan=z='{z0}+({z1}-{z0})*on/{max(n - 1, 1)}':d=1:"
                 f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={W}x{H}:fps={FPS},trim=end_frame={n},setpts=PTS-STARTPTS")
        f.append(v + f",setsar=1,format=yuv420p[s{k}]")
        cat.append(f"[s{k}]")
    f.append("".join(cat) + f"concat=n={len(cat)}:v=1:a=0[v]")
    filt = ";".join(f)
    key = picture_hash(ins, filt)
    meta = out.with_suffix(".json")
    if default and out.exists() and meta.exists() and load(meta).get("hash") == key:
        print(f"{out}: up to date (hash {key}), not rebaked")
        return out
    out.parent.mkdir(parents=True, exist_ok=True)
    flt = out.with_name(out.stem + "_filter.txt")
    flt.write_text(filt)
    tmp = out.with_name(out.stem + ".tmp.mp4")
    ffmpeg(*ins, "-/filter_complex", flt, "-map", "[v]", "-map", "0:a", "-c:v", "libx264", "-crf", "17", "-g", "30", "-r", str(FPS),
           "-pix_fmt", "yuv420p", "-c:a", "copy", tmp)
    os.replace(tmp, out)
    meta.write_text(json.dumps({"hash": key}) + "\n")
    p = probe(out)
    print(f"{out}: {p['video']['frames']} frames, video {p['video']['duration']:.2f} s, audio {p['audio']['duration']:.2f} s")
    return out
