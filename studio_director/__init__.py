"""Public planning and revision API used by the standalone worker."""

import copy
import math
import os
import re
from .review import review_project
from uuid import uuid4

from . import providers
from .budget import Ledger, ProviderError, limits
from .local import EARTH, INERTIA, LIGHT, NASA, local_draft, matches_earth
from .presets import PRESETS
from .providers import provider_status, test_provider


def choice(value, allowed, name):
    if value not in allowed:
        raise ValueError(f"Unsupported {name}. Choose one of {', '.join(map(str, allowed))}.")
    return value


def number(value, low, high, name):
    result = float(value)
    if isinstance(value, bool) or not math.isfinite(result) or not low <= result <= high:
        raise ValueError(f"{name} must be between {low} and {high}.")
    return result


def check_cancel(cancelled):
    if cancelled():
        raise InterruptedError("Production cancelled.")


def _settings(prompt, options):
    brand = options.get("brand") or {}
    profile = options.get("style_profile") or {}
    name = options.get("style") or next((s for s in PRESETS if s.lower() in prompt.lower()), "Dark Cinematic")
    if name not in PRESETS:
        raise ValueError("Choose a built-in production preset or attach a saved Style DNA profile.")
    preset = copy.deepcopy(PRESETS[name])
    for field in preset.keys() & profile.keys():
        if isinstance(profile[field], type(preset[field])):
            preset[field] = profile[field]
    shot_seconds=profile.get("scene_seconds",profile.get("scene_duration",preset["scene_seconds"]))
    preset["scene_seconds"]=number(shot_seconds,1,30,"scene length")
    lang = options.get("language") or "auto"
    if lang=="auto":
        lang=brand.get("language") or "auto"
    if lang == "auto":
        lang = "he" if re.search(r"hebrew|[\u0590-\u05ff]", prompt, re.I) or name == "Hebrew Commercial" else "en"
    choice(lang, ("en","he"), "language")
    seconds = re.search(r"\b(\d{1,3})[ -]*(?:seconds?|secs?|שניות)\b", prompt, re.I)
    duration = number(options.get("duration", seconds.group(1) if seconds else 30), 5, 180, "duration")
    mode = choice(options.get("mode","balanced"), ("demo","economy","balanced","cinematic","custom"), "mode")
    ratio = choice(options.get("aspect_ratio","9:16"), ("9:16","1:1","16:9"), "aspect ratio")
    resolution = int(str(options.get("resolution",1080)).lower().removesuffix("p"))
    choice(resolution,(720,1080),"resolution")
    long_edge = 1920 if resolution == 1080 else 1280
    width,height = {"9:16":(resolution,long_edge),"1:1":(resolution,resolution),"16:9":(long_edge,resolution)}[ratio]
    width,height = int(number(options.get("width",width),128,1920,"width")), int(number(options.get("height",height),128,1920,"height"))
    if width % 2 or height % 2:
        raise ValueError("Export dimensions must be even.")
    fps = int(choice(options.get("fps",30), (24,30,60), "frame rate"))
    color = options.get("subtitle_color") or brand.get("color") or preset["accent"]
    if not isinstance(color,str) or not re.fullmatch(r"#[0-9a-fA-F]{6}",color):
        raise ValueError("Use a six-digit hex subtitle color.")
    accent=brand.get("color") or preset["accent"]
    if not isinstance(accent,str) or not re.fullmatch(r"#[0-9a-fA-F]{6}",accent):
        raise ValueError("Choose a six-digit hex brand accent.")
    return dict(title=prompt[:90], language=lang, duration=duration, width=width, height=height, fps=fps,
                aspect_ratio=ratio, style=name, preset=preset, mode=mode, platform=options.get("platform","instagram"),
                accent_color=accent,
                subtitle_color=color, subtitle_style=options.get("subtitle_style",preset["subtitle_style"]),
                music_volume=number(options.get("music_volume",.24),0,1,"music volume"),
                music_style=options.get("music_style",preset["music"]),
                subtitles=options.get("subtitles", True) is not False,
                voice=options.get("voice") or brand.get("voice") or "auto",
                voice_speed=number(options.get("voice_speed",1),.7,1.4,"voice speed"), version=1)


def validate_draft(draft, sources):
    if not isinstance(draft,dict):
        raise ProviderError("The director returned an invalid storyboard.")
    def string(item,key,limit):
        val=item.get(key)
        if not isinstance(val,str) or not val.strip() or len(val)>limit:
            raise ProviderError(f"The director returned an invalid {key} field.")
    for key,limit in (("title",150),("description",2200),("audience",400)):
        string(draft,key,limit)
    for key,maximum,length in (("hooks",5,500),("hashtags",25,100)):
        items=draft.get(key)
        if not isinstance(items,list) or len(items)>maximum or any(not isinstance(s,str) or len(s)>length for s in items):
            raise ProviderError(f"The director returned invalid {key}.")
    scenes=draft.get("scenes")
    if not isinstance(scenes,list) or not 1<=len(scenes)<=12:
        raise ProviderError("A storyboard needs between one and twelve scenes.")
    valid_ids={s["id"] for s in sources}
    for scene in scenes:
        if not isinstance(scene,dict):
            raise ProviderError("A storyboard scene is missing.")
        if set(scene)!=set(providers.SCENE_SCHEMA["properties"]):
            raise ProviderError("The director returned unexpected scene fields.")
        for key,limit in (("title",150),("narration",1100),("visual_prompt",2000)):
            string(scene,key,limit)
        choice(scene.get("visual"),providers.VISUALS,"motion graphic")
        if not isinstance(scene.get("query"),str) or len(scene["query"])>200:
            raise ProviderError("Invalid footage query.")
        refs=scene.get("source_ids")
        if not isinstance(refs,list) or any(not isinstance(s,str) or s not in valid_ids for s in refs):
            raise ProviderError("The director cited a source outside the research notes.")


def retime(scenes,duration,fps):
    """Allocate whole frames proportional to speech and preserve the exact total."""
    weights=[max(1,len(s["narration"].split())) for s in scenes]
    total=round(duration*fps)
    if total<len(scenes):
        raise ValueError("Too many scenes for this duration.")
    left=total-len(scenes)
    allocated=0
    cumulative=0
    for weight,scene in zip(weights,scenes,strict=True):
        cumulative+=weight
        end=round(left*cumulative/sum(weights))
        scene["duration"]=(1+end-allocated)/fps
        allocated=end


def cost_report(project_id=None):
    return Ledger().report(project_id)


def media_choices(options,timeline):
    if options.get("mode")=="demo":
        return "local","motion","local"
    planner=choice(options.get("provider") or "local",("local","openai"),"planning provider")
    visual=choice(options.get("visual_provider","auto"),("auto","motion","pexels","openai","runway"),"visual provider")
    voice=choice(options.get("voice_provider","local"),("local","openai"),"voice provider")
    if visual=="auto" and timeline.get("visual_provider") in {"motion","pexels","openai","runway"}:
        visual=timeline["visual_provider"]
    if visual=="auto":
        available={p["id"] for p in provider_status() if p["configured"]}
        mode=timeline["mode"]
        if planner=="local" or mode=="demo":
            visual="motion"
        elif mode=="cinematic" and "runway" in available:
            visual="runway"
        elif "pexels" in available:
            visual="pexels"
        elif mode in ("balanced","cinematic") and "openai" in available:
            visual="openai"
        else:
            visual="motion"
    return planner,visual,voice


def estimate(timeline,selection,scene_count):
    model=os.getenv("OPENAI_MODEL","gpt-6.3-astra")
    inp,_,out=providers.RATES.get(model,(None,None,None))
    planner,visual,voice=selection
    # Published rates against explicit planning assumptions; the ledger uses
    # independently calculated, conservative maxima immediately before dispatch.
    review_enabled=planner=="openai" and timeline.get("mode")!="demo" and os.getenv("REELFORGE_AI_REVIEW")=="1"
    charges={"director": (2500*inp+1000*out)/1e6 if planner=="openai" and inp is not None else (0 if planner=="local" else None),
             "research":0,"image":(1000*30+200*5)*scene_count/1e6 if visual=="openai" else 0,
             "video":min(10,max(2,math.ceil(timeline["duration"]/scene_count)))*.12*scene_count if visual=="runway" else 0,
             "voice":timeline["duration"]*13*15/1e6 if voice=="openai" else 0,
             "music":0,"review": ((1500+400*scene_count)*inp+500*out)/1e6 if review_enabled and inp is not None else (None if review_enabled else 0),
             "retries":0}
    return {"estimated_usd":round(sum(charges.values()),6) if None not in charges.values() else None,
            "line_items_usd":charges,"pricing_checked":"2026-12-13",
            "assumptions":f"{scene_count} shots. Assumes 2,500 director input and 1,000 output tokens, 13 narration characters per second, 200 text and 1,000 output tokens per generated image, 1,500 review text tokens, 400 visual tokens per frame and 500 review output tokens. Taxes and electricity excluded."}


def prepare_media(timeline,options,progress=lambda stage,fraction:None,cancelled=lambda:False):
    """Reuse existing inputs and generate only missing selections. Modifies timeline."""
    project=options.get("project_id") or timeline.get("project_id") or uuid4().hex
    _,visual,voice=media_choices(options,timeline)
    assets=options.get("assets") or []
    backgrounds=[a for a in assets if a.get("kind") in ("image","video","footage","product","generated","photo") and a.get("path")]
    recordings=[a for a in assets if a.get("kind")=="voiceover" and a.get("path")]
    music=next((a for a in assets if a.get("kind")=="music" and a.get("path")),None)
    if music and not timeline.get("music_path") and not timeline.get("disable_music_asset"):
        timeline.update(music_path=music["path"],music_id=music.get("id"))
    seen={source["pexels_id"] for source in timeline.get("sources",[]) if isinstance(source,dict) and "pexels_id" in source}
    credits=timeline.setdefault("sources",[])
    for idx,scene in enumerate(timeline["scenes"]):
        check_cancel(cancelled)
        fraction=idx/len(timeline["scenes"])
        if idx<len(recordings) and not scene.get("voice_path") and not scene.get("disable_recording"):
            recording=recordings[idx]
            scene.update(voice_path=recording["path"],voice_id=recording.get("id"),voice_name=recording.get("name","Supplied recording"))
        if not scene.get("asset_path") and not scene.get("visual_override") and idx<len(backgrounds):
            asset=backgrounds[idx]
            scene.update(asset_path=asset["path"],asset_id=asset.get("id"))
        if not scene.get("asset_path") and visual!="motion" and scene.get("visual_override")!="motion":
            progress("Collecting footage" if visual=="pexels" else "Generating visuals",fraction)
            if visual=="pexels":
                file=providers.stock_asset(scene,timeline,seen)
            elif visual=="runway":
                file=providers.video_asset(scene,timeline,project,options.get("budget_usd"),cancelled)
            else:
                file=providers.image_asset(scene,timeline,project,options.get("budget_usd"))
            scene["asset_path"]=file["path"]
            note={k:v for k,v in file.items() if k!="path"}
            note.update(scene=scene["id"],title=file["credit"])
            if note not in credits:
                credits.append(note)
        check_cancel(cancelled)
        if voice=="openai" and not scene.get("voice_path") and scene.get("narration"):
            progress("Generating narration",fraction)
            file=providers.voice_asset(scene,timeline,project,options.get("budget_usd"))
            scene["voice_path"]=file["path"]
    timeline["cost"]={**timeline.get("cost",{}),**cost_report(project)}
    return timeline


def plan_project(prompt,options=None,progress=lambda stage,fraction:None,cancelled=lambda:False):
    options=dict(options or {})
    if options.get("mode")=="demo":
        options.update(provider="local",visual_provider="motion",voice_provider="local")
    if not isinstance(prompt,str) or not 1<=len(prompt.strip())<=8000:
        raise ValueError("Enter a production brief of 1–8,000 characters.")
    check_cancel(cancelled)
    progress("Understanding your idea",0)
    timeline=_settings(prompt,options)
    project=options.get("project_id") or uuid4().hex
    choice_research=choice(options.get("research","auto"),("auto","required","off"),"research mode")
    selection=media_choices(options,timeline)
    provider,visual,voice=selection
    scene_count=max(1,min(12,round(timeline["duration"]/timeline["preset"]["scene_seconds"])))
    forecast=estimate(timeline,selection,scene_count)
    timeline.update(provider=provider,visual_provider=visual,voice_provider=voice,project_id=project,
                    sources=[],scenes=[],cost=forecast,disclosures=[],dry_run=bool(options.get("dry_run")))
    if options.get("dry_run") and provider!="local":
        timeline.update(title="Cost preview · "+prompt[:70],social={},
                        disclosures=["Dry run. No provider calls, script, assets or media were generated."])
        timeline["cost"].update(cost_report(project))
        progress("Cost estimate ready",1)
        return timeline
    if not options.get("dry_run"):
        configured={p["id"] for p in provider_status() if p["configured"]}
        for name in set(selection)-{"local","motion"}:
            if name not in configured:
                raise ProviderError(f"{name} is unavailable. Check the server credential and installed dependencies.")
        if (set(selection)&{"openai","runway"}) and min(limits(options.get("budget_usd")))==0:
            raise ProviderError("Paid production requires positive project, daily and monthly server spending limits.")
    if provider=="local":
        progress("Loading the offline storyboard",.15)
        draft=local_draft(prompt,timeline["language"],{**options,"duration":timeline["duration"]})
        sources=draft["sources"]
        if choice_research=="required" and not sources:
            raise ProviderError("The local story has no research record. Select cloud planning for factual research.")
        timeline["disclosures"].append("Local demonstration: authored text or supplied script, with editable procedural motion graphics.")
    else:
        progress("Researching the brief",.12)
        fiction=bool(re.search(r"fiction|imaginary|poem|invent a story|motion poetry|שיר|בדיוני",prompt,re.I))
        if matches_earth(prompt):
            sources=[NASA,INERTIA]
        elif choice_research=="required" or (choice_research=="auto" and not fiction):
            sources=providers.research(prompt,timeline["language"])
            if not sources:
                raise ProviderError("Research returned no usable evidence. Refine the subject or select research off for original fiction.")
        else:
            sources=[]
        check_cancel(cancelled)
        progress("Writing script and planning scenes",.24)
        result=providers.complete_structured(providers.INSTRUCTIONS,dict(
            brief=prompt,language=timeline["language"],duration=timeline["duration"],target_scenes=scene_count,
            preset=timeline["preset"],brand=options.get("brand",{}),style_profile=options.get("style_profile",{}),evidence=sources,
            supplied_script=options.get("script","")),providers.PLAN_SCHEMA,project=project,kind="director",budget=options.get("budget_usd"))
        draft=result["data"]
        timeline["model"]=result["model"]
        timeline["disclosures"].append("Script and storyboard generated with "+result["model"]+".")
        if sources and not any(s.get("source_ids") for s in draft.get("scenes",[]) if isinstance(s,dict)):
            raise ProviderError("The factual storyboard cited none of its research sources.")
    validate_draft(draft,sources)
    timeline.update(title=draft["title"],topic=draft.get("topic","original"),audience=draft["audience"],
                    hooks=draft["hooks"],sources=copy.deepcopy(sources),scenes=copy.deepcopy(draft["scenes"]))
    brand=options.get("brand") or {}
    description=draft["description"]
    for field in ("cta","disclaimers"):
        value=brand.get(field)
        if isinstance(value,str) and value.strip() and value.strip() not in description:
            description+="\n\n"+value.strip()
    timeline["social"]={"title":draft["title"],"description":description,"hashtags":draft["hashtags"],
                        "thumbnail_text":draft["scenes"][0]["title"],"alternative_hooks":draft["hooks"][1:]}
    for i,scene in enumerate(timeline["scenes"],1):
        scene.update(id=f"s{i}",camera=timeline["preset"]["camera"],transition=timeline["preset"]["transition"])
    retime(timeline["scenes"],timeline["duration"],timeline["fps"])
    if voice=="openai":
        timeline["disclosures"].append("Narration is AI-generated by OpenAI.")
        timeline["social"]["description"]+=" "+("קריינות שנוצרה בבינה מלאכותית." if timeline["language"]=="he" else "AI-generated narration.")
    elif voice=="local":
        timeline["disclosures"].append("Narration uses the installed local speech synthesizer.")
    if visual=="motion":
        timeline["disclosures"].append("Visuals are original programmatic animation.")
    timeline["cost"]=estimate(timeline,selection,len(timeline["scenes"]))
    check_cancel(cancelled)
    if not options.get("dry_run"):
        prepare_media(timeline,options,lambda s,f:progress(s,.45+f*.52),cancelled)
    else:
        timeline["cost"].update(cost_report(project))
    progress("Storyboard ready",1)
    return timeline


from .revisions import revise_project
