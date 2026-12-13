"""Offline tests exercise real FFmpeg filters, sampled audio and RTL cue alignment."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

import pytest

SKILLS = Path(__file__).resolve().parents[1]/"skills"


def module(skill,name):
    path = SKILLS/f"reelforge-{skill}"/"scripts"/f"{name}.py"
    spec = importlib.util.spec_from_file_location(name,path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


review = module("review","examine")
captions = module("subtitles","caption_audit")


@pytest.fixture(scope="module")
def clip(tmp_path_factory):
    path = tmp_path_factory.mktemp("skills")/"motion clip.mp4"
    subprocess.run(["ffmpeg","-v","error","-nostdin","-f","lavfi","-i","testsrc2=s=320x180:r=30:d=1.5",
                    "-f","lavfi","-i","sine=f=330:d=1.5","-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac",
                    "-ar","48000","-shortest",str(path)],check=True,timeout=30)
    return path


@pytest.mark.parametrize("effect","portrait split pip key dissolve wipe push flash zoom grade restore push-in ramp".split())
def test_real_media_edit(clip,tmp_path,effect):
    output = tmp_path/"edited.mp4"
    command = [sys.executable,SKILLS/"reelforge-edit/scripts/plates.py",effect,clip,output,
               "--width","360","--seconds","1","--start-x","0.1","--end-x","0.8"]
    if effect in {"split","pip","dissolve","push","wipe","flash","zoom","key"}:
        command += ["--second",clip]
    result = subprocess.run(command,capture_output=True,timeout=45)
    assert result.returncode == 0, result.stderr.decode("utf8","replace")
    summary = json.loads(result.stdout)
    assert (summary["width"],summary["height"]) == (360,640)
    assert output.stat().st_size > 500 and not summary["audio"]


def test_decode_audio_and_sheet(clip,tmp_path):
    sheet = tmp_path/"contact.jpg"
    result = review.examine(clip,sheet,4,True)
    assert result["decode"] == "passed"
    assert result["video"]["fps"] == 30
    assert -50 < result["audio"]["sample_peak_dbfs"] < 0
    assert result["samples"][1]["difference"] > 0
    assert sheet.read_bytes().startswith(b"\xff\xd8")
    with pytest.raises(ValueError,match="new contact sheet"):
        review.examine(clip,sheet,4)


def test_hebrew_srt(tmp_path):
    words = [{"text":"שלום", "start":.1, "end":.5},{"text":"Earth!", "start":.5,"end":1.25}]
    srt = "1\n00:00:00,100 --> 00:00:01,250\nשלום Earth!\n"
    file = tmp_path/"captions.vtt"
    assert captions.audit(words,srt,1.3,file)["words"] == 2
    assert "שלום Earth!" in file.read_text("utf-8")
    with pytest.raises(ValueError,match="drifts"):
        captions.audit(words,srt.replace("00,100","00,300"),1.3)
    with pytest.raises(ValueError,match="mismatch"):
        captions.audit(words,srt.replace("Earth!","Moon!"),1.3)
    with pytest.raises(ValueError,match="Invalid word"):
        captions.audit(words,srt,.9)
