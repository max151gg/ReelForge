"""End-to-end checks of the audio delivered by FFmpeg, including quiet inputs."""
import json

import numpy as np
import pytest

from engine import audio, mastering
from engine.media import RenderCancelled, probe
from engine.render import render_project


def tone(seconds):
    t = np.arange(round(seconds * audio.RATE)) / audio.RATE
    return .04 * np.sin(2 * np.pi * 500 * t)


def encode(tmp_path, samples):
    source, target = tmp_path / "mix.wav", tmp_path / "mix.m4a"
    audio.write_wav(source, samples)
    report = mastering.encode(source, target, len(samples) / audio.RATE, lambda: False)
    return report, target


def test_decoded_loudness_and_silence_boundaries(tmp_path):
    samples = tone(4)
    samples[round(.7 * audio.RATE):round(2.5 * audio.RATE)] = 0
    setting, target = encode(tmp_path, samples)
    assert setting["source_lufs"] < -28
    assert setting["mode"] in {"linear", "dynamic"}
    result, issues = mastering.inspect(target, [{"start": 1.3}], lambda: False)
    assert abs(result["integrated_lufs"] - mastering.TARGET_LUFS) < 1.5
    assert result["true_peak_dbtp"] < -1
    assert issues == ["Silence during timed dialogue"]
    gap, = result["silence_intervals"]
    assert gap["start"] == pytest.approx(.7, abs=.05)
    assert gap["end"] == pytest.approx(2.5, abs=.05)
    # A long intentional pause isn't a missing line.
    _, issues = mastering.inspect(target, [{"start": .2}, {"start": 2.8}], lambda: False)
    assert not issues


@pytest.mark.parametrize("silent", [True, False])
def test_no_infinite_gain_for_unmeasurable_loudness(tmp_path, silent):
    samples = np.zeros(audio.RATE) if silent else tone(.2)
    setting, target = encode(tmp_path, samples)
    assert setting["source_lufs"] is None and setting["gain_db"] == 0
    result, issues = mastering.inspect(target, [], lambda: False)
    json.dumps([setting, result], allow_nan=False)
    assert bool(issues) == silent
    if not silent:
        assert result["peak_dbfs"] < -27


def test_cancelled_before_measurement(tmp_path):
    with pytest.raises(RenderCancelled):
        mastering.encode(tmp_path / "mix.wav", tmp_path / "mix.m4a", 1, lambda: True)


def test_intersample_peaks_and_high_frequency_gain(tmp_path):
    # Four samples per cycle at 45 degrees deliberately miss the signal peaks.
    samples = 1.3 * np.sin(np.arange(audio.RATE) * np.pi / 2 + np.pi / 4)
    setting, target = encode(tmp_path, samples)
    original, issues = mastering.inspect(tmp_path / "mix.wav", [], lambda: False)
    assert original["true_peak_dbtp"] > original["peak_dbfs"] + 2
    assert issues and setting["source_lufs"] > 0 and setting["gain_db"] < 0
    corrected, issues = mastering.inspect(target, [], lambda: False)
    assert not issues
    assert corrected["true_peak_dbtp"] < -1


def test_render_muxes_and_measures_stereo_delivery(tmp_path, monkeypatch):
    monkeypatch.setenv("REELFORGE_DATA_DIR", str(tmp_path))
    take = tmp_path / "take.wav"
    audio.write_wav(take, tone(3))
    project = {"title": "Signal", "duration": 4, "width": 288, "height": 512,
               "fps": 30, "language": "en", "subtitle_position": .45,
               "scenes": [{"id": "s1", "title": "Signal", "visual": "spectrum",
                           "duration": 4, "narration": "One tone.", "voice_path": str(take)}]}
    output = tmp_path / "delivery"
    report = render_project(project, output)
    assert report["passed"], report
    assert report["mix"]["mastering"]["mode"] in {"linear", "dynamic"}
    assert abs(report["integrated_lufs"] - mastering.TARGET_LUFS) < 1.5
    assert report["true_peak_dbtp"] <= -1
    song = next(s for s in probe(output / "video.mp4")["streams"] if s["codec_type"] == "audio")
    assert song["channels"] == 2 and song["sample_rate"] == "48000"
    assert abs(float(song["duration"]) - 4) < .05
    assert not (output / "mix.m4a").exists()
    assert (output / "narration.wav").is_file()
