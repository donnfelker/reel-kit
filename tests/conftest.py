import json, os, pathlib, shutil, subprocess, sys, tempfile

import pytest
from jsonschema import Draft202012Validator

KIT = pathlib.Path(__file__).resolve().parents[1] / "skills/reel-kit"
os.environ["REEL_KIT_HOME"] = tempfile.mkdtemp(prefix="reelkit-tests-")     # before reelkit is imported: core reads it once
sys.path.insert(0, str(KIT))


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data))
    return path


def schema(name):
    return Draft202012Validator(json.loads((KIT / f"schemas/{name}.schema.json").read_text()))


@pytest.fixture(scope="session")
def reel(tmp_path_factory):
    """A small reel folder taken through the real A-cut, voice chain, picture bake and build."""
    if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
        pytest.skip("needs ffmpeg and ffprobe")
    from reelkit import acut, audio, picture, sfx
    from reelkit.build import build
    from reelkit.scenes import Reel
    root = tmp_path_factory.mktemp("reel")
    (root / "raw").mkdir()
    # a click every 0.5 s over a quiet tone
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=270x480:r=30:d=8", "-f", "lavfi", "-i",
                    "aevalsrc='0.05*sin(2*PI*220*t)+0.6*lt(mod(t,0.5),0.002)':s=48000:d=8", "-c:v", "libx264", "-preset", "ultrafast",
                    "-pix_fmt", "yuv420p", "-c:a", "pcm_s16le", str(root / "raw/clip.mov")], check=True)
    words = [{"w": w, "start": 0.3 + k * 0.6, "end": 0.7 + k * 0.6} for k, w in enumerate("one two three four five six seven eight.".split())]
    write(root / "work/transcripts/acut.words.json", {"words": words})
    write(root / "reel.json", {"slug": "demo", "folder_layout": 2, "title": "Demo title", "title_y": 150})
    write(root / "work/scenes.json", {"version": 1, "scenes": [{"s": 0, "e": 2.0, "kind": "aroll"}, {"s": 2.0, "e": 3.4, "kind": "blur"},
                                                               {"s": 3.4, "e": 5.86, "kind": "aroll"}],
                                      "plates": [{"id": "c1", "type": "card", "s": 2.0, "e": 3.4, "mid": "Hello there"}]})
    # the first range is 2.43 s of audio and 73 frames (2.4333 s) of video, so the concat pads the join
    cfg = write(root / "work/keep_config.json", {"inputs": ["raw/clip.mov"], "mode": "paragraph",
                                                 "segments": [{"in": 0, "start": 0.39, "end": 2.82}, {"in": 0, "start": 3.017, "end": 6.5}]})
    acut.build(cfg, transcribe=False)
    report = audio.voice(root)
    sfx.write_auto(Reel(root))
    picture.bake(Reel(root))
    build(Reel(root))
    return root, report
