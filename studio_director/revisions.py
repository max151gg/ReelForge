"""Apply narrow, reversible edits to the storyboard. Never accept generated file paths."""
import copy
import re

from . import providers
from .budget import ProviderError
from .local import EARTH, LIGHT, local_draft, story_rows

COLORS = {
    "yellow": "#FFDF33", "white": "#FFFFFF", "red": "#FF5454",
    "blue": "#69BCFF", "green": "#7AE19F", "orange": "#FFA64D",
    "צהוב": "#FFDF33", "לבן": "#FFFFFF", "אדום": "#FF5454", "כחול": "#69BCFF",
}
NUMBERS = dict(zip("one two three four five six seven eight nine ten eleven twelve".split(), range(1,13)))


def remove_voice(scene):
    if scene.get("voice_id"):
        scene["disable_recording"]=True
    for key in ("voice_path","voice_id","rendered_voice","words","voice_name","narration_path","word_timestamps"):
        scene.pop(key,None)


def clear_asset(scene):
    for key in ("asset_id","asset_path","thumbnail_url"):
        scene.pop(key,None)


def translate_local(timeline, language):
    table = {"earth": EARTH, "light": LIGHT}.get(timeline.get("topic"))
    if not table:
        return False
    pairs = {}
    for length in (6,12,25,30):
        source=story_rows(timeline["topic"],timeline["language"],length)
        translated=story_rows(timeline["topic"],language,length)
        pairs.update({(title,text):dest for (title,text,_,_),dest in zip(source,translated)})
    scenes = timeline["scenes"]
    if any((s["title"],s["narration"]) not in pairs for s in scenes):
        return False
    for scene in scenes:
        title,text,_,_ = pairs[(scene["title"],scene["narration"])]
        scene.update(title=title,narration=text)
        remove_voice(scene)
    draft=local_draft("Earth stops" if table is EARTH else "First light",language,{})
    timeline.update(title=draft["title"],language=language,hooks=[scenes[0]["narration"]],voice="auto")
    timeline["social"].update(title=draft["title"],description=draft["description"],
                              hashtags=draft["hashtags"],thumbnail_text=scenes[0]["title"])
    return True


def resize_authored(timeline,seconds):
    """Only replace dialogue when the user has retained the complete authored script."""
    topic=timeline.get("topic")
    if topic not in {"earth","light"}:
        return
    scenes=timeline["scenes"]
    if any(s.get("voice_id") for s in scenes):
        return
    lang=timeline["language"]
    for duration in (6,12,25,30):
        previous=story_rows(topic,lang,duration)
        if [(s["title"],s["narration"]) for s in scenes]!=[(r[0],r[1]) for r in previous]:
            continue
        revised=story_rows(topic,lang,seconds)
        if len(revised)!=len(scenes):
            return
        for scene,(_,line,_,_) in zip(scenes,revised,strict=True):
            if scene["narration"]!=line:
                scene["narration"]=line
                remove_voice(scene)
        timeline["hooks"]=[scenes[0]["narration"]]
        return


def cloud_revision(timeline, request, options):
    from . import cost_report, validate_draft
    if not options or options.get("provider")!="openai" or not options.get("project_id") or options.get("mode")=="demo":
        raise ValueError("Use a direct scene edit or choose a cloud-planned project for that revision.")
    scene_fields = providers.SCENE_SCHEMA["properties"]
    original = [{k:s.get(k,[] if k=="source_ids" else "") for k in scene_fields} for s in timeline["scenes"]]
    payload = {"revision":request,"language":timeline["language"],"title":timeline["title"],
               "social":timeline["social"],"scenes":original,"evidence":timeline.get("sources",[])}
    schema = providers.object_schema({**providers.PLAN_SCHEMA["properties"],
                                      "language":{"type":"string","enum":["he","en"]}})
    result = providers.complete_structured(
        providers.INSTRUCTIONS + "\nRevise the supplied storyboard. Keep scene count, order and unrelated fields exactly. "
        "Change language only when explicitly requested. Keep the original motif unless visuals are being revised.",
        payload,schema,project=options["project_id"],kind="revision",budget=options.get("budget_usd"))
    revised = result["data"]
    validate_draft(revised,timeline.get("sources",[]))
    if len(revised["scenes"])!=len(original) or revised.get("language") not in {"en","he"}:
        raise ProviderError("Revision changed the storyboard length or returned an unsupported language.")
    for before,after,target in zip(original,revised["scenes"],timeline["scenes"],strict=True):
        if before["narration"]!=after["narration"] or timeline["language"]!=revised["language"]:
            remove_voice(target)
        if any(before[k]!=after[k] for k in ("visual","query","visual_prompt")):
            clear_asset(target)
        target.update({k:after[k] for k in scene_fields})
    if timeline["language"]!=revised["language"]:
        timeline["voice"]="auto"
    timeline.update({k:revised[k] for k in ("language","title","audience","hooks")})
    timeline["social"].update({k:revised[k] for k in ("description","hashtags","title")})
    timeline["social"].update(thumbnail_text=timeline["scenes"][0]["title"],alternative_hooks=revised["hooks"][1:])
    timeline["cost"].update(cost_report(options["project_id"]))


def revise_project(timeline, instruction, options=None):
    from . import number, retime
    if not isinstance(instruction,str) or not 1<=len(instruction.strip())<=1600:
        raise ValueError("Enter a revision up to 1,600 characters.")
    result = copy.deepcopy(timeline)
    scenes = result.get("scenes")
    if not scenes:
        raise ValueError("Create a storyboard before revising it.")
    text = instruction.strip().casefold()
    changed = False
    if re.search(r"music|soundtrack|מוזיק|מוסיק",text):
        volume = result["music_volume"]
        percent = re.search(r"(\d{1,3})\s*%",text)
        if percent:
            volume=number(percent.group(1),0,100,"music percent")/100
        elif re.search(r"quiet|softer|lower|reduce|הנמ|שקט|חלש",text):
            volume=round(volume*.55,3)
        elif re.search(r"louder|raise|increase|הגב|חזק",text):
            volume=min(1,round(volume*1.5+.03,3))
        elif re.search(r"remove|mute|without|turn off|ללא|השתק",text):
            volume=0
        if volume!=result["music_volume"]:
            result["music_volume"]=volume
            changed=True
    if re.search(r"captions?|subtitles?|כתוביות",text):
        hex_color=re.search(r"#[0-9a-f]{6}\b",text)
        color=hex_color.group().upper() if hex_color else next((v for k,v in COLORS.items() if k in text),None)
        if color:
            result.update(subtitle_color=color,subtitles=True)
            changed=True
        if re.search(r"\b(hide|disable|remove|without|turn off)\b|ללא|הסר",text):
            result["subtitles"]=False
            changed=True
        elif re.search(r"\b(show|enable|add|turn on)\b|הצג",text):
            result["subtitles"]=True
            changed=True
    duration=re.search(r"(?:shorten|lengthen|extend|video|duration|קצר|הארך|משך).*?(\d{1,3})\s*(?:s(?:ec(?:ond)?s?)?\b|שניות)",text)
    if duration:
        result["duration"]=number(duration.group(1),5,180,"duration")
        resize_authored(result,result["duration"])
        retime(scenes,result["duration"],result["fps"])
        changed=True
    if re.search(r"translate|תרגם|תרגמי",text):
        lang="he" if re.search(r"hebrew|עברית",text) else "en" if re.search(r"english|אנגלית",text) else None
        if lang and translate_local(result,lang):
            changed=True
        else:
            cloud_revision(result,instruction,options)
            changed=True
    if re.search(r"serious|deliberate|slower|רציני|לאט",text) and re.search(r"narrat|voice|speech|קריי|קול",text):
        result.update(speech_rate=-1,voice_speed=.90)
        for scene in scenes:
            remove_voice(scene)
        changed=True
    if re.search(r"hook|opening|first (?:three|3) seconds|פתיח|פתיחה",text):
        replacement=re.search(r"(?:hook|opening|פתיח|פתיחה)\s*(?:to|with|:|ל)\s*(.+)",instruction,re.I)
        if replacement:
            line=replacement.group(1).strip(" \"'“”")
        elif result.get("topic")=="earth":
            line=("כדור הארץ נעצר. אתם עדיין טסים מזרחה." if result["language"]=="he"
                  else "Earth stops. You're still racing east.")
        elif result.get("topic")=="light":
            line=("החדר עוד ישן. האור כבר כאן." if result["language"]=="he"
                  else "The room is still asleep. Light is already here.")
        else:
            line=None
        if line:
            scenes[0]["narration"]=line
            remove_voice(scenes[0])
            result["hooks"]=[line,*result.get("hooks",[])[:3]]
            changed=True
    target=re.search(r"(?:scene|shot|סצנה)\s*#?\s*(\d+|[a-z]+)",text)
    if target:
        val=target.group(1)
        index=(int(val) if val.isdigit() else NUMBERS.get(val,0))-1
        if not 0<=index<len(scenes):
            raise ValueError("Choose a scene number on this timeline.")
        scene=scenes[index]
        motif=next((m for m in providers.VISUALS if re.search(r"\b"+m+r"\b",text)),None)
        if motif:
            clear_asset(scene)
            scene.update(visual=motif,visual_prompt=motif,query=motif,visual_override="motion")
            changed=True
        elif re.search(r"footage|realistic|stock|צילום",text):
            if not options or options.get("mode")=="demo" or options.get("visual_provider") not in {"pexels","runway","auto"}:
                raise ValueError("Select stock or generated video for this project, or attach a licensed clip in the scene editor.")
            if options.get("visual_provider")=="auto" and result.get("visual_provider") not in {"pexels","runway"}:
                raise ValueError("Select a footage provider or attach a licensed clip in the scene editor.")
            clear_asset(scene)
            scene["query"]=scene.get("query",scene["title"])+" cinematic wide shot"
            scene["visual_prompt"]=scene.get("visual_prompt",scene["title"])+". A realistic cinematic wide shot."
            scene["visual_override"]="regenerate"
            changed=True
        elif re.search(r"regenerat|replace|rebuild|החלף|חדש",text):
            clear_asset(scene)
            scene["visual_override"]="regenerate"
            scene["visual_prompt"]=scene.get("visual_prompt",scene["title"])+". Alternate camera angle."
            scene["query"]=scene.get("query",scene["title"])+" close up"
            choices=providers.VISUALS[:5] if result.get("topic")=="earth" else providers.VISUALS[5:]
            scene["visual"]=choices[(choices.index(scene["visual"])+1)%len(choices)] if scene["visual"] in choices else choices[0]
            changed=True
    if not changed:
        cloud_revision(result,instruction,options)
    return result
