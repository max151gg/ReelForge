"""Real recordings, editable timings and local-only preview exports."""
import json
import time

from fastapi.testclient import TestClient
import numpy as np
import pytest

from app import config, store, contracts
from app.main import app
from engine import audio, transcription


@pytest.fixture
def client(tmp_path,monkeypatch):
    monkeypatch.setattr(config,"DATA",tmp_path)
    monkeypatch.setenv("REELFORGE_DATA_DIR",str(tmp_path))
    monkeypatch.setenv("REELFORGE_GRAPHICS_EDGE","288")
    for key in ("OPENAI_API_KEY","RUNWAYML_API_SECRET","PEXELS_API_KEY"):
        monkeypatch.delenv(key,raising=False)
    with TestClient(app) as c:
        yield c


def wait(client,endpoint):
    end=time.monotonic()+120
    while time.monotonic()<end:
        state=client.get(endpoint).json()
        if state["status"] not in ("queued","running"):
            assert state["status"] in ("draft","completed"),state["error"]
            return state
        time.sleep(.2)
    pytest.fail("Production timed out")


def take(client):
    sample=config.ROOT/"examples"/"earth"/"dialogue"/"01.wav"
    if not sample.is_file():
        pytest.skip("Build examples before testing a recorded take")
    response=client.post("/api/assets",params={"name":"take.wav","kind":"voiceover","license":"Demo take"},
                         content=sample.read_bytes())
    assert response.status_code==201
    return response.json()["id"]


def test_preview_does_not_replace_storyboard_or_publish_final(client):
    aid=take(client)
    words=json.loads((config.ROOT/"examples"/"earth"/"dialogue"/"01.json").read_text("utf8"))
    state=client.post("/api/projects",json={"prompt":"Script: Different words.",
            "options":{"mode":"demo","dry_run":True,"width":720,"height":1280,"duration":6}}).json()
    base="/api/projects/"+state["id"]
    timeline=wait(client,base)["timeline"]
    timeline["scenes"][0].update(voice_id=aid,narration=" ".join(w["text"] for w in words),words=words)
    timeline.update(subtitle_box=True,subtitle_group=3,subtitle_style="bold",subtitle_position=.63,
                    subtitle_scale=1.2,subtitle_keywords="ground")
    changed=client.patch(base,json={"timeline":timeline})
    assert changed.status_code==200, changed.text
    pending=changed.json()
    assert client.post(base+"/preview").is_success
    draft=wait(client,base)
    assert draft["status"]=="draft" and not draft["video_url"] and draft["version"]==pending["version"]
    assert draft["timeline"]==pending["timeline"]
    assert draft["preview_quality"]["passed"] and draft["preview_quality"]["height"]==640
    assert client.get(draft["preview_url"],headers={"Range":"bytes=0-39"}).status_code==206
    assert client.post(base+"/render").is_success
    final=wait(client,base)
    assert final["quality"]["height"]==1280 and final["status"]=="completed"
    assert final["timeline"]["scenes"][0]["words"]==words
    assert client.get(final["files"]["licenses.json"]).json()["assets"][0]["license"]=="Demo take"
    assert not final["timeline"]["dry_run"]
    captions=client.get(final["files"]["captions.ass"]).text
    assert r"\p1" in captions and r"\fscx86" in captions and ",806)" in captions
    changed=final["timeline"]
    changed["scenes"][0].update(voice_id=None,words=None)
    edited=client.patch(base,json={"timeline":changed}).json()
    assert "preview_url" not in edited
    assert "voice_path" not in edited["timeline"]["scenes"][0]
    assert "words" not in edited["timeline"]["scenes"][0]


def test_recording_timing_validation():
    for words in ([{"text":"a","start":0,"end":8}],
                  [{"text":"a","start":.2,"end":.1}],
                  [{"text":"b","start":0,"end":.1}],
                  [{"text":"a","start":0,"end":.2},{"text":"b","start":.1,"end":.4}]):
        with pytest.raises(ValueError):
            contracts.recording_words(words,"a",1)
    marks=audio.estimated_marks("Quiet sound",np.ones(24000,dtype=np.float32)*.003)
    assert marks[-1]["end"]==.5


def test_model_missing_or_invalid(client,monkeypatch):
    aid=take(client)
    monkeypatch.setenv("REELFORGE_WHISPER_MODEL",str(config.DATA/"absent"))
    assert client.post(f"/api/assets/{aid}/transcribe",json={"language":"en"}).status_code==503
    assert client.post(f"/api/assets/{aid}/transcribe",json={"language":"xx"}).status_code==422


def test_real_transcription(client):
    if not transcription.available_model():
        pytest.skip("No local faster-whisper installation")
    aid=take(client)
    result=client.post(f"/api/assets/{aid}/transcribe",json={"language":"en"})
    assert result.status_code==200, result.text
    data=result.json()
    assert data["provisional"] and len(data["words"])>=4
    assert any(w in data["text"].lower() for w in ("ground","spinning","moving"))
    assert contracts.recording_words(data["words"],data["text"],data["duration"])
