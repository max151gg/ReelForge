"""Exercise the actual service, SQLite queue, media processing and archives offline."""
from io import BytesIO
import json
from pathlib import Path
import time
from zipfile import ZipFile

from fastapi.testclient import TestClient
from PIL import Image
import pytest

from app import config, store
from app.main import app
from engine import audio
from engine.media import probe


@pytest.fixture
def local(tmp_path,monkeypatch):
    monkeypatch.setattr(config,"DATA",tmp_path)
    monkeypatch.setenv("REELFORGE_DATA_DIR",str(tmp_path))
    monkeypatch.setenv("REELFORGE_GRAPHICS_EDGE","288")
    for key in ("OPENAI_API_KEY","PEXELS_API_KEY","RUNWAYML_API_SECRET"):
        monkeypatch.delenv(key,raising=False)
    store.initialize()
    return tmp_path


@pytest.fixture
def client(local):
    with TestClient(app) as c:
        yield c


def create(c,prompt="What if Earth stopped rotating?",**opts):
    r=c.post("/api/projects",json={"prompt":prompt,"options":{"mode":"demo","duration":6,"width":288,"height":512,**opts}})
    assert r.status_code==201,r.text
    return "/api/projects/"+r.json()["id"]


def wait(c,base,expected="completed"):
    deadline=time.monotonic()+150
    while time.monotonic()<deadline:
        r=c.get(base).json()
        if r["status"] not in {"queued","running"}:
            assert r["status"]==expected,r
            return r
        time.sleep(.25)
    pytest.fail("The render worker timed out")


def test_real_project_revision_archive_and_reopen(client,local):
    base=create(client)
    first=wait(client,base)
    assert first["quality"]["passed"] and first["progress"]==100
    assert first["timeline"]["cost"]["calculated_usd"]==0
    assert first["review"]["status"]=="skipped"
    assert len(first["timeline"]["scenes"])==2
    scene=first["timeline"]["scenes"][0]
    assert client.get(scene["thumbnail_url"]).headers["content-type"]=="image/jpeg"
    assert client.get(first["files"]["video.mp4"],headers={"Range":"bytes=0-39"}).status_code==206
    words=client.get(first["files"]["words.json"]).json()
    assert words and words[-1]["end"]<=first["quality"]["duration"]
    assert all(a["end"]<=b["start"]+.005 for a,b in zip(words,words[1:]))
    for name in ("captions.srt","captions.vtt","captions.ass","music.wav","narration.wav","sfx.wav"):
        assert len(client.get(first["files"][name]).content)>40
    cache={p.name:p.stat().st_mtime_ns for p in (local/"scene-cache").glob("*.mp4")}
    second=client.post(base+"/revision",json={"instruction":"Make the music quieter."}).json()
    assert second["timeline"]["music_volume"]<first["timeline"]["music_volume"]
    assert second["status"]=="draft" and second["version"]==2
    assert client.patch(base,json={"title":"Stale","base_version":1}).status_code==409
    assert client.post(base+"/render").is_success
    wait(client,base)
    assert cache=={p.name:p.stat().st_mtime_ns for p in (local/"scene-cache").glob("*.mp4")}
    archive=client.get(base+"/archive")
    assert "export/video.mp4" in ZipFile(BytesIO(archive.content)).namelist()
    rep=client.post("/api/import",content=archive.content)
    assert rep.status_code==201,rep.text
    restored=client.post(base+"/restore",json={"version":1}).json()
    assert restored["timeline"]["music_volume"]==first["timeline"]["music_volume"]
    assert restored["version"]==3
    with store.database() as db:
        assert store.current_timeline(db,first["id"])["title"]==first["title"]
    assert client.post(base+"/duplicate").json()["id"]!=first["id"]
    assert client.delete(base).is_success
    assert client.get(base).status_code==404


def test_upload_replace_and_portable_asset(client):
    buf=BytesIO()
    Image.new("RGB",(320,400),(66,120,167)).save(buf,format="PNG")
    a=client.post("/api/assets",params={"name":"blue.png","license":"Authored test image"},content=buf.getvalue())
    assert a.status_code==201,a.text
    base=create(client,"Script: A blue field.",dry_run=True)
    initial=wait(client,base)["timeline"]
    scene=initial["scenes"][0]
    scene["asset_id"]=a.json()["id"]
    scene["asset_path"]="untrusted/file"
    changed=client.patch(base,json={"timeline":initial}).json()
    assert changed["timeline"]["scenes"][0]["asset_path"]!="untrusted/file"
    archive=client.get(base+"/archive")
    imported=client.post("/api/import",content=archive.content)
    assert imported.status_code==201,imported.text
    other="/api/projects/"+imported.json()["id"]
    assert client.post(other+"/render").is_success
    exported=wait(client,other)
    assert exported["quality"]["passed"]
    assert client.get(a.json()["url"]).content==buf.getvalue()


def test_security_budget_and_settings(client):
    assert client.post("/api/projects",json={"prompt":""}).status_code==422
    assert client.post("/api/settings",headers={"origin":"https://other.invalid"},json={}).status_code==403
    assert client.post("/api/settings",json={"name":"Frame Lab","language":"he","OPENAI_API_KEY":"never-save"}).is_success
    boot=client.get("/api/bootstrap").json()
    assert boot["name"]=="Frame Lab" and "never-save" not in json.dumps(boot)
    assert client.post("/api/providers/local/test",json={}).json()["ok"]
    assert client.post("/api/assets?name=bad.exe&license=none",content=b"x").status_code==422
    z=BytesIO()
    with ZipFile(z,"w") as arc:
        arc.writestr("../project.json","{}")
    assert client.post("/api/import",content=z.getvalue()).status_code==422
    base=create(client,"Fictional detective story",mode="balanced",provider="openai",dry_run=True)
    p=wait(client,base)
    assert p["timeline"]["dry_run"] and not p["timeline"]["scenes"]
    assert client.post(base+"/render").is_success
    assert "unavailable" in wait(client,base,"failed")["error"]


def test_recovery_and_cancel(local):
    with store.database(True) as db:
        pid=store.create_project(db,"What if Earth stopped rotating?",{"mode":"demo","dry_run":True})
        db.execute("UPDATE jobs SET status='running' WHERE project_id=?",(pid,))
    with TestClient(app) as c:
        p=wait(c,"/api/projects/"+pid)
        assert p["stage"]=="Dry run complete" and p["timeline"]["scenes"]
        base=create(c,duration=60)
        assert c.post(base+"/cancel").is_success
        wait(c,base,"cancelled")
        assert c.get("/api/health").json()["worker"]


def test_reference_analysis_and_profiles(client):
    movie=config.ROOT/"examples"/"hebrew"/"video.mp4"
    if not movie.exists():
        pytest.skip("Generate the Hebrew example first")
    response=client.post("/api/assets?name=style.mp4&kind=reference&license=original",content=movie.read_bytes())
    assert response.status_code==201,response.text
    aid=response.json()["id"]
    style=client.post("/api/styles/analyze",json={"asset_ids":[aid],"name":"Measured"}).json()
    assert style["references"][0]["sample_seconds"]==10
    assert style["references"][0]["motion"]>0
    assert client.post("/api/brands",json={"name":"Indigo","color":"#7788CC"}).is_success
    assert client.get("/api/bootstrap").json()["brands"][0]["name"]=="Indigo"
    assert client.delete("/api/styles/"+style["id"]).is_success


@pytest.mark.parametrize("name,dimensions,language", [("earth",(1080,1920),"en"),("hebrew",(720,1280),"he")])
def test_reference_exports(name,dimensions,language):
    folder=config.ROOT/"examples"/name
    if not (folder/"video.mp4").exists():
        pytest.skip("Render examples with engine.demo first")
    info=probe(folder/"video.mp4")
    v=next(s for s in info["streams"] if s["codec_type"]=="video")
    assert (v["width"],v["height"])==dimensions and v["codec_name"]=="h264"
    assert any(s["codec_name"]=="aac" and s["sample_rate"]=="48000" for s in info["streams"])
    quality=json.loads((folder/"quality.json").read_text("utf8"))
    assert quality["passed"] and quality["full_decode"] and quality["mean_frame_change"]>.1
    assert quality["words"]>5 and quality["peak_dbfs"]<0
    assert language=="he" or 25<=quality["duration"]<=35
    assert json.loads((folder/"timeline.json").read_text("utf8"))["language"]==language
