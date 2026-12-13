"""Editable archives must carry their own inputs and retain scene-relative speech timing."""
from copy import deepcopy
from io import BytesIO
import json
from pathlib import Path
import time
from zipfile import ZipFile

from fastapi.testclient import TestClient
import numpy as np
import pytest

from app import archive, config, contracts, media, store
from app.main import app
from engine import audio, demo


@pytest.fixture
def client(tmp_path,monkeypatch):
    monkeypatch.setattr(config,"DATA",tmp_path)
    monkeypatch.setenv("REELFORGE_DATA_DIR",str(tmp_path))
    monkeypatch.setenv("REELFORGE_GRAPHICS_EDGE","288")
    for key in ("OPENAI_API_KEY","PEXELS_API_KEY","RUNWAYML_API_SECRET"):
        monkeypatch.delenv(key,raising=False)
    with TestClient(app) as api:
        yield api


def test_demo_archive_replays_original_speech(client,tmp_path):
    brief=deepcopy(demo.EARTH)
    brief.update(scenes=brief["scenes"][:1],duration=5,width=288,height=512)
    folder=tmp_path/"film"
    demo.produce(brief,folder,lambda *_:None)
    package=folder/"project.zip"
    with ZipFile(package) as zipped:
        assert zipped.testzip() is None
        assert zipped.read("export/video.mp4")==(folder/"video.mp4").read_bytes()
        assert json.loads(zipped.read("export/cost.json"))["calculated_usd"]==0
        assert "NASA" in json.loads(zipped.read("export/licenses.json"))["assets"][0]["credit"]
        assert json.loads(zipped.read("export/social.json"))["description"]
        expected=json.loads(zipped.read("project.json"))["timeline"]["scenes"][0]
        assert expected["rendered_voice"] and expected["words"]
        assert zipped.read(expected["voice_path"])==(folder/"dialogue"/"01.wav").read_bytes()
    response=client.post("/api/import",content=package.read_bytes())
    assert response.status_code==201,response.text
    project=response.json()
    scene=project["timeline"]["scenes"][0]
    assert "voice_id" not in scene and scene["words"]==expected["words"]
    base="/api/projects/"+project["id"]
    assert client.post(base+"/render").is_success
    deadline=time.monotonic()+90
    while time.monotonic()<deadline:
        result=client.get(base).json()
        if result["status"] not in ("running","queued"):
            break
        time.sleep(.15)
    assert result["status"]=="completed",result.get("error")
    assert result["quality"]["scenes"][0]["alignment"]=="supplied word timings"
    assert client.get(result["files"]["words.json"]).json()==json.loads((folder/"words.json").read_text("utf8"))
    assert client.get(result["video_url"],headers={"Range":"bytes=0-19"}).status_code==206
    changed=result["timeline"]
    changed["scenes"][0]["narration"]="Imagine the planet standing still."
    revision=client.patch(base,json={"timeline":changed}).json()["timeline"]["scenes"][0]
    assert "voice_path" not in revision and "words" not in revision


def test_uploaded_recording_music_and_sfx_are_rebound(client,tmp_path):
    raw=deepcopy(demo.HEBREW)
    scene=raw["scenes"][0]
    scene.update(narration="קו אור",words=[{"text":"קו","start":.05,"end":.2},
                                          {"text":"אור","start":.4,"end":.9}])
    with store.database(True) as db:
        for i,(item,role,kind) in enumerate(((raw,"music","music"),(scene,"sfx","sfx"),(scene,"voice","voiceover"))):
            path=tmp_path/(role+".wav")
            audio.write_wav(path,.1*np.sin(np.arange(audio.RATE)*(.03+.05*i)))
            rec=media.add_file(db,path,path.name,"Original audio",kind)
            item[role+"_id"]=rec["id"]
        clean=contracts.timeline(raw,db)
        archive.write_project(tmp_path/"take.zip","Recording",clean,None,db)
    with ZipFile(tmp_path/"take.zip") as zipped:
        manifest=json.loads(zipped.read("project.json"))
        for item in [manifest["timeline"],*manifest["timeline"]["scenes"]]:
            assert not set(archive.MEDIA_IDS)&set(item)
        assert {m["kind"] for m in manifest["assets"].values()}=={"voiceover","music","sfx"}
    response=client.post("/api/import",content=(tmp_path/"take.zip").read_bytes())
    assert response.status_code==201,response.text
    restored=response.json()["timeline"]
    assert restored["scenes"][0]["words"]==scene["words"]
    with store.database() as db:
        for before,after,role in ((clean,restored,"music"),(clean["scenes"][0],restored["scenes"][0],"sfx"),
                                  (clean["scenes"][0],restored["scenes"][0],"voice")):
            assert before[role+"_id"]!=after[role+"_id"]
            assert media.asset(db,after[role+"_id"])["license"]=="Original audio"
            assert Path(after[role+"_path"]).is_file()
        assert contracts.timeline(restored,db,restored)["scenes"][0]["words"]==scene["words"]


@pytest.mark.parametrize("key",[*archive.MEDIA_IDS,"voice_path","overlay_path","asset_path","music_path","sfx_path"])
def test_external_media_links_are_rejected(client,key):
    raw=deepcopy(demo.HEBREW)
    item=raw if key.startswith("music") else raw["scenes"][0]
    item[key]="untrusted" if key.endswith("_id") else "../not-in-project.wav"
    package=BytesIO()
    with ZipFile(package,"w") as zipped:
        zipped.writestr("project.json",store.dump({"format":"reelforge/1","prompt":"Test","timeline":raw}))
    result=client.post("/api/import",content=package.getvalue())
    assert result.status_code==422
    assert "Archive media" in result.text or "archive media" in result.text


def test_invalid_recording_timing_rolls_back_only_new_media(client,tmp_path):
    raw=deepcopy(demo.HEBREW)
    raw["music_path"]="media/music.wav"
    raw["scenes"][0].update(voice_path="media/take.wav",narration="קו",
                            words=[{"text":"קו","start":0,"end":2}])
    package=BytesIO()
    with ZipFile(package,"w") as zipped:
        notes={}
        for index,name in enumerate(("music.wav","take.wav")):
            take=tmp_path/name
            audio.write_wav(take,.1*np.sin(np.arange(audio.RATE)*(.03+.02*index)))
            zipped.write(take,"media/"+name)
            notes["media/"+name]={"name":name,"license":"Original audio"}
        zipped.writestr("project.json",store.dump({"format":"reelforge/1","prompt":"Test",
                                                  "timeline":raw,"assets":notes}))
    original=take.read_bytes()
    existing=client.post("/api/assets?name=take.wav&license=original",content=original).json()
    result=client.post("/api/import",content=package.getvalue())
    assert result.status_code==422 and "word end" in result.text
    assert client.get(existing["url"]).content==original
    assert len(list((tmp_path/"assets").iterdir()))==1
    assert not list((tmp_path/"tmp").iterdir())
    with store.database() as db:
        assert db.execute("SELECT count(*) FROM assets").fetchone()[0]==1


@pytest.mark.parametrize("film",["earth","hebrew"])
def test_shipped_archives_open_as_editable_projects(client,film):
    folder=config.ROOT/"examples"/film
    if not (folder/"project.zip").exists():
        pytest.skip("Render the demo packages with python -m engine.demo both")
    package=client.get(f"/examples/{film}/project.zip")
    assert package.is_success
    response=client.post("/api/import",content=package.content)
    assert response.status_code==201,response.text
    project=response.json()
    assert project["status"]=="draft" and project["mode"]=="demo"
    timeline=project["timeline"]
    assert timeline["social"]==json.loads((folder/"social.json").read_text("utf8"))
    assert timeline["cost"]==json.loads((folder/"cost.json").read_text("utf8"))
    for index,scene in enumerate(timeline["scenes"],1):
        assert scene["rendered_voice"] and scene["words"]
        assert Path(scene["voice_path"]).read_bytes()==(folder/"dialogue"/f"{index:02}.wav").read_bytes()
        assert scene["words"]==json.loads((folder/"dialogue"/f"{index:02}.json").read_text("utf8"))
