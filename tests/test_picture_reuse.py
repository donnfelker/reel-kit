"""`reelkit render --picture`: reuse only a render that still matches the build."""
import hashlib, json, pathlib

import pytest
from conftest import schema, write
from reelkit import render as R

AUDIO = '<audio id="{0}-stem" class="clip" src="assets/{0}-stem.wav" data-start="0"></audio>'


def save_build(project, *stems, **changes):
    """What `reelkit build` leaves behind, with the given audio stems."""
    html = "<html>\n<video src=\"assets/picture.mp4\"></video>\n" + "\n".join(AUDIO.format(s) for s in stems) + "\n</html>\n"
    (project / "index.html").write_text(html)
    for s in stems:
        (project / f"assets/{s}-stem.wav").write_text(f"{s} {changes}")
    write(project / "build.json", {"video": "assets/picture.mp4", "duration": 5.0, "theme": "clean", "picture_hash": "abc", "title_end": 5.0,
                                   "voice": "work/audio/voice.wav", "voice_lufs": -14.0, "sfx": [], "caption_groups": 1, "plates": [],
                                   "index_sha256": hashlib.sha256(html.encode()).hexdigest(), **changes})


@pytest.fixture
def project(tmp_path, monkeypatch):
    p = tmp_path / "work/project"
    write(tmp_path / "reel.json", {"slug": "demo"})
    for f in ("compositions/captions.html", "compositions/title.html", "assets/picture.mp4", "assets/fonts/Body.ttf"):
        (p / f).parent.mkdir(parents=True, exist_ok=True)
        (p / f).write_text(f)
    save_build(p, "sfx")
    monkeypatch.setattr(R, "sh", lambda cmd, **k: pathlib.Path(cmd[cmd.index("-o") + 1]).write_bytes(b"rendered picture"))
    monkeypatch.setattr(R.audio, "mix", lambda voice, out, *a: out)
    monkeypatch.setattr(R.audio, "master", lambda *a, **k: {})
    monkeypatch.setattr(R.qa, "streams", lambda *a: {})
    monkeypatch.setattr(R.qa, "grid", lambda *a: a[1])
    return p


def render(project, **k):
    (project.parent / "renders").mkdir(exist_ok=True)
    return pathlib.Path(R.render(project, "demo", skip_check=True, renders=project.parent / "renders", **k)["picture"])


def refuse(project, vid, monkeypatch):
    monkeypatch.setattr(R, "sh", lambda *a, **k: pytest.fail("rendered the picture"))
    monkeypatch.setattr(R.audio, "mix", lambda *a: pytest.fail("mixed a refused picture"))
    with pytest.raises(SystemExit) as e:
        render(project, picture=vid)
    assert "run `reelkit render` without --picture" in str(e.value)
    return str(e.value)


def test_render_records_what_the_picture_was_made_from(project):
    vid = render(project)
    rec = json.loads(vid.with_suffix(".json").read_text())
    schema("picture").validate(rec)
    assert rec["index_sha256"] == hashlib.sha256((project / "index.html").read_bytes()).hexdigest()
    assert rec["sha256"] == hashlib.sha256(vid.read_bytes()).hexdigest()
    assert set(rec["files"]) == {"index.html", "compositions/captions.html", "compositions/title.html", "assets/picture.mp4", "assets/fonts/Body.ttf"}


def test_unchanged_build_reuses_the_picture(project, monkeypatch):
    vid = render(project)
    monkeypatch.setattr(R, "sh", lambda *a, **k: pytest.fail("rendered the picture again"))
    assert render(project, picture=vid) == vid


@pytest.mark.parametrize("stems", [(), ("sfx",), ("sfx", "music")])
def test_new_sound_reuses_the_picture(project, stems):
    vid = render(project)
    save_build(project, *stems, sfx_level="punchy")
    assert render(project, picture=vid) == vid


@pytest.mark.parametrize("name", ["compositions/captions.html", "compositions/title.html", "assets/picture.mp4", "assets/fonts/Body.ttf"])
def test_changed_file_is_refused(project, monkeypatch, name):
    vid = render(project)
    (project / name).write_text("new")
    assert f"{name} changed" in refuse(project, vid, monkeypatch)


def test_missing_file_is_refused(project, monkeypatch):
    vid = render(project)
    (project / "compositions/title.html").unlink()
    assert "compositions/title.html is gone" in refuse(project, vid, monkeypatch)


def test_changed_settings_are_named(project, monkeypatch):
    vid = render(project)
    save_build(project, "sfx", theme="night", title_end=3.0)
    msg = refuse(project, vid, monkeypatch)
    assert "theme was clean, now night" in msg and "title_end was 5.0, now 3.0" in msg


def test_render_without_a_record_is_refused(project, monkeypatch):
    vid = render(project)
    vid.with_suffix(".json").unlink()
    assert "no render record" in refuse(project, vid, monkeypatch)


def test_baked_track_is_not_a_render(project, monkeypatch):
    """work/picture.json holds only the bake's hash."""
    baked = project.parent / "picture.mp4"
    baked.write_bytes(b"baked")
    write(baked.with_suffix(".json"), {"hash": "abc"})
    assert "no render record" in refuse(project, baked, monkeypatch)


def test_replaced_video_is_refused(project, monkeypatch):
    vid = render(project)
    vid.write_bytes(b"another video")
    assert "is not the file" in refuse(project, vid, monkeypatch)


def test_missing_video_is_refused(project):
    with pytest.raises(SystemExit, match="no file at"):
        render(project, picture=project.parent / "renders/nope.mp4")
