from contextlib import contextmanager
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sqlite3
import uuid

from . import config


def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def uid():
    return uuid.uuid4().hex


def dump(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


@contextmanager
def database(write=False):
    connection = sqlite3.connect(config.DATA / "studio.sqlite3", timeout=15, isolation_level=None)
    connection.row_factory = sqlite3.Row
    try:
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        yield connection
        connection.commit()
    finally:
        connection.close()


def initialize():
    config.DATA.mkdir(parents=True, exist_ok=True)
    for subdir in ("assets", "renders", "tmp"):
        (config.DATA / subdir).mkdir(exist_ok=True)
    with sqlite3.connect(config.DATA / "studio.sqlite3", timeout=15) as db:
        db.execute("PRAGMA journal_mode=WAL")
        current = db.execute("PRAGMA user_version").fetchone()[0]
        for file in sorted(Path(__file__).with_name("migrations").glob("*.sql")):
            number = int(file.name.split("_")[0])
            if number > current:
                db.executescript(f"BEGIN IMMEDIATE;\n{file.read_text('utf-8')}\nPRAGMA user_version={number}; COMMIT;")


def settings(db):
    values = {"name": os.environ.get("REELFORGE_NAME", "ReelForge AI"), "theme": "dark",
              "language": "en", "default_mode": "demo", "default_duration": 30,
              "default_style": "Dark Cinematic", "budget_usd": 0}
    saved = db.execute("SELECT data FROM preferences WHERE id=1").fetchone()
    if saved:
        values.update(json.loads(saved[0]))
    return values


def profiles(db, category):
    return [dict(json.loads(row["data"]), id=row["id"]) for row in db.execute(
        "SELECT * FROM profiles WHERE category=? ORDER BY created_at DESC", (category,))]


def event(db, job_id, stage, message):
    db.execute("INSERT INTO events(job_id,stage,message,created_at) VALUES(?,?,?,?)",
               (job_id, stage, message, now()))


def enqueue(db, pid, kind="final"):
    job = db.execute("INSERT INTO jobs(project_id,status,stage,created_at,kind) VALUES(?,'queued','Queued',?,?)",
                     (pid, now(),kind)).lastrowid
    event(db, job, "Queued", "Waiting for the render worker")
    return job


def save_version(db, pid, timeline, reason):
    version = db.execute("SELECT version FROM projects WHERE id=?", (pid,)).fetchone()[0] + 1
    db.execute("INSERT INTO versions VALUES(?,?,?,?,?)", (pid, version, dump(timeline), reason, now()))
    db.execute("UPDATE projects SET version=?,title=?,updated_at=? WHERE id=?",
               (version, timeline["title"], now(), pid))
    return version


def current_timeline(db, pid):
    row = db.execute("SELECT timeline FROM versions WHERE project_id=? ORDER BY version DESC LIMIT 1",
                     (pid,)).fetchone()
    return json.loads(row[0]) if row else None


def create_project(db, prompt, options, title=None, timeline=None):
    pid = uid()
    db.execute("INSERT INTO projects(id,title,prompt,options,created_at,updated_at) VALUES(?,?,?,?,?,?)",
               (pid, title or prompt[:90], prompt, dump(options), now(), now()))
    if timeline:
        save_version(db, pid, timeline, "Imported storyboard")
    else:
        enqueue(db, pid)
    return pid


def summary(db, row, detail=False):
    pid = row["id"]
    job = db.execute("SELECT * FROM jobs WHERE project_id=? ORDER BY id DESC LIMIT 1", (pid,)).fetchone()
    export = db.execute("SELECT * FROM exports WHERE project_id=? AND version=?", (pid, row["version"])).fetchone()
    state = job["status"] if job else "draft"
    stage = job["stage"] if job else "Storyboard ready"
    if state == "completed" and not export and stage != "Dry run complete":
        state, stage = "draft", "Edits ready to render"
    files = {}
    if export:
        base = f"/api/projects/{pid}/files/"
        folder = config.DATA / export["folder"]
        files = {name: f"{base}{name}?v={row['version']}" for name in sorted(config.PUBLIC_FILES)
                 if (folder / name).is_file()}
    options = json.loads(row["options"])
    result = {"id":pid, "title":row["title"], "version":row["version"], "created_at":row["created_at"],
              "updated_at":row["updated_at"], "status":state, "stage":stage,
              "progress":job["progress"] if job and state != "draft" else 0, "error":job["error"] if job else None,
              "mode":options.get("mode","demo"), "thumbnail_url":files.get("thumbnail.jpg"),
              "video_url":files.get("video.mp4")}
    if detail:
        preview=db.execute("SELECT job_id,quality FROM previews WHERE project_id=? AND version=?",
                           (pid,row["version"])).fetchone()
        if preview:
            result["preview_url"]=f"/api/projects/{pid}/files/preview.mp4?v={row['version']}&j={preview['job_id']}"
            result["preview_quality"]=json.loads(preview["quality"])
            if not export and state=="draft":
                result["stage"]="Preview ready"
        result.update(prompt=row["prompt"], options=options, timeline=current_timeline(db,pid), files=files,
                      logs=[dict(r) for r in db.execute("SELECT e.stage,e.message,e.created_at FROM events e JOIN jobs j ON e.job_id=j.id WHERE j.project_id=? ORDER BY e.id DESC LIMIT 220",(pid,))][::-1],
                      versions=[dict(r) for r in db.execute("SELECT version,reason,created_at FROM versions WHERE project_id=? ORDER BY version DESC",(pid,))])
        timeline=result["timeline"]
        if timeline:
            if export:
                for i, scene in enumerate(timeline["scenes"],1):
                    scene["thumbnail_url"]=f"/api/projects/{pid}/frames/{row['version']}/{i}"
            result["cost"]=timeline.get("cost",{})
            if export and "quality.json" in files:
                result["quality"]=json.loads((folder/"quality.json").read_text("utf8"))
            if export and "creative-review.json" in files:
                result["review"]=json.loads((folder/"creative-review.json").read_text("utf8"))
    return result
