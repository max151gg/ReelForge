"""Reference analysis reads the real encoded picture and mixed sound."""
import json
import re

from fastapi.testclient import TestClient
import numpy as np
import pytest

from app import config, media
from app.main import app
from engine.audio import RATE, write_wav
from engine.media import ffmpeg, run


def clip(tmp_path, name, samples=None, color=None):
    destination=tmp_path/f"{name}.mp4"
    if color:
        video=f"color={color}:s=128x128:r=24:d=2"
    else:
        video=("color=red:s=128x128:r=24:d=1[r];color=blue:s=128x128:r=24:d=1[b];"
               "[r][b]concat=n=2:v=1:a=0")
    command=[*ffmpeg(),"-f","lavfi","-i",video]
    if samples is not None:
        wave=tmp_path/f"{name}.wav"
        write_wav(wave,samples)
        # Identical stereo channels must retain their levels during the mono analysis.
        command.extend(["-i",wave,"-af","pan=stereo|c0=c0|c1=c0","-c:a","aac"])
    run([*command,"-c:v","libx264","-threads","1","-pix_fmt","yuv420p",destination],timeout=30)
    return destination


def test_mixed_audio_metrics_and_distinct_colors(tmp_path,monkeypatch):
    monkeypatch.setattr(config,"DATA",tmp_path)
    monkeypatch.setenv("REELFORGE_DATA_DIR",str(tmp_path))
    axis=np.arange(RATE*2)/RATE
    tone=np.sin(2*np.pi*440*axis)
    pulse=clip(tmp_path,"pulse",tone*np.where(axis%.5>=.3,.4,.02))
    steady=clip(tmp_path,"steady",tone*.2,color="lime")
    with TestClient(app) as client:
        ids=[]
        for movie in (pulse,steady):
            reply=client.post("/api/assets",params={"name":movie.name,"kind":"reference",
                              "license":"Original synthetic color and audio test"},content=movie.read_bytes())
            assert reply.status_code==201,reply.text
            ids.append(reply.json()["id"])
        result=client.post("/api/styles/analyze",json={"asset_ids":ids,"name":"Two rhythms"})
        assert result.is_success,result.text
        profile=result.json()
        saved=client.get("/api/bootstrap").json()["styles"][0]
        assert saved["references"]==profile["references"]
        changes,flat=profile["references"]
        assert changes["cut_candidates"]==[1] and changes["cuts_per_minute"]==30
        assert changes["average_shot_seconds"]==1 and flat["average_shot_seconds"]==2
        assert len(changes["palette"])==2 and len(flat["palette"])==1
        assert len(profile["palette"])==3
        assert all(re.fullmatch("#[0-9a-f]{6}",color) for color in profile["palette"])
        active=changes["audio"]
        assert active["present"] and not active["silent"]
        assert active["sample_seconds"]==pytest.approx(2,abs=.05)
        assert 22<active["dynamic_range_db"]<30
        assert 5<active["energy_change_db"]<12
        assert 1.5<=active["transients_per_second"]<=2.5
        steady_audio=flat["audio"]
        assert steady_audio["transients_per_second"]==0
        assert steady_audio["dynamic_range_db"]<1 and steady_audio["energy_change_db"]<1
        assert -18<steady_audio["rms_dbfs"]<-16
        assert -16<steady_audio["peak_dbfs"]<-11


def test_no_audio_and_digital_silence_are_distinguished(tmp_path):
    blank=clip(tmp_path,"blank")
    quiet=clip(tmp_path,"silence",np.zeros(2*RATE))
    profile=media.analyze([{"kind":"reference","id":file.stem,"path":str(file)} for file in (blank,quiet)])
    json.dumps(profile,allow_nan=False)
    missing,silent=[item["audio"] for item in profile["references"]]
    assert not missing["present"] and missing["rms_dbfs"] is None
    assert missing["transients_per_second"] is None
    assert silent["present"] and silent["silent"]
    assert silent["rms_dbfs"]==-100 and silent["peak_dbfs"]==-100
    assert silent["dynamic_range_db"]==silent["energy_change_db"]==silent["transients_per_second"]==0


def test_dim_scene_changes_stand_out_from_motion_and_end_fade():
    jumps=np.array([2,1,1,1,6,1,1,2,2,10,5,1,2,7])
    brightness=np.full((len(jumps)+1,2,2),19)
    assert media._cut_candidates(jumps,brightness)==[1.25,2.5]
    assert media._cut_candidates(np.full(10,8),brightness)==[]
