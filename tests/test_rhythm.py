"""Check real music transients, dialogue safety, and source audio timing in an edit."""
import json

import numpy as np
import pytest

from engine import audio, rhythm
from engine.media import ffmpeg, run
from engine.render import render_project


RATE = audio.RATE


def pulse_bed(seconds):
    t = np.arange(RATE * seconds) / RATE
    return .5 * np.sin(2 * np.pi * 150 * t) * np.exp(-np.mod(t, .5) * 40)


def test_onsets_and_speech_constraints():
    t = np.arange(RATE * 4) / RATE
    assert not rhythm.onsets(np.sin(2 * np.pi * 81 * t), RATE, lambda: False)
    song = pulse_bed(4)
    assert rhythm.onsets(song, RATE, lambda: False) == pytest.approx(np.arange(.5, 4, .5), abs=.015)
    project = {"fps": 30, "scenes": [{}, {"transition": "cut on beat"}, {"transition": "cut"}]}
    # The closest hit at 2.0s would chop the voice. The next at 2.5s is safe.
    counts, cuts = rhythm.align(project, [66, 27, 27], [65, 8, 8], song, RATE, lambda: False)
    assert counts == [75, 18, 27] and cuts[0]["matched"]
    locked, cuts = rhythm.align(project, [66, 27, 27], [65, 25, 8], song, RATE, lambda: False)
    assert locked == [66, 27, 27] and not cuts[0]["matched"]
    assert rhythm.align(project, locked, [65, 25, 8], None, RATE, lambda: False) == (locked, [])


@pytest.fixture(scope="module")
def footage(tmp_path_factory):
    path = tmp_path_factory.mktemp("footage") / "audio.mp4"
    # A high note from 1–3s surrounded by lower notes. Its pitch and timing can be measured.
    run([*ffmpeg(), "-f", "lavfi", "-i", "testsrc2=size=160x240:rate=30:d=4",
         "-f", "lavfi", "-i", r"aevalsrc=sin(2*PI*if(between(t\,1\,3)\,880\,440)*t)*0.2:s=48000:d=4",
         "-c:v", "libx264", "-c:a", "aac", path])
    return str(path)


def band(samples, start, frequency):
    pos = round(start * RATE)
    part = samples[pos:pos+RATE//4]
    return abs(np.fft.rfft(part)[frequency//4]) / len(part)


def test_split_edits_retain_sync_and_trim_handles(footage,tmp_path):
    # One second of video starts at source 1 s and plays at 2x, with lower
    # notes on either side. The requested J-cut exceeds available source.
    scene={"asset_path":footage,"speed":2,"trim_start":1,"source_volume":1,
           "audio_lead":.8,"audio_tail":.45}
    project={"fps":30,"title":"Split edits","scenes":[{},scene,{}]}
    empty={"samples":np.empty(0),"words":[]}
    _, report=audio.mix(project,[empty]*3,[30]*3,tmp_path,lambda:False)
    assert report["source_edits"]==[{"scene":2,"start":.5,"end":2.45,"lead":.5,"tail":.45}]
    stem=audio.read_audio(tmp_path/"source.wav",lambda:False)
    assert len(stem)==3*RATE and not stem[:RATE//2].any() and not stem[int(2.45*RATE):].any()
    assert band(stem,.6,440)>.06 and band(stem,1.1,880)>.06 and band(stem,2.1,440)>.06


def test_overlapping_sound_is_mixed(footage,tmp_path):
    project={"fps":30,"title":"Overlap","scenes":[
        {"asset_path":footage,"source_volume":1,"audio_tail":.5},
        {"asset_path":footage,"source_volume":1,"audio_lead":.5,"trim_start":2}]}
    _,report=audio.mix(project,[{"samples":np.empty(0),"words":[]}]*2,[30,30],tmp_path,lambda:False)
    stem=audio.read_audio(tmp_path/"source.wav",lambda:False)
    assert band(stem,.6,440)>.06 and band(stem,.6,880)>.06
    assert report["source_edits"][0]["start"]==0 and report["source_edits"][1]["end"]==2


def test_source_ducking_and_default_off(footage, tmp_path):
    scene = {"asset_path": footage, "source_volume": .5}
    project = {"title": "Ducking", "fps": 30, "music_volume": 0, "sfx_volume": 0, "scenes": [scene]}
    voice = .15 * np.sin(2*np.pi*220*np.arange(RATE//2)/RATE)
    _, report = audio.mix(project, [{"samples": voice, "words": []}], [90], tmp_path, lambda: False)
    assert report["source_audio_scenes"] == [1]
    raw = audio.read_audio(tmp_path/"source.wav", lambda: False)
    mixed = audio.read_audio(tmp_path/"mix.wav", lambda: False)
    assert band(mixed, .2, 440) < .45 * band(raw, .2, 440)
    assert band(mixed, 2, 880) > .95 * band(raw, 2, 880)
    scene.pop("source_volume")
    other = tmp_path/"muted"
    other.mkdir()
    _, report = audio.mix(project, [{"samples": voice, "words": []}], [90], other, lambda: False)
    assert not (other/"source.wav").exists() and "source_audio_scenes" not in report


def test_no_audio_stream_is_reported(tmp_path):
    clip = tmp_path / "silent.mp4"
    run([*ffmpeg(), "-f", "lavfi", "-i", "testsrc2=size=160x240:rate=30:d=1", "-an", clip])
    project = {"title": "Silent", "fps": 30, "scenes": [{"asset_path": str(clip), "source_volume": 1}]}
    _, report = audio.mix(project, [{"samples": np.empty(0), "words": []}], [30], tmp_path, lambda: False)
    assert report["missing_source_audio"] == [1]
    assert not (tmp_path/"source.wav").exists()


def test_real_cut_with_trimmed_and_retimed_source(footage, tmp_path, monkeypatch):
    monkeypatch.setenv("REELFORGE_DATA_DIR", str(tmp_path))
    audio.write_wav(tmp_path/"music.wav", pulse_bed(1))  # Repeat over the edit.
    project = {"title": "Two notes", "fps": 30, "width": 288, "height": 512, "duration": 4,
               "music_path": str(tmp_path/"music.wav"), "language": "en",
               "scenes": [{"id": "a", "visual": "spectrum", "title": "A", "narration": "", "duration": 2.2},
                          {"id": "b", "visual": "spectrum", "title": "B", "narration": "", "duration": 1.8,
                           "transition": "cut on beat", "asset_path": footage,
                           "speed": 2, "trim_start": 1, "source_volume": .8}]}
    output = tmp_path / "edit"
    report = render_project(project, output)
    assert report["passed"], report
    cut, = report["mix"]["beat_cuts"]
    assert cut == {"scene": 2, "requested_frame": 66, "frame": 60, "matched": True}
    result = json.loads((output/"timeline.json").read_text("utf8"))
    assert "source.wav" in result["tracks"]["audio"]
    assert result["scenes"][1]["start"] == 2 and report["duration"] == 4
    source = audio.read_audio(output/"source.wav", lambda: False)
    assert len(source) == 4 * RATE and not source[:2*RATE].any()
    assert source[2*RATE] == source[-1] == 0
    assert band(source, 2.2, 880) > .06 and band(source, 3.2, 440) > .06
    final = audio.read_audio(output/"video.mp4", lambda: False)
    assert band(final, 2.2, 880) > .03 and band(final, 3.2, 440) > .03
