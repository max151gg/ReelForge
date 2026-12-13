import json
import logging
import os
import re
import threading
import tempfile
from pathlib import Path

from . import config, media, store

log = logging.getLogger("reelforge.worker")


def project_licenses(timeline):
    """Credit actual timeline inputs, including replacements and imported speech."""
    assets={}
    with store.database() as db:
        for item in [timeline,*timeline["scenes"]]:
            for role in ("asset","music","sfx","voice","overlay","narration"):
                path=item.get(role+"_path")
                if not path:
                    continue
                row=db.execute("SELECT id FROM assets WHERE path=? ORDER BY id=? DESC LIMIT 1",
                               (path,item.get(role+"_id"))).fetchone()
                if row and row[0] not in assets:
                    record=media.asset(db,row[0])
                    assets[row[0]]={k:record[k] for k in ("name","kind","license","digest")}
    return {"assets":list(assets.values()),"sources":timeline.get("sources",[]),
            "motion":"ReelForge procedural graphics. Globe texture courtesy of Reto Stöckli, NASA/GSFC."}


class Interrupted(Exception):
    """Stop or cancellation at a production boundary."""


class Worker:
    def __init__(self):
        self.stop = threading.Event()
        self.ready = threading.Event()
        self.thread = None
        self.lock = None

    def start(self):
        self.stop.clear()
        self.lock = open(config.DATA/"worker.lock","a+b")
        self.lock.seek(0)
        try:
            if os.name=="nt":
                import msvcrt
                msvcrt.locking(self.lock.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(self.lock.fileno(),fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            self.lock.close()
            raise RuntimeError("Another studio worker already owns this data directory") from None
        with store.database(True) as db:
            db.execute("UPDATE jobs SET status='cancelled',stage='Cancelled' WHERE cancel=1 AND status IN ('running','queued')")
            db.execute("UPDATE jobs SET status='queued',stage='Recovering' WHERE status='running'")
        self.thread = threading.Thread(target=self.loop,name="render-worker",daemon=True)
        self.thread.start()

    def close(self):
        self.stop.set()
        self.ready.set()
        if self.thread:
            self.thread.join()
        if self.lock and not self.lock.closed:
            self.lock.close()

    def loop(self):
        while not self.stop.is_set():
            with store.database(True) as db:
                row = db.execute("SELECT id,project_id FROM jobs WHERE status='queued' ORDER BY id LIMIT 1").fetchone()
                if row:
                    db.execute("UPDATE jobs SET status='running' WHERE id=?", (row["id"],))
            if row:
                self.run(row["id"],row["project_id"])
            else:
                self.ready.wait(0.8)
                self.ready.clear()

    def run(self, job, pid):
        from .contracts import trusted_path
        last = ["",-1]

        def cancelled():
            if self.stop.is_set():
                return True
            with store.database() as db:
                return bool(db.execute("SELECT cancel FROM jobs WHERE id=?", (job,)).fetchone()[0])

        def update(stage, fraction):
            if cancelled():
                raise Interrupted()
            percent = min(99,max(0,round(100*float(fraction))))
            if last == [stage,percent]:
                return
            with store.database(True) as db:
                db.execute("UPDATE jobs SET stage=?,progress=? WHERE id=?",(str(stage),percent,job))
                if stage!=last[0]:
                    store.event(db,job,stage,stage)
            last[:]=[stage,percent]

        try:
            from studio_director import plan_project, prepare_media, cost_report
            from engine.render import render_project
            with store.database() as db:
                row = db.execute("SELECT * FROM projects WHERE id=?",(pid,)).fetchone()
                options = json.loads(row["options"])
                options["assets"] = [media.asset(db,aid,True) for aid in options.get("asset_ids",[])]
                for key,group,destination in (("brand_id","brands","brand"),("style_id","styles","style_profile")):
                    if options.get(key):
                        profile = db.execute("SELECT data FROM profiles WHERE id=? AND category=?",(options[key],group)).fetchone()
                        if profile:
                            options[destination]=json.loads(profile[0])
                timeline = store.current_timeline(db,pid)
                version = row["version"]
                preview = db.execute("SELECT kind FROM jobs WHERE id=?",(job,)).fetchone()[0]=="preview"
            options["project_id"]=pid
            if preview:
                # Never reserve funds or request new assets for an editorial preview.
                options.update(mode="demo",dry_run=False,provider="local",voice_provider="local",visual_provider="motion")
                prepare_media(timeline,options,lambda s,f:update(s,.02+.18*f),cancelled)
                if timeline.get("voice_provider")=="openai" and any(
                        s["narration"] and not s.get("voice_path") for s in timeline["scenes"]):
                    raise ValueError("A recorded take is required for previewing a changed cloud voice.")
            elif not timeline or (timeline.get("dry_run") and not timeline.get("scenes")):
                update("Understanding your idea",0.01)
                timeline = plan_project(row["prompt"],options,lambda s,f:update(s,0.02+0.24*f),cancelled)
                if cancelled():
                    raise Interrupted()
                with store.database(True) as db:
                    version = store.save_version(db,pid,timeline,"Initial production plan")
            elif not options.get("dry_run"):
                timeline["dry_run"]=False
                timeline["project_id"]=pid
                prepare_media(timeline,options,lambda s,f:update(s,.02+.24*f),cancelled)
            if options.get("dry_run"):
                self.finish(job,"completed","Dry run complete")
                return
            if timeline.get("music_path"):
                trusted_path(timeline["music_path"])
            logo_id=options.get("brand",{}).get("logo_id")
            logo=next((a for a in options["assets"] if a["kind"]=="logo"),None)
            if logo_id:
                with store.database() as db:
                    logo=media.asset(db,logo_id,True)
                if logo["kind"] not in media.KINDS["image"]:
                    raise ValueError("A brand logo needs to be an image")
            recordings=[a for a in options["assets"] if a["kind"]=="voiceover"]
            effects=[a for a in options["assets"] if a["kind"]=="sfx"]
            for i,scene in enumerate(timeline["scenes"]):
                if logo and not scene.get("overlay_path") and not scene.get("disable_overlay"):
                    scene.update(overlay_id=logo["id"],overlay_path=logo["path"],layout="logo")
                if i<len(recordings) and not scene.get("voice_path") and not scene.get("disable_recording"):
                    scene.update(voice_path=recordings[i]["path"],voice_id=recordings[i]["id"])
                if i<len(effects) and not scene.get("sfx_path") and not scene.get("disable_sfx"):
                    scene.update(sfx_path=effects[i]["path"],sfx_id=effects[i]["id"])
                for key in ("asset_path","voice_path","narration_path","overlay_path","sfx_path"):
                    if scene.get(key):
                        trusted_path(scene[key])
            if preview:
                root=config.DATA/"renders"/pid
                root.mkdir(parents=True,exist_ok=True)
                ratio=min(1,640/max(timeline["width"],timeline["height"]))
                for axis in ("width","height"):
                    timeline[axis]=max(2,round(timeline[axis]*ratio/2)*2)
                with tempfile.TemporaryDirectory(dir=config.DATA/"tmp") as temporary:
                    report=render_project(timeline,temporary,lambda s,f:update("Preview · "+s,.21+.78*f),cancelled)
                    if cancelled():
                        raise Interrupted()
                    (Path(temporary)/"video.mp4").replace(root/f"preview-{job}.mp4")
                with store.database(True) as db:
                    if db.execute("SELECT cancel FROM jobs WHERE id=?",(job,)).fetchone()[0]:
                        raise Interrupted()
                    db.execute("INSERT OR REPLACE INTO previews VALUES(?,?,?,?)",(pid,version,job,store.dump(report)))
                    self.finish(job,"completed","Preview ready",db)
                return
            folder = config.DATA/"renders"/pid/f"v{version}-j{job}"
            folder.mkdir(parents=True,exist_ok=True)
            update("Preparing the timeline",0.27)
            result = render_project(timeline,folder,lambda s,f:update(s,0.28+0.65*f),cancelled)
            if cancelled():
                raise Interrupted()
            if not all((folder/n).is_file() for n in ("video.mp4","quality.json","thumbnail.jpg")):
                raise RuntimeError("Renderer did not return a validated export")
            timeline=json.loads((folder/"timeline.json").read_text("utf8"))
            from .review import inspect, problems
            update("Reviewing the production",.94)
            timeline,folder,result,review=inspect(timeline,folder,options,result,update,cancelled)
            (folder/"creative-review.json").write_text(store.dump(review),"utf8")
            timeline.setdefault("cost",{}).update(cost_report(pid))
            (folder/"timeline.json").write_text(store.dump(timeline),"utf8")
            for name,data in (("timeline.json",timeline),("social.json",timeline.get("social",{})),
                              ("cost.json",timeline.get("cost",{"estimated_usd":0,"confirmed_usd":0})),
                              ("licenses.json",project_licenses(timeline))):
                if not (folder/name).is_file():
                    (folder/name).write_text(store.dump(data),"utf-8")
            with store.database(True) as db:
                if db.execute("SELECT cancel FROM jobs WHERE id=?",(job,)).fetchone()[0]:
                    raise Interrupted()
                db.execute("UPDATE versions SET timeline=? WHERE project_id=? AND version=?",(store.dump(timeline),pid,version))
                db.execute("INSERT OR REPLACE INTO exports VALUES(?,?,?,?)",(pid,version,str(folder.relative_to(config.DATA)),store.now()))
                findings=problems(result,review)
                if not findings:
                    self.finish(job,"completed","Completed",db)
                else:
                    self.finish(job,"review","Review required",db,error=" · ".join(findings))
        except Exception as exc:
            if cancelled() or isinstance(exc,Interrupted):
                self.finish(job,"queued" if self.stop.is_set() and not self.user_cancelled(job) else "cancelled",
                            "Interrupted" if self.stop.is_set() else "Cancelled")
            else:
                error = re.sub(r"(?i)(sk-[\w-]+|bearer\s+[\w.\-]+)","[redacted]",str(exc))[:700]
                for name in ("OPENAI_API_KEY","PEXELS_API_KEY","RUNWAYML_API_SECRET"):
                    if os.environ.get(name):
                        error = error.replace(os.environ[name],"[redacted]")
                log.error("production_failed job=%s type=%s",job,type(exc).__name__)
                self.finish(job,"failed","Production stopped",error=error or type(exc).__name__)

    def user_cancelled(self,job):
        with store.database() as db:
            return bool(db.execute("SELECT cancel FROM jobs WHERE id=?",(job,)).fetchone()[0])

    def finish(self,job,status,stage,db=None,error=None):
        if db is None:
            with store.database(True) as connection:
                return self.finish(job,status,stage,connection,error)
        db.execute("UPDATE jobs SET status=?,stage=?,ended_at=?,error=?,progress=CASE WHEN ?='completed' THEN 100 ELSE progress END WHERE id=?",
                   (status,stage,store.now(),error,status,job))
        store.event(db,job,stage,error or stage)
