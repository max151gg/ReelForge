"""Accept editable timeline fields and map media references through the asset library."""
from copy import deepcopy
import math
from pathlib import Path
import re

from . import config, media
from engine.composite import CUTS, TRANSITIONS, LOOKS

MODES = {"demo","economy","balanced","cinematic","custom"}


def number(value, low, high, label):
    if isinstance(value,bool) or not isinstance(value,(int,float,str)):
        raise ValueError(f"Invalid {label}")
    result = float(value)
    if not math.isfinite(result) or not low <= result <= high:
        raise ValueError(f"{label} must be between {low} and {high}")
    return result


def bounded_text(value, maximum, label, required=True):
    if not isinstance(value,str) or len(value)>maximum or (required and not value.strip()):
        raise ValueError(f"Invalid {label} (maximum {maximum} characters)")
    return value.strip()


def options(data):
    allowed = {"mode","duration","fps","language","width","height","resolution","aspect_ratio","platform",
               "provider","style","visual_provider","voice_provider","voice","budget_usd","brand_id","style_id",
               "asset_ids","music_volume","subtitle_color","subtitles","quality","dry_run","research","script",
               "subtitle_style","music_style","quality_target","max_retries","voice_speed"}
    result = {k:v for k,v in data.items() if k in allowed}
    if result.get("mode","demo") not in MODES:
        raise ValueError("Unknown production mode")
    for k,v in result.items():
        if k=="asset_ids":
            if not isinstance(v,list) or len(v)>24 or any(not isinstance(s,str) or len(s)>64 for s in v):
                raise ValueError("Invalid asset selection")
        elif not isinstance(v,(str,float,int,bool)) or isinstance(v,str) and len(v)>(5000 if k=="script" else 160):
            raise ValueError(f"Invalid {k}")
    if "duration" in result:
        number(result["duration"],5,180,"duration")
    for k in ("width","height"):
        if k in result:
            number(result[k],128,1920,k)
    if "fps" in result and result["fps"] not in (24,30,60):
        raise ValueError("Choose 24, 30 or 60 fps")
    if result.get("language","en") not in {"auto","en","he"}:
        raise ValueError("Unsupported language")
    if "budget_usd" in result:
        number(result["budget_usd"],0,1_000_000,"budget")
    if "max_retries" in result:
        result["max_retries"]=int(number(result["max_retries"],0,2,"max retries"))
    return result


def trusted_path(value):
    p = Path(value).resolve(strict=True)
    if not p.is_file() or not any(p.is_relative_to(config.DATA/sub) for sub in ("assets","provider-media")):
        raise ValueError("Media must come from the asset library or provider cache")
    if p.suffix.lower() not in media.EXTENSIONS:
        raise ValueError("Unrecognized media format")
    return str(p)


def recording_words(raw, narration, duration):
    if not isinstance(raw,list) or not 1<=len(raw)<=800:
        raise ValueError("Provide between 1 and 800 timed words")
    words=[]
    for item in raw:
        if not isinstance(item,dict):
            raise ValueError("Invalid timing track")
        start=number(item.get("start"),0,duration+.005,"word start")
        end=number(item.get("end"),0,duration+.005,"word end")
        if end-start<.009 or (words and start<words[-1]["end"]):
            raise ValueError("Words must have positive duration and may not overlap")
        words.append({"text":bounded_text(item.get("text"),1200,"word"),"start":start,"end":end})
    if " ".join(narration.split())!=" ".join(" ".join(w["text"] for w in words).split()):
        raise ValueError("The timing track must match the recording transcript")
    return words


def timeline(data, db, original=None):
    """Preserve director metadata while applying only editable compositor fields."""
    if not isinstance(data,dict):
        raise ValueError("A storyboard object is required")
    result = deepcopy(original or {})
    for key,limit in (("title",180),("style",120),("voice",160),("subtitle_style",100)):
        if key in data:
            result[key] = bounded_text(data[key],limit,key,required=key=="title")
    if "title" not in result:
        raise ValueError("A project title is required")
    result["language"] = data.get("language",result.get("language","en"))
    if result["language"] not in {"en","he"}:
        raise ValueError("Unsupported language")
    for key,default,low,high in (("duration",30,2,180),("width",1080,128,1920),("height",1920,128,1920),
                                ("fps",30,1,60),("music_volume",0.18,0,1)):
        val = number(data.get(key,result.get(key,default)),low,high,key)
        result[key] = int(val) if key in {"width","height","fps"} else val
    if result["width"]%2 or result["height"]%2 or result["fps"] not in {24,30,60}:
        raise ValueError("Use even frame dimensions and 24, 30, or 60 fps")
    color = data.get("subtitle_color",result.get("subtitle_color","#F8C867"))
    if not isinstance(color,str) or not re.fullmatch(r"#[0-9a-fA-F]{6}",color):
        raise ValueError("Enter a six-digit hex subtitle color")
    result.update(subtitle_color=color,subtitles=data.get("subtitles",result.get("subtitles",True)) is not False)
    for key,low,high in (("subtitle_position",.42,.84),("subtitle_scale",.65,1.5),("sfx_volume",0,1),
                         ("subtitle_group",1,9),("voice_speed",.6,1.4)):
        if key in data:
            value=number(data[key],low,high,key)
            result[key]=int(value) if key=="subtitle_group" else value
    if "subtitle_box" in data:
        result["subtitle_box"]=data["subtitle_box"] is True
    if "subtitle_keywords" in data:
        result["subtitle_keywords"]=bounded_text(data["subtitle_keywords"],220,"keywords",False)
    if "music_id" in data:
        if data["music_id"]:
            music=media.asset(db,data["music_id"],True)
            if music["kind"] not in media.KINDS["audio"]:
                raise ValueError("Select audio for the music track")
            result.update(music_id=music["id"],music_path=music["path"],disable_music_asset=False)
        else:
            result.pop("music_id",None)
            result.pop("music_path",None)
            result["disable_music_asset"]=True
    scenes = data.get("scenes")
    if not isinstance(scenes,list) or not 1<=len(scenes)<=48:
        raise ValueError("A storyboard needs 1 to 48 scenes")
    prior = {str(s["id"]):s for s in result.get("scenes",[])}
    edited, ids = [], set()
    for index,scene in enumerate(scenes):
        if not isinstance(scene,dict):
            raise ValueError("Invalid scene")
        sid = str(scene.get("id",index+1))
        if not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}",sid) or sid in ids:
            raise ValueError("Scene identifiers must be distinct")
        ids.add(sid)
        existing = prior.get(sid,{})
        s = deepcopy(existing)
        s.update(id=sid, title=bounded_text(scene.get("title",""),150,"scene title",False),
                 narration=bounded_text(scene.get("narration",""),1200,"narration",False),
                 visual=bounded_text(scene.get("visual",""),1500,"visual",False),
                 duration=number(scene.get("duration"),0.2,180,"scene duration"))
        for key,choices in (("transition",set(TRANSITIONS)|CUTS),("look",set(LOOKS)),("layout",{"pip","split","logo"})):
            if key in scene:
                value=bounded_text(scene[key],80,key).lower()
                if value not in choices:
                    raise ValueError(f"Unsupported {key}")
                s[key]=value
        for key,low,high in (("speed",.2,4),("trim_start",0,3600),("opacity",0,1),("overlay_width",.05,1),
                             ("source_volume",0,1),("freeze_tail",0,180),
                             ("audio_lead",0,10),("audio_tail",0,10)):
            if key in scene:
                s[key]=number(scene[key],low,high,key)
        if "keyframes" in scene:
            frames=scene["keyframes"]
            if not isinstance(frames,list) or len(frames)>12:
                raise ValueError("Use at most twelve overlay keyframes")
            keyframes=[]
            for pt in frames:
                if not isinstance(pt,dict):
                    raise ValueError("Invalid overlay keyframe")
                point={k:number(pt.get(k),0,180 if k=="t" else 1,k) for k in ("t","x","y")}
                for key,minimum,maximum in (("scale",.1,2),("opacity",0,1)):
                    if key in pt:
                        point[key]=number(pt[key],minimum,maximum,key)
                if keyframes and point["t"]<=keyframes[-1]["t"]:
                    raise ValueError("Keyframes must be in increasing time order")
                keyframes.append(point)
            s["keyframes"]=keyframes
        for role,allowed in (("overlay",media.KINDS["image"]|media.KINDS["video"]),
                             ("voice",media.KINDS["audio"]),("sfx",media.KINDS["audio"])):
            if role+"_id" in scene:
                aid=scene[role+"_id"]
                s["disable_"+("recording" if role=="voice" else role)]=not bool(aid)
                if aid:
                    if not isinstance(aid,str):
                        raise ValueError("Invalid media ID")
                    selected=media.asset(db,aid,True)
                    if selected["kind"] not in allowed:
                        raise ValueError(f"Invalid {role} media type")
                    s[role+"_id"]=aid
                    s[role+"_path"]=selected["path"]
                    if role=="voice":
                        s["voice_name"]=selected["name"]
                        s.pop("rendered_voice",None)
                else:
                    s.pop(role+"_id",None)
                    s.pop(role+"_path",None)
        if "asset_id" in scene:
            if scene["asset_id"]:
                selected = media.asset(db,scene["asset_id"],internal=True)
                if selected["kind"] not in media.KINDS["image"] | media.KINDS["video"]:
                    raise ValueError("A scene background needs an image or video asset")
                s.update(asset_id=selected["id"], asset_path=selected["path"])
                s.pop("visual_override",None)
            else:
                s.pop("asset_id",None)
                s.pop("asset_path",None)
                s["visual_override"]="motion"
        if s.get("voice_id"):
            if "words" in scene and scene["words"] is not None:
                recording=media.asset(db,s["voice_id"])
                s["words"]=recording_words(scene["words"],s["narration"],recording["metadata"]["duration"])
            elif ("words" in scene or s["narration"]!=existing.get("narration")
                  or s["voice_id"]!=existing.get("voice_id")):
                s.pop("words",None)
        elif (s["narration"] != existing.get("narration") or result.get("voice") != (original or {}).get("voice")
              or result.get("voice_speed") != (original or {}).get("voice_speed") or "voice_id" in scene):
            for key in ("voice_path","voice_name","narration_path","word_timestamps","words","rendered_voice"):
                s.pop(key,None)
        edited.append(s)
    if sum(s["duration"] for s in edited)>181:
        raise ValueError("Combined scene duration exceeds three minutes")
    result["scenes"]=edited
    return result
