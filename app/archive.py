"""Portable storyboards carry the referenced inputs under content-addressed names."""
from copy import deepcopy
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import tempfile
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile
from zlib import error as DeflateError

from PIL import Image

from . import config, contracts, media, store

PATH_KEYS = ("asset_path","voice_path","narration_path","music_path","overlay_path","sfx_path")
MEDIA_IDS = ("asset_id","overlay_id","voice_id","music_id","sfx_id")


def build(db, row):
    project = store.summary(db,row,True)
    if not project["timeline"] or not project["timeline"].get("scenes"):
        raise ValueError("A storyboard is required before exporting")
    fd = tempfile.NamedTemporaryFile(delete=False,dir=config.DATA/"tmp",suffix=".zip")
    fd.close()
    path = Path(fd.name)
    try:
        export = db.execute("SELECT folder FROM exports WHERE project_id=? AND version=?",
                            (row["id"],row["version"])).fetchone()
        write_project(path,project["prompt"],project["timeline"],config.DATA/export[0] if export else None,db)
        return path
    except BaseException:
        path.unlink(missing_ok=True)
        raise


def write_project(path, prompt, original, folder, db=None):
    """Use the same portable format for studio exports and stand-alone demos."""
    timeline = deepcopy(original)
    assets = {}
    with ZipFile(path,"w",ZIP_DEFLATED,compresslevel=1) as archive:
        for item in [timeline,*timeline["scenes"]]:
            for key in PATH_KEYS:
                if not item.get(key):
                    continue
                if db is None:
                    raise ValueError("A studio asset library is required to package external inputs")
                source = Path(contracts.trusted_path(item[key]))
                with source.open("rb") as f:
                    digest = hashlib.file_digest(f,"sha256").hexdigest()
                name = f"media/{digest}{source.suffix.lower()}"
                if name not in assets:
                    record = db.execute(
                        "SELECT name,license,kind FROM assets WHERE path=? ORDER BY id=? DESC LIMIT 1",
                        (str(source),item.get(key.replace("_path","_id")))).fetchone()
                    assets[name] = dict(record) if record else {
                        "name":source.name,"license":"Provider-generated input. See project sources and provider terms."}
                    archive.write(source,name)
                if key=="voice_path" and not item.get("voice_id"):
                    item["rendered_voice"]=True
                item[key]=name
            for key in (*MEDIA_IDS,"thumbnail_url","project_id"):
                item.pop(key,None)
        if folder:
            add_dialogue(archive,timeline,assets,folder)
        manifest={"format":"reelforge/1","prompt":prompt,"timeline":timeline,"assets":assets}
        archive.writestr("project.json",store.dump(manifest))
        if folder:
            for filename in sorted(config.PUBLIC_FILES-{"timeline.json"}):
                file=folder/filename
                if file.is_file():
                    archive.write(file,"export/"+filename)


def add_dialogue(archive,timeline,assets,folder):
    for i,scene in enumerate(timeline["scenes"],1):
        source=folder/"dialogue"/f"{i:02}.wav"
        if not source.is_file():
            continue
        scene["words"]=json.loads(source.with_suffix(".json").read_text("utf8"))
        if scene.get("voice_path"):
            continue
        name=f"media/dialogue-{i:02}.wav"
        archive.write(source,name)
        scene["voice_path"]=name
        scene["rendered_voice"]=True
        assets[name]={"name":f"Dialogue {i:02}.wav","kind":"voiceover",
                      "license":"Synthesized locally for this production"}


def _storyboard(raw,db):
    # Resolve only the embedded files. Imported library IDs have no authority on this machine.
    if not isinstance(raw,dict) or not isinstance(raw.get("scenes"),list):
        raise ValueError("Missing project timeline")
    for item in [raw,*raw["scenes"]]:
        if not isinstance(item,dict) or any(key in item for key in MEDIA_IDS):
            raise ValueError("Archive media must be embedded, not linked by library ID")
    clean=contracts.timeline(raw,db)
    clean["mode"]="demo"
    for key in ("social","preset","cost"):
        if key in raw:
            if not isinstance(raw[key],dict):
                raise ValueError(f"Invalid project {key}")
            clean[key]=raw[key]
    for key in ("sources","hooks","disclosures"):
        if key in raw:
            if not isinstance(raw[key],list):
                raise ValueError(f"Invalid project {key}")
            clean[key]=raw[key]
    for key in ("topic","audience","series_title","music_style","aspect_ratio","platform"):
        if key in raw:
            clean[key]=contracts.bounded_text(raw[key],500,key,False)
    if "accent_color" in raw:
        color=contracts.bounded_text(raw["accent_color"],7,"accent color")
        if not re.fullmatch(r"#[0-9a-fA-F]{6}",color):
            raise ValueError("Invalid accent color")
        clean["accent_color"]=color
    if "speech_rate" in raw:
        clean["speech_rate"]=int(contracts.number(raw["speech_rate"],-5,5,"speech rate"))
    for dest,src in zip(clean["scenes"],raw["scenes"],strict=True):
        for key in ("query","visual_prompt","camera","voice_name"):
            if key in src:
                dest[key]=contracts.bounded_text(src[key],3000,key,False)
        if "source_ids" in src:
            if not isinstance(src["source_ids"],list):
                raise ValueError("Invalid source list")
            dest["source_ids"]=[contracts.bounded_text(s,200,"source ID") for s in src["source_ids"]]
    return clean


def _import_media(db,archive,member,note,rollback):
    info=archive.getinfo(member)
    if info.file_size>config.UPLOAD_LIMIT:
        raise ValueError("Imported asset exceeds the media size limit")
    if not isinstance(note,dict):
        raise ValueError("Invalid asset information")
    suffix=PurePosixPath(member).suffix.lower()
    name=contracts.bounded_text(note["name"],250,"asset name")
    license_text=contracts.bounded_text(note["license"],1600,"license")
    kind=contracts.bounded_text(note.get("kind",""),30,"asset kind",False)
    with tempfile.TemporaryDirectory(dir=config.DATA/"tmp") as folder:
        temporary=Path(folder)/("input"+suffix)
        with archive.open(info) as source, temporary.open("wb") as target:
            shutil.copyfileobj(source,target)
        try:
            rec=media.add_file(db,temporary,Path(name).stem[:240]+suffix,license_text,kind)
        except (OSError,Image.DecompressionBombError,SyntaxError) as exc:
            raise ValueError("Archive media cannot be decoded") from exc
        asset=media.asset(db,rec["id"],True)
        # media.add_file moves a new file into storage but leaves a duplicate in staging.
        # The import holds a SQLite write lock until all references have been validated.
        if not temporary.exists():
            rollback.callback(Path(asset["path"]).unlink,missing_ok=True)
        return asset


def unpack(db,path):
    try:
        with ExitStack() as rollback:
            pid=_unpack(db,path,rollback)
            rollback.pop_all()
            return pid
    except (DeflateError,RecursionError,EOFError) as exc:
        raise ValueError("Invalid project archive") from exc


def _unpack(db,path,rollback):
    with ZipFile(path) as archive:
        entries = archive.infolist()
        if len(entries)>220 or sum(e.file_size for e in entries)>config.ARCHIVE_LIMIT:
            raise ValueError("Archive exceeds the project import limit")
        if len({e.filename for e in entries})!=len(entries):
            raise ValueError("Duplicate archive entries")
        for e in entries:
            name = PurePosixPath(e.filename)
            if name.is_absolute() or ".." in name.parts or "\\" in e.filename or ":" in e.filename:
                raise ValueError("Invalid project archive path")
            if e.flag_bits&1 or e.compress_type not in {ZIP_DEFLATED,ZIP_STORED}:
                raise ValueError("Use an unencrypted project ZIP with stored or deflated files")
        if "project.json" not in archive.namelist() or archive.getinfo("project.json").file_size>1_000_000:
            raise ValueError("Missing or oversized project manifest")
        manifest = json.loads(archive.read("project.json"))
        if not isinstance(manifest,dict) or manifest.get("format")!="reelforge/1":
            raise ValueError("Unsupported archive format")
        raw = manifest["timeline"]
        clean = _storyboard(raw,db)
        prompt = contracts.bounded_text(manifest.get("prompt"),8000,"prompt")
        assets = manifest.get("assets",{})
        if not isinstance(assets,dict):
            raise ValueError("Invalid archive asset library")
        loaded = {}
        for dest,src in zip([clean,*clean["scenes"]],[raw,*raw["scenes"]]):
            for key in PATH_KEYS:
                member=src.get(key)
                if not member:
                    continue
                if (key=="music_path") != (src is raw):
                    raise ValueError("Unexpected media track position")
                if not isinstance(member,str) or not member.startswith("media/") or member not in assets:
                    raise ValueError("Missing archive media reference")
                suffix=PurePosixPath(member).suffix.lower()
                allowed={"image","video"} if key in {"overlay_path","asset_path"} else {"audio"}
                if media.EXTENSIONS.get(suffix) not in allowed:
                    raise ValueError("Invalid media type for this track")
                if member not in loaded:
                    loaded[member]=_import_media(db,archive,member,assets[member],rollback)
                asset=loaded[member]
                if key=="narration_path":
                    if src.get("voice_path"):
                        raise ValueError("Conflicting narration tracks")
                    key="voice_path"
                dest[key]=asset["path"]
                if key=="voice_path":
                    if "words" in src and src["words"]!=[]:
                        dest["words"]=contracts.recording_words(
                            src["words"],dest["narration"],asset["metadata"]["duration"])
                    if src.get("rendered_voice") is True:
                        dest["rendered_voice"]=True
                        continue
                dest[key.replace("_path","_id")]=asset["id"]
        return store.create_project(db,prompt,{"mode":"demo"},timeline=clean)
