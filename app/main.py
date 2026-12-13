import asyncio
from collections import defaultdict, deque
from contextlib import asynccontextmanager
import json
import os
from pathlib import Path
import shutil
from threading import Lock
import time
from urllib.parse import urlsplit
from zipfile import BadZipFile

from fastapi import Body, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from starlette.background import BackgroundTask
from starlette.concurrency import run_in_threadpool
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import archive, config, contracts, media, store
from .worker import Worker

worker = Worker()


@asynccontextmanager
async def lifespan(app):
    store.initialize()
    worker.start()
    try:
        yield
    finally:
        await run_in_threadpool(worker.close)


app = FastAPI(title="ReelForge AI",version="1.0",lifespan=lifespan)
app.add_middleware(TrustedHostMiddleware,allowed_hosts=["localhost","127.0.0.1","[::1]","testserver"])
requests_by_ip = defaultdict(deque)
rate_guard = Lock()
speech_guard = Lock()


@app.middleware("http")
async def local_requests(request:Request, next_call):
    if request.method not in {"GET","HEAD","OPTIONS"}:
        origin = request.headers.get("origin")
        if origin and urlsplit(origin).netloc != request.headers.get("host"):
            return JSONResponse({"detail":"Use the local studio tab for changes"},403)
        if request.headers.get("sec-fetch-site")=="cross-site":
            return JSONResponse({"detail":"Cross-site changes are blocked"},403)
        raw = request.url.path in {"/api/assets","/api/import"}
        if not raw and int(request.headers.get("content-length","0") or 0)>512_000:
            return JSONResponse({"detail":"Request too large"},413)
        if not raw and "transfer-encoding" in request.headers and "content-length" not in request.headers:
            return JSONResponse({"detail":"Content-Length is required for JSON requests"},411)
        if raw and request.headers.get("content-type","").startswith(("text/plain","application/x-www-form-urlencoded","multipart/form-data")):
            return JSONResponse({"detail":"Upload a binary file"},415)
        key = request.client.host if request.client else "local"
        with rate_guard:
            recent = requests_by_ip[key]
            cutoff = time.monotonic()-60
            while recent and recent[0]<cutoff:
                recent.popleft()
            if len(recent)>=120:
                return JSONResponse({"detail":"Too many requests. Try again in one minute."},429)
            recent.append(time.monotonic())
    response = await next_call(request)
    response.headers["X-Content-Type-Options"]="nosniff"
    response.headers["Referrer-Policy"]="same-origin"
    response.headers["X-Frame-Options"]="DENY"
    response.headers["Content-Security-Policy"]="default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; media-src 'self' blob:; frame-ancestors 'none'; base-uri 'none'; object-src 'none'"
    return response


@app.exception_handler(ValueError)
async def invalid(request, exc):
    return JSONResponse({"detail":str(exc)},status_code=422)


def project(db,pid):
    row=db.execute("SELECT * FROM projects WHERE id=?",(pid,)).fetchone()
    if row is None:
        raise HTTPException(404,"Project not found")
    return row


def idle(db,pid):
    if db.execute("SELECT 1 FROM jobs WHERE project_id=? AND status IN ('queued','running')",(pid,)).fetchone():
        raise HTTPException(409,"Cancel or finish the active production first")


@app.get("/api/health")
def health():
    return {"studio":"reelforge","status":"ok","worker":bool(worker.thread and worker.thread.is_alive())}


@app.get("/api/costs")
def costs(project_id:str|None=None):
    from studio_director import cost_report
    return cost_report(project_id)


@app.get("/api/bootstrap")
def bootstrap():
    from studio_director import PRESETS, provider_status
    from engine.transcription import available_model
    with store.database() as db:
        settings=store.settings(db)
        projects=[store.summary(db,row) for row in db.execute("SELECT * FROM projects ORDER BY updated_at DESC")]
        assets=[media.asset(db,row[0]) for row in db.execute("SELECT id FROM assets ORDER BY created_at DESC")]
        return {"name":settings["name"],"projects":projects,"providers":provider_status(),"settings":settings,
                "transcription":available_model() is not None,
                "brands":store.profiles(db,"brands"),"styles":store.profiles(db,"styles"),"presets":list(PRESETS),
                "assets":assets,"stats":{"projects":len(projects),"completed":sum(p["status"]=="completed" for p in projects),
                "active":sum(p["status"] in {"queued","running"} for p in projects),
                "exports":db.execute("SELECT COUNT(*) FROM exports").fetchone()[0]}}


@app.post("/api/projects",status_code=201)
def new_project(body:dict):
    prompt=contracts.bounded_text(body.get("prompt"),8000,"prompt")
    with store.database(True) as db:
        prefs=store.settings(db)
        raw=body.get("options",{})
        if not isinstance(raw,dict):
            raise ValueError("Options must be an object")
        opts=contracts.options({"mode":prefs["default_mode"],"budget_usd":prefs["budget_usd"],
                                "style":prefs["default_style"],**raw})
        if "duration" not in opts and prefs["default_duration"]!=30:
            opts["duration"]=prefs["default_duration"]
        if opts["mode"]=="demo":
            opts.update(provider="local",visual_provider="motion",voice_provider="local")
        else:
            opts.setdefault("provider","openai")
            opts.setdefault("visual_provider","auto")
        for aid in opts.get("asset_ids",[]):
            media.asset(db,aid)
        pid=store.create_project(db,prompt,opts)
        result=store.summary(db,project(db,pid))
    worker.ready.set()
    return result


@app.get("/api/projects/{pid}")
def get_project(pid:str):
    with store.database() as db:
        return store.summary(db,project(db,pid),True)


@app.get("/api/projects/{pid}/events")
async def events(pid:str,request:Request):
    get_project(pid)
    async def stream():
        last=None
        while not await request.is_disconnected():
            state=await run_in_threadpool(get_project,pid)
            data=store.dump(state)
            if data!=last:
                yield "data: "+data+"\n\n"
                last=data
            if state["status"] not in {"running","queued"}:
                return
            await asyncio.sleep(1)
    return StreamingResponse(stream(),media_type="text/event-stream",headers={"Cache-Control":"no-cache"})


@app.patch("/api/projects/{pid}")
def edit_project(pid:str,body:dict):
    with store.database(True) as db:
        row=project(db,pid)
        idle(db,pid)
        if "base_version" in body and body["base_version"]!=row["version"]:
            raise HTTPException(409,"The storyboard changed. Reload this version before editing.")
        old=store.current_timeline(db,pid)
        title=contracts.bounded_text(body["title"],180,"title") if "title" in body else None
        if "timeline" in body:
            edited=contracts.timeline(body["timeline"],db,old)
            if title:
                edited["title"]=title
            store.save_version(db,pid,edited,"Storyboard edit")
        elif title:
            if old:
                old["title"]=title
                store.save_version(db,pid,old,"Renamed project")
            else:
                db.execute("UPDATE projects SET title=?,updated_at=? WHERE id=?",(title,store.now(),pid))
        return store.summary(db,project(db,pid),True)


@app.post("/api/projects/{pid}/{action}")
def project_action(pid:str,action:str,body:dict=Body(default={})):
    if action=="revision":
        from studio_director import revise_project
        with store.database() as db:
            initial=project(db,pid)
            idle(db,pid)
            old=store.current_timeline(db,pid)
            if not old:
                raise HTTPException(409,"Generate a storyboard first")
        instruction=contracts.bounded_text(body.get("instruction"),1600,"revision")
        change=revise_project(old,instruction,{**json.loads(initial["options"]),"project_id":pid})
    with store.database(True) as db:
        row=project(db,pid)
        if action=="cancel":
            db.execute("UPDATE jobs SET cancel=1 WHERE project_id=? AND status IN ('running','queued')",(pid,))
            db.execute("UPDATE jobs SET stage='Cancelled',status='cancelled',ended_at=? WHERE project_id=? AND status='queued'",(store.now(),pid))
        else:
            idle(db,pid)
            if action=="preview":
                if not (store.current_timeline(db,pid) or {}).get("scenes"):
                    raise HTTPException(409,"A storyboard is required for preview")
                store.enqueue(db,pid,"preview")
            elif action=="render":
                options=json.loads(row["options"])
                options["dry_run"]=False
                db.execute("UPDATE projects SET options=? WHERE id=?",(store.dump(options),pid))
                store.enqueue(db,pid)
            elif action=="restore":
                record=db.execute("SELECT timeline FROM versions WHERE project_id=? AND version=?",(pid,body.get("version"))).fetchone()
                if not record:
                    raise HTTPException(404,"Version not found")
                store.save_version(db,pid,json.loads(record[0]),f"Restored version {body['version']}")
            elif action=="revision":
                if initial["version"]!=row["version"]:
                    raise HTTPException(409,"The storyboard was edited during this revision")
                store.save_version(db,pid,change,"Revision · "+instruction[:120])
            elif action=="duplicate":
                old=store.current_timeline(db,pid)
                if not old:
                    raise HTTPException(409,"A storyboard is required for duplication")
                old["title"]=(old["title"][:165]+" · Copy")
                pid=store.create_project(db,row["prompt"],json.loads(row["options"]),timeline=old)
            else:
                raise HTTPException(404,"Unknown project action")
        result=store.summary(db,project(db,pid),True)
    worker.ready.set()
    return result


@app.delete("/api/projects/{pid}")
def delete_project(pid:str):
    with store.database(True) as db:
        row=project(db,pid)
        idle(db,pid)
        folder=(config.DATA/"renders"/row["id"]).resolve()
        if folder.parent != (config.DATA/"renders").resolve():
            raise ValueError("Invalid render folder")
        db.execute("DELETE FROM projects WHERE id=?",(pid,))
    if folder.is_dir():
        shutil.rmtree(folder)
    return {"deleted":True}


@app.get("/api/projects/{pid}/files/{filename}")
def get_file(pid:str,filename:str,v:int|None=None,download:bool=False):
    if filename not in config.PUBLIC_FILES:
        raise HTTPException(404)
    with store.database() as db:
        row=project(db,pid)
        if filename=="preview.mp4":
            preview=db.execute("SELECT job_id FROM previews WHERE project_id=? AND version=?",
                               (pid,v or row["version"])).fetchone()
            if not preview:
                raise HTTPException(404,"Preview unavailable for this version")
            file=config.DATA/"renders"/row["id"]/f"preview-{preview[0]}.mp4"
            if not file.is_file():
                raise HTTPException(404,"Missing preview")
            return FileResponse(file,filename=filename if download else None)
        export=db.execute("SELECT folder FROM exports WHERE project_id=? AND version=?",(pid,v or row["version"])).fetchone()
    path=config.DATA/export[0]/filename if export else None
    if not path or not path.is_file():
        raise HTTPException(404,"Export unavailable for this version")
    return FileResponse(path,filename=filename if download else None)


@app.get("/api/projects/{pid}/archive")
def export_archive(pid:str):
    with store.database() as db:
        path=archive.build(db,project(db,pid))
    return FileResponse(path,filename=f"reelforge-{pid[:8]}.zip",background=BackgroundTask(path.unlink,missing_ok=True))


@app.get("/api/projects/{pid}/frames/{version}/{index}")
def frame_file(pid:str,version:int,index:int):
    with store.database() as db:
        row=db.execute("SELECT folder FROM exports WHERE project_id=? AND version=?",(pid,version)).fetchone()
    if not row or not 1<=index<=48:
        raise HTTPException(404)
    path=config.DATA/row["folder"]/"frames"/f"scene-{index:02}.jpg"
    if not path.is_file():
        raise HTTPException(404)
    return FileResponse(path)


@app.post("/api/import",status_code=201)
async def import_archive(request:Request):
    path=await media.receive(request,config.ARCHIVE_LIMIT,".zip")
    def restore():
        try:
            with store.database(True) as db:
                pid=archive.unpack(db,path)
                return store.summary(db,project(db,pid),True)
        except (BadZipFile,KeyError,TypeError) as exc:
            raise ValueError("Invalid project archive") from exc
    try:
        return await run_in_threadpool(restore)
    finally:
        path.unlink(missing_ok=True)


@app.post("/api/assets",status_code=201)
async def upload(request:Request,name:str,license:str,kind:str=""):
    name=contracts.bounded_text(name,250,"file name")
    license=contracts.bounded_text(license,1600,"license")
    suffix=Path(name).suffix.lower()
    if suffix not in media.EXTENSIONS:
        raise ValueError("Unsupported asset type")
    path=await media.receive(request,config.UPLOAD_LIMIT,suffix)
    def persist():
        with store.database(True) as db:
            return media.add_file(db,path,name,license,kind)
    try:
        return await run_in_threadpool(persist)
    finally:
        path.unlink(missing_ok=True)


@app.get("/api/assets/{aid}/file")
def asset_file(aid:str):
    with store.database() as db:
        record=media.asset(db,aid,True)
    return FileResponse(record["path"])


@app.post("/api/assets/{aid}/transcribe")
def transcribe_recording(aid:str,body:dict):
    from engine.transcription import available_model, isolated
    language=body.get("language")
    if language not in ("en","he"):
        raise ValueError("Select English or Hebrew")
    with store.database() as db:
        asset=media.asset(db,aid,True)
    if asset["kind"] not in {"voiceover","audio"} or asset["metadata"]["duration"]>180:
        raise ValueError("Choose an audio recording up to three minutes long")
    model=available_model()
    if model is None:
        raise HTTPException(503,"Install requirements-speech.txt and configure REELFORGE_WHISPER_MODEL")
    source=contracts.trusted_path(asset["path"])
    if not speech_guard.acquire(blocking=False):
        raise HTTPException(409,"A transcription is already running. Try again shortly.")
    try:
        return isolated(source,model,language)
    except TimeoutError as exc:
        raise HTTPException(504,"Transcription timed out. Try a shorter recording.") from exc
    except RuntimeError as exc:
        raise ValueError("Could not transcribe. Check the local speech model and recording for audible speech.") from exc
    finally:
        speech_guard.release()


@app.post("/api/styles/analyze")
def style_analysis(body:dict):
    ids=body.get("asset_ids")
    if not isinstance(ids,list) or not 1<=len(ids)<=4:
        raise ValueError("Select one to four reference videos")
    with store.database() as db:
        refs=[media.asset(db,aid,True) for aid in ids]
    data=media.analyze(refs)
    data["name"]=body.get("name","Reference style")
    return save_profile("styles",data)


@app.post("/api/providers/{provider_id}/test")
def test_connection(provider_id:str):
    from studio_director import test_provider
    return test_provider(provider_id)


@app.post("/api/settings")
def change_settings(body:dict):
    with store.database(True) as db:
        prefs=store.settings(db)
        values={k:v for k,v in body.items() if k in prefs}
        if "default_mode" in values and values["default_mode"] not in contracts.MODES:
            raise ValueError("Invalid production mode")
        if values.get("theme","dark") not in {"dark","light","system"} or values.get("language","en") not in {"en","he"}:
            raise ValueError("Unsupported interface preference")
        for key in ("name","default_style"):
            if key in values:
                values[key]=contracts.bounded_text(values[key],100,key)
        if "budget_usd" in values:
            values["budget_usd"]=contracts.number(values["budget_usd"],0,1_000_000,"budget")
        if "default_duration" in values:
            values["default_duration"]=int(contracts.number(values["default_duration"],5,180,"duration"))
        prefs.update(values)
        db.execute("INSERT OR REPLACE INTO preferences VALUES(1,?)",(store.dump(prefs),))
        return prefs


@app.post("/api/{category}")
def save_profile(category:str,body:dict):
    if category not in {"styles","brands"}:
        raise HTTPException(404)
    data=dict(body)
    key=data.pop("id",None)
    data["name"]=contracts.bounded_text(body.get("name"),120,"name")
    if len(store.dump(data))>32_000:
        raise ValueError("Profile exceeds 32 KB")
    with store.database(True) as db:
        if key:
            if not db.execute("UPDATE profiles SET data=? WHERE id=? AND category=?",(store.dump(data),key,category)).rowcount:
                raise HTTPException(404,"Profile not found")
        else:
            key=store.uid()
            db.execute("INSERT INTO profiles VALUES(?,?,?,?)",(key,category,store.dump(data),store.now()))
    return dict(data,id=key)


@app.delete("/api/{category}/{key}")
def delete_profile(category:str,key:str):
    if category not in {"styles","brands"}:
        raise HTTPException(404)
    with store.database(True) as db:
        db.execute("DELETE FROM profiles WHERE id=? AND category=?",(key,category))
    return {"deleted":True}


app.mount("/static",StaticFiles(directory=config.ROOT/"web"/"static"),name="web-static")


@app.get("/examples/{demo}/{name}")
def demo_file(demo:str,name:str):
    if demo not in {"earth","hebrew"} or name not in config.PUBLIC_FILES | {"project.zip"}:
        raise HTTPException(404)
    target=config.ROOT/"examples"/demo/name
    if not target.is_file():
        raise HTTPException(404)
    return FileResponse(target)


@app.get("/")
def index():
    return FileResponse(config.ROOT/"web"/"index.html")
