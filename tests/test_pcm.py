"""The A-cut's lossless audio: the same samples as the MP4, read by the voice chain."""
import array, subprocess, types

import pytest
from conftest import write
from reelkit import acut, audio
from reelkit.core import probe


def test_one_graph_writes_the_mp4_and_the_wav(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(acut, "ffmpeg", lambda *a: calls.append([str(x) for x in a]))
    monkeypatch.setattr(acut.audio, "dialogue_norm", lambda src, dst, fixed: dst)
    monkeypatch.setattr(acut.audio, "loudness", lambda f: {})
    monkeypatch.setattr(acut, "probe", lambda f: {"duration": 3.0})
    write(tmp_path / "reel.json", {"slug": "demo"})
    cfg = write(tmp_path / "work/keep_config.json", {"inputs": ["raw/a.mov"], "mode": "paragraph",
                                                     "segments": [{"in": 0, "start": 1, "end": 2}, {"in": 0, "start": 4, "end": 6}]})
    acut.build(cfg, transcribe=False)
    graph = (tmp_path / "work/acut_filter.txt").read_text()
    assert graph.endswith("concat=n=2:v=1:a=1[v][c];[c]asplit[a][pcm]")
    [cmd] = calls
    mp4, wav = cmd.index(str(tmp_path / "work/acut.mp4")), cmd.index(str(tmp_path / "work/acut.wav"))
    assert "[a]" in cmd[:mp4] and cmd[mp4 + 1:wav] == ["-map", "[pcm]", "-c:a", "pcm_f32le"]


@pytest.mark.parametrize("name", ["acut.wav", "acut-norm.wav"])
def test_never_overwrites_a_wav(tmp_path, name):
    write(tmp_path / "reel.json", {"slug": "demo"})
    cfg = write(tmp_path / "work/keep_config.json", {"inputs": ["raw/a.mov"], "mode": "paragraph", "segments": [{"in": 0, "start": 1, "end": 2}]})
    (tmp_path / "work" / name).write_text("mine")
    with pytest.raises(SystemExit, match=f"{name} exists"):
        acut.build(cfg, transcribe=False)


def acut_with(tmp_path, monkeypatch, rate=48000, length=5.0):
    p = types.SimpleNamespace(acut=tmp_path / "acut-norm.mp4")
    p.acut.touch()
    p.acut.with_suffix(".wav").touch()
    monkeypatch.setattr(audio, "probe", lambda f: {"audio": {"sample_rate": rate, "duration": length} if f.suffix == ".wav" else
                                                   {"sample_rate": 48000, "duration": 5.0}})
    return p


def test_voice_source_is_the_wav(tmp_path, monkeypatch):
    p = acut_with(tmp_path, monkeypatch, length=5.02)
    assert audio.acut_audio(p) == tmp_path / "acut-norm.wav"


def test_an_older_acut_falls_back_to_its_aac(tmp_path, monkeypatch, capsys):
    p = acut_with(tmp_path, monkeypatch)
    p.acut.with_suffix(".wav").unlink()
    assert audio.acut_audio(p) == p.acut
    assert "using its AAC audio" in capsys.readouterr().out


@pytest.mark.parametrize("wrong", [{"rate": 16000}, {"length": 4.0}])
def test_a_wav_that_is_not_this_acut_stops(tmp_path, monkeypatch, wrong):
    with pytest.raises(SystemExit, match="is not the audio of acut-norm.mp4"):
        audio.acut_audio(acut_with(tmp_path, monkeypatch, **wrong))


# ---------- real media ----------

def clicks(f):
    """Click times in seconds."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-ac", "1", "-ar", "48000", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    x = array.array("f", raw)
    top, hits = max(map(abs, x)), []
    for i, v in enumerate(x):
        if abs(v) > 0.4 * top and (not hits or i - hits[-1] > 4800):
            hits.append(i)
    return [i / 48000 for i in hits]


@pytest.mark.parametrize("name", ["acut", "acut-norm"])
def test_wav_carries_the_mp4_timing(reel, name):
    work = reel[0] / "work"
    codec = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,sample_rate", "-of", "csv=p=0", str(work / f"{name}.wav")],
                           capture_output=True, text=True, check=True).stdout.strip()
    assert codec == "pcm_f32le,48000"
    wav = clicks(work / f"{name}.wav")
    assert wav == pytest.approx(clicks(work / f"{name}.mp4"), abs=0.001)
    # raw 3.5 s sits 0.483 s into the second range, which starts after 73 frames of video, not after 2.43 s of audio
    assert wav[5] == pytest.approx(73 / 30 + 3.5 - 3.017, abs=0.001)


def test_acut_audio_runs_to_the_end_of_the_video(reel):
    work = reel[0] / "work"
    video = probe(work / "acut-norm.mp4")["video"]["duration"]
    assert probe(work / "acut-norm.wav")["audio"]["duration"] == pytest.approx(video - 0.01, abs=0.001)


def test_fixed_gain_leveling_writes_the_same_pair(reel, tmp_path):
    """Retakes from other clips: one gain and the limiter in place of loudnorm."""
    out = audio.dialogue_norm(reel[0] / "work/acut.mp4", tmp_path / "x-norm.mp4", fixed=True)
    wav = out.with_suffix(".wav")
    assert clicks(wav) == pytest.approx(clicks(out), abs=0.001)
    assert audio.loudness(wav)["I"] == pytest.approx(audio.loudness(out)["I"], abs=0.5)


def test_voice_chain_reads_the_wav(reel):
    root, report = reel
    assert report["source"] == str(root / "work/acut-norm.wav")
    assert probe(report["voice"])["audio"]["sample_rate"] == 48000
    assert abs(report["length_change_s"]) <= 1 / 30


def test_voice_chain_still_works_without_the_wav(reel, tmp_path):
    root, _ = reel
    write(tmp_path / "reel.json", {"slug": "old", "acut": "work/acut-norm.mp4"})
    (tmp_path / "work").mkdir()
    (tmp_path / "work/acut-norm.mp4").write_bytes((root / "work/acut-norm.mp4").read_bytes())
    assert audio.voice(tmp_path, provider="none")["source"] == str(tmp_path / "work/acut-norm.mp4")
