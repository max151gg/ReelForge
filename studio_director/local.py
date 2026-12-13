"""Authored, offline documentary and motion-poetry storyboards."""

import re


NASA = {
    "id": "earth-facts", "title": "NASA Science · Earth facts",
    "url": "https://science.nasa.gov/earth/facts/",
    "note": "Rotation takes about 23.9 hours, the equatorial diameter is about 12,756 km and one orbit takes 365.25 days. Equatorial speed follows from circumference divided by rotation period.",
}
INERTIA = {
    "id": "inertia", "title": "NASA Glenn · Newton's first law",
    "url": "https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/newtons-laws-of-motion/",
    "note": "Objects maintain their velocity until a net force acts on them. The film supposes that only solid Earth stops, while its orbit continues.",
}
MOTIFS = ["ripple", "prism", "fold", "spectrum", "constellation"]
EARTH = {
    "en": [
        ("The sudden stop", "If the ground stopped spinning right now, you'd still be moving.", "globe", "Earth from space"),
        ("At the equator", "At the equator, you travel east at roughly sixteen hundred seventy kilometers an hour.", "equator", "Earth equator"),
        ("Air in motion", "Stop the land alone. The air keeps its momentum, sweeping east across the surface.", "wind", "storm clouds timelapse"),
        ("Water in motion", "The oceans keep moving too. Water surges toward coastlines until the land slows it down.", "ocean", "rolling ocean waves"),
        ("A different day", "If Earth still circles the Sun, sunrise to sunrise now takes a year.", "orbit", "Earth orbit Sun"),
    ],
    "he": [
        ("העצירה", "אם האדמה תפסיק פתאום להסתובב, אנחנו נמשיך לנוע.", "globe", "Earth from space"),
        ("קו המשווה", "בקו המשווה אנחנו נעים מזרחה במהירות של כמעט אלף ושבע מאות קילומטר בשעה.", "equator", "Earth equator"),
        ("האוויר", "אם רק הקרקע תיעצר, האוויר ישמור על התנועה שלו וישטוף את פני השטח מזרחה.", "wind", "storm clouds timelapse"),
        ("האוקיינוסים", "גם המים ימשיכו לנוע. האוקיינוסים יסתערו על החופים עד שהיבשה תאט אותם.", "ocean", "rolling ocean waves"),
        ("יום אחד", "אם כדור הארץ ימשיך להקיף את השמש, בין זריחה לזריחה תחלוף שנה שלמה.", "orbit", "Earth orbit Sun"),
    ],
}
LIGHT = {
    "en": [
        ("First light", "A pinprick of light slips through a crack in the curtain.", "constellation", "sunlight through curtain"),
        ("Across the room", "It crosses the room before the room has even woken up.", "spectrum", "morning light"),
        ("The glass", "A glass on the table catches it. The wall fills with color.", "prism", "glass prism sunlight"),
        ("The ripple", "Someone lifts the glass. The colors tremble, scatter, and draw close again.", "ripple", "water glass reflections"),
        ("Afterimage", "By breakfast, the patch is gone. On the white wall, I can still see it.", "fold", "sunlit wall"),
    ],
    "he": [
        ("אור ראשון", "נקודת אור זעירה חומקת דרך החריץ בווילון.", "constellation", "sunlight through curtain"),
        ("בחדר", "היא חוצה את החדר עוד לפני שמישהו פוקח עיניים.", "spectrum", "morning light"),
        ("הכוס", "כוס על השולחן לוכדת את האור. על הקיר מופיעים צבעים.", "prism", "glass prism sunlight"),
        ("אדווה", "יד מרימה את הכוס. הצבעים רועדים, מתפזרים ונאספים שוב.", "ripple", "water glass reflections"),
        ("אחרי האור", "עד ארוחת הבוקר הכתם נעלם. על הקיר הלבן אני עוד רואה אותו.", "fold", "sunlit wall"),
    ],
}


SHORT_FORM = {
    "earth": {
        "en": (
            ("Earth stops. You keep moving.", "Air and oceans rush east.", "One orbit becomes one day."),
            ("The ground stops. You keep moving.", "At the equator, you're racing east.",
             "Air sweeps across the still ground.", "The oceans surge over coastlines.",
             "With Earth still orbiting, one day now lasts a year."),
        ),
        "he": (
            ("האדמה נעצרת. אנחנו ממשיכים לנוע.", "האוויר והמים ממשיכים מזרחה.", "הקפה אחת הופכת ליום אחד."),
            ("האדמה נעצרת. אנחנו ממשיכים לנוע.", "בקו המשווה אנחנו טסים מזרחה.",
             "האוויר שוטף את הקרקע הדוממת.", "מי האוקיינוסים מציפים את החופים.",
             "אם ההקפה נמשכת, יום אחד אורך שנה שלמה."),
        ),
    },
    "light": {
        "en": (
            ("Light slips through the curtain.", "Glass scatters it into color.", "The wall remembers."),
            ("Light slips through the curtain.", "It reaches the wall before we wake.",
             "A glass turns sunlight into a rainbow.", "The water trembles. Colors scatter.",
             "By breakfast, only the memory remains."),
        ),
        "he": (
            ("אור חומק דרך הווילון.", "הכוס מפזרת אותו לצבעים.", "הקיר זוכר."),
            ("אור חומק דרך הווילון.", "הוא מגיע לקיר לפני שהתעוררנו.",
             "כוס הופכת אור לקשת צבעים.", "המים רועדים. הצבעים מתפזרים.",
             "עד ארוחת הבוקר נשאר רק הזיכרון."),
        ),
    },
}


def story_rows(topic,language,duration):
    rows=(EARTH if topic=="earth" else LIGHT)[language]
    if duration>=29:
        return rows
    short,condensed=SHORT_FORM[topic][language]
    if duration>=20:
        selected,lines=rows,condensed
    else:
        selected,lines=[rows[i] for i in (0,2,4)],short
        if duration<8:
            selected=selected[:2]
    return [(title,line,motif,query) for (title,_,motif,query),line in zip(selected,lines)]


def matches_earth(prompt):
    text = prompt.casefold()
    return bool(re.search(r"\bearth\b|כדור הארץ", text) and re.search(r"rotat|spinn?|stopp?|סיבוב|להסתובב|ייעצר", text))


def local_draft(prompt, language, options):
    he = language == "he"
    script = options.get("script") or re.search(r"(?:^|\n)\s*(?:script|תסריט)\s*:\s*([\s\S]+)", prompt, re.I)
    if script:
        text = (script.group(1) if hasattr(script, "group") else str(script)).strip()
        sentences = re.split(r"(?<=[.!?…])\s+|\n+", text)
        if not text or len(sentences) > 12 or any(len(s.split()) > 55 for s in sentences):
            raise ValueError("Use 1–12 short script sentences, each under 56 words.")
        rows = [(" ".join(s.split()[:5]), s, MOTIFS[i % len(MOTIFS)], "") for i, s in enumerate(sentences)]
        title = rows[0][0].strip(".,?!")
        topic, sources, description, tags = "script", [], title, []
    elif matches_earth(prompt):
        rows = story_rows("earth",language,options.get("duration",30))
        topic, sources = "earth", [NASA, INERTIA]
        title = "אם כדור הארץ ייעצר" if he else "If Earth Stood Still"
        description = ("מה יקרה אם הקרקע תיעצר, אבל האוויר והמים ימשיכו לנוע?" if he else
                       "Imagine the ground stopping beneath your feet while the air and oceans keep their momentum. A thought experiment in motion.")
        tags = ["#מדע", "#כדורהארץ"] if he else ["#EarthScience", "#Physics", "#ThoughtExperiment"]
    elif re.search(r"motion po(em|etry)|first light|poem about light|שיר.*אור|אור ראשון", prompt, re.I):
        rows = story_rows("light",language,options.get("duration",30))
        topic, sources = "light", []
        title = "אור ראשון" if he else "First Light"
        description = "שיר קצר על אור של בוקר." if he else "A morning told through a pinprick of light, a drinking glass and the colors they leave on a wall."
        tags = ["#שירה", "#אור"] if he else ["#MotionPoetry", "#FirstLight"]
    else:
        raise ValueError("Local demo stories cover Earth stopping and First Light (a motion poem). Start with 'Script: ' for your own narration, or select OpenAI for an original brief.")
    scenes = [dict(title=t, narration=n, visual=v, query=q, visual_prompt=f"{q or t}. {n}",
                   source_ids=[x["id"] for x in sources]) for t, n, v, q in rows]
    return {"title": title, "audience": "Curious general viewers", "topic": topic, "scenes": scenes,
            "description": description, "hashtags": tags, "sources": sources, "hooks": [rows[0][1]]}
