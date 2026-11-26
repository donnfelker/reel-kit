"""Checks on rendered files: frame grid, stream lengths, black last frame, cutout matte grid."""
import re
from .core import ffmpeg, ffmpeg_stderr, probe


def grid(video, out, n=10, cols=5, width=270, zones=True):
    """Contact grid of n evenly spaced frames (look at it before saying a render is done). zones: shade the profile
    platforms' safe zones (layout.py; a list of platform names picks others, False leaves them off)."""
    d = probe(video)["duration"]
    rows = -(-n // cols)
    z = ""
    if zones:
        from . import layout as L
        from .core import profile
        z = ",".join(L.grid_filters(L.zones(zones if isinstance(zones, list) else profile().get("platforms") or ["instagram"]))) + ","
    ffmpeg("-i", video, "-frames:v", "1", "-vf", f"fps={n / d:.5f},{z}scale={width}:-1,tile={cols}x{rows}", out)
    return out


def last_frame_luma(video):
    err = ffmpeg_stderr("-sseof", "-0.2", "-i", video, "-vf", "signalstats,metadata=print:key=lavfi.signalstats.YAVG", "-f", "null", "-")
    vals = [float(x) for x in re.findall(r"YAVG=([\d.]+)", err)]
    return vals[-1] if vals else None


def streams(video, expect=None):
    p = probe(video)
    v, a = p["video"]["duration"], p.get("audio", {}).get("duration", 0)
    luma = last_frame_luma(video)
    rep = {"video_s": round(v, 3), "audio_s": round(a, 3), "audio_le_video": a <= v + 0.001,
           "last_frame_luma": luma, "last_frame_black": luma is not None and luma < 20}   # video black is Y 16
    if expect:
        rep["length_ok"] = abs(v - expect) < 0.15
    return rep


def matte_grid(webm, out, n=12, cols=6, line=None):
    """Cutout matte over magenta at n frames: fan blades, ceiling, holes in hair show up at once. line = a y to mark (frame top)."""
    d = probe(webm)["duration"]
    mark = f",drawbox=x=0:y={line}:w=iw:h=4:color=yellow@0.9:t=fill" if line else ""
    rows = -(-n // cols)
    ffmpeg("-c:v", "libvpx-vp9", "-i", webm, "-filter_complex",
           f"color=c=magenta:s=1080x1920:d={d:.3f}[bg];[bg][0:v]overlay=shortest=1{mark},fps={n / d:.5f},scale=270:-1,tile={cols}x{rows}",
           "-frames:v", "1", out)
    return out
