"""Media intake, content-addressed storage and measured editing profiles."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from PIL import Image

from . import config, store

EXTENSIONS = {
    ".jpg": "image", ".jpeg": "image", ".png": "image", ".webp": "image",
    ".mp4": "video", ".mov": "video", ".webm": "video",
    ".wav": "audio", ".mp3": "audio", ".m4a": "audio", ".ogg": "audio",
}
KINDS = {"video": {"video","footage","reference"}, "image":{"image","logo","product"},
         "audio":{"audio","music","sfx","voiceover"}}
FORMATS = "mov,matroska,webm,wav,mp3,ogg,image2,png_pipe,jpeg_pipe,webp_pipe"


def probe(path):
    result = subprocess.run(["ffprobe", "-v", "error", "-protocol_whitelist", "file,pipe",
                             "-format_whitelist", FORMATS, "-show_format", "-show_streams",
                             "-of", "json", str(path)], capture_output=True, timeout=15)
    if result.returncode:
        raise ValueError("This file could not be decoded as supported media")
    return json.loads(result.stdout)


def add_file(db, path, name, license_text, kind=""):
    suffix = Path(name).suffix.lower()
    base_kind = EXTENSIONS.get(suffix)
    if not base_kind or not license_text.strip():
        raise ValueError("Choose a supported media file and describe its source or license")
    kind = kind or base_kind
    if kind not in KINDS[base_kind]:
        raise ValueError("The selected media role does not match its file type")
    if base_kind == "image":
        with Image.open(path) as img:
            if img.width * img.height > 40_000_000:
                raise ValueError("Image exceeds 40 megapixels")
            if img.format != {".jpg":"JPEG",".jpeg":"JPEG",".webp":"WEBP",".png":"PNG"}[suffix]:
                raise ValueError("Image format does not match its extension")
            meta = {"width":img.width, "height":img.height}
            img.verify()
    else:
        info = probe(path)
        streams = info["streams"]
        stream = next((s for s in streams if s.get("codec_type")==base_kind), None)
        if not stream:
            raise ValueError("No matching audio or video stream")
        if base_kind == "video" and stream.get("codec_name") not in {"h264","hevc","vp8","vp9","av1","mpeg4","prores"}:
            raise ValueError("Unsupported video codec")
        meta = {key:stream[key] for key in ("width","height","codec_name","sample_rate") if key in stream}
        meta["duration"] = float(info["format"].get("duration",0))
        if not 0 < meta["duration"] <= 3600 or meta.get("width",0)*meta.get("height",0)>34_000_000:
            raise ValueError("Media exceeds studio intake limits")
    hasher = sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024*1024),b""):
            hasher.update(chunk)
    digest = hasher.hexdigest()
    target = config.DATA / "assets" / (digest + suffix)
    if not target.exists():
        path.replace(target)
    aid = store.uid()
    db.execute("INSERT INTO assets VALUES(?,?,?,?,?,?,?,?)", (aid,name[:250],kind,str(target),
               license_text[:1600],digest,store.dump(meta),store.now()))
    return asset(db,aid)


def asset(db, aid, internal=False):
    if not isinstance(aid,str) or len(aid)>64:
        raise ValueError("Invalid asset ID")
    row = db.execute("SELECT * FROM assets WHERE id=?", (aid,)).fetchone()
    if not row:
        raise ValueError("Asset is missing")
    result = {k:row[k] for k in ("id","name","kind","license","digest","created_at")}
    result.update(metadata=json.loads(row["metadata"]),url=f"/api/assets/{aid}/file")
    if internal:
        result["path"]=row["path"]
    return result


async def receive(request, limit, suffix):
    """Spool request bodies in bounded chunks, including chunked uploads."""
    path = None
    try:
        with tempfile.NamedTemporaryFile(dir=config.DATA/"tmp", suffix=suffix, delete=False) as f:
            path = Path(f.name)
            size = 0
            async for chunk in request.stream():
                size += len(chunk)
                if size > limit:
                    raise ValueError("Upload exceeds the configured size limit")
                f.write(chunk)
        if not size:
            raise ValueError("The uploaded file is empty")
        return path
    except BaseException:
        if path:
            path.unlink(missing_ok=True)
        raise


def _palette(frames):
    """Return common, visually distinct colors without inventing swatches for flat footage."""
    image=Image.fromarray(frames.reshape(-1,frames.shape[-2],3))
    quantized=image.quantize(colors=16,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE)
    rgb=np.array(quantized.getpalette(),dtype=np.int32).reshape(-1,3)
    selected=[]
    for count,index in sorted(quantized.getcolors(),reverse=True):
        if count<image.width*image.height*.001:
            break
        color=rgb[index]
        if all(np.sum((other-color)**2)>=32**2 for other in selected):
            selected.append(color)
        if len(selected)==5:
            break
    return ["#%02x%02x%02x"%tuple(c) for c in selected]


def _audio_profile(path):
    """Analyze the first mixed audio stream. Transients may come from any sound source."""
    result={"present":False,"silent":None,"sample_seconds":0,"rms_dbfs":None,"peak_dbfs":None,
            "dynamic_range_db":None,"energy_change_db":None,"transients_per_second":None}
    if not any(s.get("codec_type")=="audio" for s in probe(path)["streams"]):
        return result
    rate=16000
    command=["ffmpeg","-v","error","-nostdin","-threads","1","-protocol_whitelist","file,pipe",
             "-format_whitelist",FORMATS,"-i",path,"-map","0:a:0","-t","90","-vn","-sn","-dn",
             "-af",f"aresample=ochl=mono:rematrix_maxval=1:osr={rate}","-f","f32le","pipe:1"]
    run=subprocess.run(command,capture_output=True,timeout=90)
    if run.returncode or not run.stdout:
        raise ValueError("The audio stream in this reference could not be decoded")
    samples=np.frombuffer(run.stdout,dtype="<f4")
    if not np.isfinite(samples).all():
        raise ValueError("Invalid audio samples in this reference")
    duration=len(samples)/rate
    peak=float(np.abs(samples).max())
    power=np.square(samples,dtype=np.float64)

    def dbfs(mean_square):
        return 10*np.log10(np.maximum(mean_square,1e-10))

    def levels(block):
        # Include a short recording, but omit its final partial block when full ones exist.
        if len(power)<block:
            return np.array([dbfs(power.mean())])
        return dbfs(power[:len(power)//block*block].reshape(-1,block).mean(axis=1))

    envelope=levels(rate//10)
    low,high=np.percentile(envelope,[10,90])
    change=float(np.abs(np.diff(envelope)).mean()) if len(envelope)>1 else 0
    # A transient rises at least 8 dB above a trailing 100 ms median. Group rises
    # within 100 ms and ignore low-level codec noise.
    fast=levels(rate//50)
    events=0
    if len(fast)>5:
        windows=np.lib.stride_tricks.sliding_window_view(fast,6)
        rises=windows[:,-1]-np.median(windows[:,:-1],axis=1)
        candidates=np.flatnonzero((rises>=8)&(windows[:,-1]>=max(-52,fast.max()-35)))
        if candidates.size:
            events=1+int(np.count_nonzero(np.diff(candidates)>5))
    result.update(present=True,silent=peak<1e-4,sample_seconds=round(duration,3),
                  rms_dbfs=round(float(dbfs(power.mean())),2),peak_dbfs=round(float(dbfs(peak**2)),2),
                  dynamic_range_db=round(float(high-low),2),energy_change_db=round(change,2),
                  transients_per_second=round(events/duration,2))
    return result


def _cut_candidates(delta,gray):
    """Find local changes above the surrounding motion floor, including dim scenes."""
    cuts=[]
    brightness=gray.mean(axis=(1,2))
    for i,change in enumerate(delta):
        if change<5:
            continue
        # Suppress weak opening/closing fades and keep just the peak of a dissolve.
        if (i==0 or i==len(delta)-1) and change<35:
            continue
        if (i and delta[i-1]>=change) or (i+1<len(delta) and delta[i+1]>change):
            continue
        nearby=np.concatenate([delta[max(0,i-4):i],delta[i+1:i+5]])
        floor=float(np.median(nearby)) if nearby.size else 0
        if change>35 or change>max(2.6*floor,.15*max(brightness[i:i+2])):
            cuts.append(round((i+1)/4,2))
    return cuts


def analyze(references):
    """Uniform quarter-second samples. Durations and hard-cut candidates are estimates."""
    profiles = []
    samples = []
    for ref in references:
        if ref["kind"] not in KINDS["video"]:
            raise ValueError("Style DNA requires a video reference")
        command = ["ffmpeg","-v","error","-nostdin","-threads","1","-protocol_whitelist","file,pipe",
                   "-format_whitelist",FORMATS,"-i",ref["path"],"-t","90","-an","-sn","-vf",
                   "fps=4,scale=64:64:flags=area","-f","rawvideo","-pix_fmt","rgb24","pipe:1"]
        run = subprocess.run(command,capture_output=True,timeout=90)
        if run.returncode or len(run.stdout) < 64*64*3:
            raise ValueError("Reference analysis could not decode any frames")
        frames = np.frombuffer(run.stdout,np.uint8).reshape(-1,64,64,3)
        gray = frames @ np.array([.2126,.7152,.0722],np.float32)
        # Channel differences catch a cut between saturated colors of equal intensity.
        delta = np.abs(np.diff(frames.astype(np.int16),axis=0)).mean(axis=(1,2,3))
        cuts = _cut_candidates(delta,gray)
        mean_rgb = frames.mean(axis=(0,1,2))
        # Give every reference the same influence on the shared palette.
        swatches=frames[np.linspace(0,len(frames)-1,90,dtype=int)]
        samples.append(swatches)
        profiles.append({"asset_id":ref["id"], "sample_seconds":len(frames)/4,
                         "cut_candidates":cuts,
                         "cuts_per_minute":round(len(cuts)*240/len(frames),2),
                         "palette":_palette(swatches),"audio":_audio_profile(ref["path"]),
                         "average_shot_seconds":round(len(frames)/4/(len(cuts)+1),2),
                         "luma":round(float(gray.mean()/255),3),
                         "contrast":round(float(gray.std()/255),3),
                         "motion":round(float(delta.mean()/255),3) if delta.size else 0,
                         "mean_color":"#%02x%02x%02x"%tuple(int(c) for c in mean_rgb)})
    if not profiles:
        raise ValueError("Choose at least one reference")
    pace = float(np.mean([p["average_shot_seconds"] for p in profiles]))
    palette=_palette(np.concatenate(samples)) if len(samples)>1 else profiles[0]["palette"]
    colors=np.array([[int(color[i:i+2],16) for i in (1,3,5)] for color in palette],dtype=float)
    vivid=colors[np.ptp(colors,axis=1).argmax()]
    accent=vivid*min(255/max(1,vivid.max()),4)
    accent=np.clip(accent+max(0,170-accent.mean()),0,255)
    return {"references":profiles, "scene_duration":round(max(2,min(pace,10)),2),
            "scene_seconds":round(max(2,min(pace,10))),"accent":"#%02x%02x%02x"%tuple(int(c) for c in accent),
            "pace":"brisk" if pace<3 else "measured" if pace>6 else "steady",
            "palette":palette,
            "method":"First 90 seconds per reference. Peaks in RGB frame differences at 4 fps and median-cut colors. "
                     "Mixed mono audio at 16 kHz. Dynamics are the 90th to 10th percentile spread of "
                     "100 ms RMS levels. Energy change is the mean absolute difference between these levels. "
                     "Levels floor at -100 dBFS. Transients are rapid rises in the mix, regardless of source."}
