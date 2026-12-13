"""Offline public-contract tests. No external service or billable operation is contacted."""
from concurrent.futures import ThreadPoolExecutor
import copy
from types import SimpleNamespace
from urllib.error import HTTPError

import pytest
from PIL import Image

import studio_director as director
from studio_director import providers
from studio_director.budget import BudgetError, Ledger, ProviderError, paid
from studio_director.local import local_draft
from studio_director.review import CATEGORIES


@pytest.fixture(autouse=True)
def isolated(monkeypatch,tmp_path):
    monkeypatch.setenv("REELFORGE_DATA_DIR",str(tmp_path))
    for key in ("OPENAI_API_KEY","OPENAI_MODEL","PEXELS_API_KEY","RUNWAYML_API_SECRET","REELFORGE_AI_REVIEW",
                "REELFORGE_MAX_JOB_USD","REELFORGE_MAX_DAY_USD","REELFORGE_MAX_MONTH_USD","REELFORGE_USD_ILS"):
        monkeypatch.delenv(key,raising=False)
    def offline(*args,**kwargs):
        pytest.fail("A test attempted to make a remote connection")
    monkeypatch.setattr(providers,"fetch",offline)
    monkeypatch.setattr(providers,"openai_client",offline)


def allow(monkeypatch,amount="1"):
    for period in ("JOB","DAY","MONTH"):
        monkeypatch.setenv("REELFORGE_MAX_"+period+"_USD",amount)


def earth(**opts):
    return director.plan_project("What if Earth stopped rotating?",dict(mode="demo",**opts))


def test_research_and_prompt_settings():
    t=director.plan_project("Create a 25-second explainer in Hebrew about Earth stopping",{"mode":"demo","fps":24})
    assert t["language"]=="he"
    assert len(t["scenes"])==5
    assert sum(round(s["duration"]*24) for s in t["scenes"])==25*24
    assert {s["id"] for s in t["sources"]}=={"earth-facts","inertia"}
    assert t["cost"]["calculated_usd"]==0
    assert t["cost"]["operations"]==[]
    assert "כדור" in t["title"]
    with pytest.raises(ValueError,match="Local demo"):
        director.plan_project("make an original profile of my neighborhood",{"mode":"demo"})


def test_demo_cannot_select_paid_providers(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY","never-used")
    allow(monkeypatch)
    t=earth(provider="openai",visual_provider="openai",voice_provider="openai")
    assert (t["provider"],t["visual_provider"],t["voice_provider"])==("local","motion","local")


@pytest.mark.parametrize("ratio,dimensions",[("1:1",(720,720)),("9:16",(720,1280)),("16:9",(1280,720))])
def test_script_and_dimensions(ratio,dimensions):
    t=director.plan_project("Script: Day fades. Stars begin to appear.",{"resolution":"720p","aspect_ratio":ratio})
    assert (t["width"],t["height"])==dimensions
    assert [s["narration"] for s in t["scenes"]]==["Day fades.","Stars begin to appear."]


def test_preset_brand_profile_does_not_mutate_globals():
    before=copy.deepcopy(director.PRESETS)
    assert len(before)==18
    t=earth(language="auto",brand={"language":"he","color":"#BA1234","disclaimers":"For demonstration."},
            style_profile={"scene_duration":3,"pace":"brisk"})
    assert t["language"]=="he" and t["subtitle_color"]=="#BA1234"
    assert t["preset"]["scene_seconds"]==3
    assert director.PRESETS==before
    assert "For demonstration." in t["social"]["description"]
    assert earth(style_profile={"scene_duration":3,"scene_seconds":2.5})["preset"]["scene_seconds"]==2.5
    with pytest.raises(ValueError,match="scene length"):
        earth(style_profile={"scene_seconds":0})


def test_untrusted_structured_results():
    draft=local_draft("Earth stops","en",{})
    director.validate_draft(draft,draft["sources"])
    draft["scenes"][0]["asset_path"]="untrusted.png"
    with pytest.raises(ProviderError,match="unexpected"):
        director.validate_draft(draft,draft["sources"])
    draft["scenes"][0].pop("asset_path")
    draft["scenes"][0]["source_ids"]=["unsupported"]
    with pytest.raises(ProviderError,match="outside"):
        director.validate_draft(draft,draft["sources"])
    with pytest.raises(ProviderError):
        director.validate_draft({"title":"incomplete"},[])
    with pytest.raises(ProviderError):
        director.validate_draft("arbitrary prose",[])


def test_project_revisions_and_invalidation():
    t=earth()
    t["scenes"][0].update(voice_path="old.wav",words=[{"text":"old"}])
    t["scenes"][3].update(asset_path="old.mp4")
    original=copy.deepcopy(t)
    result=director.revise_project(t,"Make the music quieter and change subtitles to yellow.")
    assert result["music_volume"]<t["music_volume"]
    assert result["subtitle_color"]=="#FFDF33"
    assert result["scenes"]==t["scenes"]
    assert t==original
    edited=director.revise_project(t,"Make the first three seconds more dramatic.")
    assert "voice_path" not in edited["scenes"][0]
    assert edited["scenes"][1:]==t["scenes"][1:]
    replaced=director.revise_project(t,"Replace scene four with orbit.")
    assert replaced["scenes"][3]["visual"]=="orbit"
    assert "asset_path" not in replaced["scenes"][3]
    assert replaced["scenes"][:3]==t["scenes"][:3]
    with pytest.raises(ValueError,match="licensed clip"):
        director.revise_project(t,"Replace scene four with realistic footage.")
    translated=director.revise_project(t,"Translate everything to Hebrew.")
    assert translated["language"]=="he" and "voice_path" not in translated["scenes"][0]
    short=director.revise_project(t,"Shorten the video to 25 seconds.")
    assert sum(s["duration"] for s in short["scenes"])==pytest.approx(25)
    assert sum(len(s["narration"]) for s in short["scenes"])<sum(len(s["narration"]) for s in t["scenes"])
    assert director.revise_project(short,"Translate to Hebrew")["language"]=="he"


@pytest.mark.parametrize("seconds,scenes",[(6,2),(12,3),(23,5),(30,5)])
def test_authored_duration_and_translation(seconds,scenes):
    poem=director.plan_project(f"Make a {seconds}-second First Light motion poem",{"mode":"demo"})
    assert len(poem["scenes"])==scenes
    translated=director.revise_project(poem,"Translate everything to Hebrew")
    assert translated["scenes"][0]["narration"]==translated["hooks"][0]
    assert translated["language"]=="he"


def test_cancel_and_unavailable():
    with pytest.raises(InterruptedError):
        director.plan_project("First light",{},cancelled=lambda:True)
    with pytest.raises(ProviderError,match="unavailable"):
        director.plan_project("A new short",{"mode":"balanced","provider":"openai"})
    assert not providers.test_provider("pexels")["ok"]
    assert providers.test_provider("local")["ok"]


def test_dry_run_is_offline():
    preview=director.plan_project("A new short",{"mode":"cinematic","provider":"openai",
                       "visual_provider":"runway","duration":30,"dry_run":True})
    assert preview["scenes"]==[]
    assert preview["cost"]["line_items_usd"]["video"]==pytest.approx(3.6)
    assert preview["cost"]["line_items_usd"]["director"]==pytest.approx(.06)
    assert preview["cost"]["operations"]==[]


def test_paid_cache_reservation_and_ils(monkeypatch):
    ledger=Ledger()
    with pytest.raises(BudgetError):
        ledger.reserve("a","request","voice",.10)
    allow(monkeypatch)
    monkeypatch.setenv("REELFORGE_USD_ILS","3.5")
    calls=[]
    def operation(key):
        calls.append(key)
        return {"test":"output"},.1,{"tokens":10}
    for _ in range(2):
        assert paid(ledger,"a","test",{"prompt":"hello"},.15,.5,operation)=={"test":"output"}
    report=ledger.report("a")
    assert len(calls)==1 and report["display_ils"]==.35 and report["confirmed_usd"] is None
    assert report["remaining_server_usd"]=={"project":.9,"day":.9,"month":.9}
    with pytest.raises(BudgetError):
        ledger.reserve("a","two","test",.41,.50)
    with pytest.raises(BudgetError,match="daily"):
        ledger.reserve("b","two","test",.91)
    monkeypatch.setenv("REELFORGE_MAX_DAY_USD","100")
    with pytest.raises(BudgetError,match="monthly"):
        ledger.reserve("b","two","test",.91)


def test_concurrent_spend_control(monkeypatch):
    allow(monkeypatch)
    ledger=Ledger()
    def charge(i):
        try:
            ledger.reserve(str(i),str(i),"image",.6)
            return True
        except BudgetError:
            return False
    with ThreadPoolExecutor(max_workers=4) as pool:
        assert sum(pool.map(charge,range(4)))==1
    assert ledger.report()["reserved_usd"]==.6


def test_lost_response_is_not_retried(monkeypatch):
    allow(monkeypatch)
    ledger=Ledger()
    def interrupted(key):
        raise TimeoutError()
    with pytest.raises(ProviderError):
        paid(ledger,"test","voice","one",.2,.9,interrupted)
    with pytest.raises(ProviderError,match="pending"):
        paid(ledger,"test","voice","one",.2,.9,interrupted)
    assert ledger.report()["reserved_usd"]==.2


def test_remote_job_retains_reservation_on_polling_error(monkeypatch):
    allow(monkeypatch)
    ledger=Ledger()
    def rejected(key):
        raise HTTPError("https://example.org",429,"Refused",{},None)
    def polling_failed(key):
        ledger.remote("a",key,"remote-id")
        rejected(key)
    for kind,fn in (("before",rejected),("after",polling_failed)):
        with pytest.raises(ProviderError):
            paid(ledger,"a",kind,{"condition":"429"},.1,.9,fn)
    report=ledger.report()
    assert report["reserved_usd"]==.1
    assert {o["status"] for o in report["operations"]}=={"released","uncertain"}


def test_model_access_fallback(monkeypatch):
    def retrieve(model):
        if model=="gpt-6.3-astra":
            exc=RuntimeError()
            exc.status_code=404
            raise exc
        return {"id":model}
    client=SimpleNamespace(models=SimpleNamespace(retrieve=retrieve))
    assert providers.choose_model(client)=="gpt-5.4-mini"
    monkeypatch.setenv("OPENAI_MODEL","gpt-6.3-astra")
    with pytest.raises(ProviderError):
        providers.choose_model(client)


def test_download_allowlist():
    for url in ("file:///tmp/asset","https://pexels.com.bad.example/","https://evil@videos.pexels.com/",
                "https://videos.pexels.com:8888/","http://videos.pexels.com/"):
        assert not providers.authorized_host(url,set(),("pexels.com",))
    assert providers.authorized_host("https://videos.pexels.com/v.mp4",set(),("pexels.com",))


def test_review_uses_actual_frames_and_opt_in(monkeypatch,tmp_path):
    t=earth()
    options={"project_id":"test","provider":"openai","mode":"balanced","budget_usd":0}
    assert director.review_project(t,tmp_path,options)["status"]=="skipped"
    monkeypatch.setenv("REELFORGE_AI_REVIEW","1")
    assert director.review_project(t,tmp_path,dict(options,mode="demo"))["status"]=="skipped"
    assert director.review_project(t,tmp_path,options)["status"]=="unavailable"
    (tmp_path/"frames").mkdir()
    for index in range(1,6):
        Image.new("RGB",(90,160),(index*33,35,40)).save(tmp_path/"frames"/f"scene-{index:02}.jpg")
    def inspect(*args,**kwargs):
        assert len(set(kwargs["frames"]))==5
        return {"model":"test fixture","data":{"overall_score":70,"categories":{key:70 for key in CATEGORIES},
                "issues":[{"scene":2,"severity":"minor","problem":"contrast","fix":"lighten title"}],"summary":"Test review"}}
    monkeypatch.setattr(providers,"complete_structured",inspect)
    report=director.review_project(t,tmp_path,options)
    assert report["status"]=="reviewed"
    assert report["issues"][0]["timestamp"]==round(t["scenes"][0]["duration"],3)


def test_skip_remote_asset_for_motion_override(monkeypatch):
    t=earth()
    t["visual_provider"]="runway"
    for scene in t["scenes"]:
        scene["asset_path"]="old.mp4"
    t=director.revise_project(t,"Replace scene two with orbit")
    director.prepare_media(t,{"mode":"custom","visual_provider":"auto"})
    assert t["scenes"][0]["asset_path"]=="old.mp4"
    assert "asset_path" not in t["scenes"][1] and t["scenes"][1]["visual"]=="orbit"


def test_selected_recording_prevents_redundant_voice_generation():
    t=director.plan_project("Script: This is my voice.",{"mode":"demo"})
    director.prepare_media(t,{"mode":"custom","voice_provider":"openai","visual_provider":"motion",
         "assets":[{"id":"recording","kind":"voiceover","name":"Narration","path":"local.wav"}]})
    assert t["scenes"][0]["voice_path"]=="local.wav"


def test_openai_response_schema_usage_and_cache(monkeypatch):
    allow(monkeypatch)
    calls=[]
    def create(**params):
        calls.append(params)
        return SimpleNamespace(status="completed",output_text='{"title":"fixture"}',id="local-fixture",
                     usage=SimpleNamespace(input_tokens=1000,output_tokens=100,input_tokens_details=SimpleNamespace(cached_tokens=0)))
    obj=SimpleNamespace(models=SimpleNamespace(retrieve=lambda model:None),responses=SimpleNamespace(create=create))
    monkeypatch.setattr(providers,"openai_client",lambda:obj)
    for _ in range(2):
        result=providers.complete_structured("test",{"brief":"demo"},providers.object_schema({"title":providers.STRING}),
                            project="fixture",kind="test",budget=.75)
        assert result["data"]=={"title":"fixture"}
    assert len(calls)==1 and calls[0]["text"]["format"]["strict"] is True and calls[0]["store"] is False
    assert Ledger().report("fixture")["calculated_usd"]==.012
