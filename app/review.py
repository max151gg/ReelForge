"""Non-destructive repair of generated visuals within project and server limits."""
from copy import deepcopy
import json
import os
from pathlib import Path

from studio_director import prepare_media, review_project
from studio_director.budget import ProviderError
from engine.render import render_project


def problems(technical,creative):
    messages=list(technical["issues"])
    messages.extend(f"Scene {issue['scene']} · {issue['problem']}" for issue in creative["issues"]
                    if issue["severity"] in {"major","critical"})
    return messages


def repair_targets(timeline,technical,creative):
    damaged={}
    for when in technical.get("black_frame_times",[])+technical.get("frozen_at",[]):
        for i,scene in enumerate(timeline["scenes"]):
            if scene["start"]<=when<scene["start"]+scene["duration"]:
                damaged[i]="Use well-exposed footage with continuous visible motion"
                break
    for issue in creative.get("issues",[]):
        if issue["severity"] in {"major","critical"}:
            damaged[issue["scene"]-1]=str(issue["fix"])[:360]
    for index, fix in damaged.items():
        scene=timeline["scenes"][index]
        if scene.get("asset_id") or not scene.get("asset_path"):
            continue
        # Only replace provider-owned imagery. Preserve the script and all uploaded media.
        if timeline.get("visual_provider") in {"openai","pexels","runway"}:
            yield index, fix


def inspect(timeline,folder,options,technical,update,cancelled):
    creative=review_project(timeline,folder,options,lambda s,f:update(s,.94+.02*f),cancelled)
    history=[]
    limit=min(2,int(os.environ.get("REELFORGE_MAX_RETRIES","2")),int(options.get("max_retries",2)))
    for attempt in range(max(0,limit)):
        targets=list(repair_targets(timeline,technical,creative))
        if not targets or cancelled():
            break
        candidate=deepcopy(timeline)
        for index,fix in targets:
            scene=candidate["scenes"][index]
            scene.pop("asset_path",None)
            scene["visual_override"]="regenerate"
            scene["visual_prompt"]=scene.get("visual_prompt",scene["title"])[:1300]+f". Visual revision {attempt+1}. "+fix
            scene["query"]=scene.get("query",scene["title"])[:65]+(" moving" if attempt==0 else " dynamic perspective")
        phase=f"Repair pass {attempt+1}"
        update(phase,.96)
        entry={"pass":attempt+1,"scenes":[i+1 for i,_ in targets],"before":problems(technical,creative)}
        history.append(entry)
        def report(stage,fraction):
            update(phase+" · "+stage,.96+.025*fraction)
        try:
            prepare_media(candidate,options,report,cancelled)
            alternative=folder.parent/(folder.name+f"-repair{attempt+1}")
            evaluated=render_project(candidate,alternative,report,cancelled)
            candidate=json.loads((alternative/"timeline.json").read_text("utf8"))
            verdict=review_project(candidate,alternative,options,report,cancelled)
            entry["after"]=problems(evaluated,verdict)
            if creative["status"]=="reviewed" and verdict["status"]!="reviewed":
                entry["status"]="Review unavailable. Prior export retained."
                break
            if not evaluated["passed"] or len(entry["after"])>=len(entry["before"]):
                entry["status"]="Prior export retained"
                continue
            timeline,folder,technical,creative=candidate,alternative,evaluated,verdict
            entry["status"]="Improved export selected"
        except (ProviderError,ValueError,RuntimeError,OSError) as exc:
            if cancelled():
                raise
            entry["status"]=str(exc)[:300] if isinstance(exc,ProviderError) else "Repair failed. Prior export retained."
            break
    creative["repairs"]=history
    return timeline,folder,technical,creative
