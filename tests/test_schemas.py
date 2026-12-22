"""The JSON Schemas accept what the kit writes and what its docs show, and reject what the code can't read."""
import json, re

import pytest
from conftest import KIT, schema, write
from jsonschema import Draft202012Validator, ValidationError
from reelkit import ingest, scenes

NAMES = ["reel", "keep", "scenes", "build", "picture"]


def example(heading):
    """The first JSON block under a heading of the reel-kit skill."""
    text = (KIT / "SKILL.md").read_text()
    return json.loads(re.search(rf"^## {re.escape(heading)}.*?```json\n(.*?)```", text, re.S | re.M).group(1))


def test_every_schema_is_valid():
    assert sorted(f.name for f in (KIT / "schemas").iterdir()) == sorted(f"{n}.schema.json" for n in NAMES)
    for n in NAMES:
        Draft202012Validator.check_schema(schema(n).schema)


def test_documented_examples():
    schema("reel").validate(example("reel.json"))
    schema("scenes").validate(example("scenes.json"))


def test_scene_and_plate_types_match_the_code():
    d = schema("scenes").schema["$defs"]
    assert set(d["scene"]["properties"]["kind"]["enum"]) == scenes.KINDS
    assert set(d["plate"]["properties"]["type"]["enum"]) == scenes.PLATES


def test_reel_json_from_new_and_migrate(tmp_path):
    clip = tmp_path / "in/My Clip.mov"
    clip.parent.mkdir()
    clip.write_bytes(b"clip")
    made = ingest.new([clip], into=tmp_path / "videos")
    schema("reel").validate(json.loads((tmp_path / made["folder"] / "reel.json").read_text()))
    old = tmp_path / "20240101-old"
    write(old / "reel.json", {"title": "Old", "title_end": None})
    (old / "storyboard").mkdir()
    ingest.migrate_video(old)
    reel = json.loads((old / "reel.json").read_text())
    assert reel["folder_layout"] == 1
    schema("reel").validate(reel)


@pytest.mark.parametrize("name, file", [("reel", "reel.json"), ("keep", "work/acut.keep.json"), ("scenes", "work/scenes.json"), ("build", "work/project/build.json")])
def test_files_from_a_real_run(reel, name, file):
    schema(name).validate(json.loads((reel[0] / file).read_text()))


def test_build_json_from_before_the_stems():
    schema("build").validate({"video": "assets/acut-norm.mp4", "duration": 40.1, "theme": "clean", "sfx": [{"t": 1.2, "name": "w1"}],
                              "caption_groups": 12, "plates": ["p0"], "title_end": None})


@pytest.mark.parametrize("name, bad", [
    ("reel", {"title_style": "huge"}),
    ("keep", {"inputs": ["a.mov"], "keep": [{"in": 0, "start": 1.0}]}),
    ("scenes", {"scenes": [{"s": 0, "e": 1, "kind": "zoom"}]}),
    ("scenes", {"scenes": [], "plates": [{"s": 0, "e": 1}]}),
    ("build", {"video": "assets/acut-norm.mp4"}),
    ("picture", {"hash": "abc"}),
])
def test_unreadable_files_are_rejected(name, bad):
    with pytest.raises(ValidationError):
        schema(name).validate(bad)
