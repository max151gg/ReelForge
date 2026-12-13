"""Editorial presets shared by planning, media prompts and renderer settings."""

FIELDS = (
    "script", "hook", "visual_direction", "accent", "camera", "voice_direction",
    "music", "pace", "subtitle_style", "transition", "sound_density", "graphics",
    "scene_seconds", "ending", "quality_check",
)

_PROFILES = {
    "Dark Cinematic": ("spare documentary", "a familiar thing suddenly changes", "cool shadows and bronze rim light", "#F5B85C", "slow approach", "measured, low register", "low strings", "deliberate", "cinematic", "cut on motion", "sparse", "orbital lines", 6, "return to the opening image", "retain detail in shadows"),
    "Luxury Documentary": ("observational", "a telling detail", "tactile close-ups in soft sun", "#E7CDA2", "lateral glide", "warm, restrained", "chamber pulse", "unhurried", "minimal", "dissolve", "sparse", "fine titles", 7, "linger on craftsmanship", "show material texture"),
    "Viral Interesting Facts": ("plain and concise", "a surprising verified fact", "graphic comparisons", "#FFCD4A", "snap to scale", "curious", "percussive beat", "brisk", "bold", "hard cut", "medium", "comparison cards", 4, "reveal what changes", "cite every number"),
    "Science and Space": ("concrete explanation", "a thought experiment", "night sky and precise trajectories", "#7DE3ED", "orbital drift", "analytical", "ambient pulse", "measured", "cinematic", "match cut", "sparse", "vector paths", 6, "resolve the question", "label assumptions"),
    "Historical Documentary": ("chronological account", "one documented moment", "archive textures and warm paper", "#E6B77F", "slide across detail", "reflective", "muted strings", "measured", "minimal", "dissolve", "sparse", "dated timeline", 6, "trace a consequence", "check chronology"),
    "Motivational": ("small concrete actions", "a difficult first step", "dawn light and forward motion", "#FFC477", "push forward", "encouraging", "ascending chords", "building", "bold", "cut on action", "medium", "rising line", 5, "one attainable action", "avoid guaranteed outcomes"),
    "Psychological Storytelling": ("close personal narrative", "a choice", "subjective details in soft focus", "#EFA0B6", "slow reveal", "quiet curiosity", "felt piano", "measured", "minimal", "match cut", "sparse", "paired frames", 6, "revisit the choice", "avoid diagnosis"),
    "Premium Technology": ("precise demonstration", "a visible result", "macro detail and graphite surfaces", "#ABDCFA", "controlled dolly", "clear, direct", "minimal synth", "measured", "minimal", "match cut", "medium", "technical callouts", 5, "return to the result", "demonstrate stated features"),
    "Business Documentary": ("cause and consequence", "a consequential decision", "observational workplace details", "#8FDAC2", "slow lateral move", "conversational", "light percussion", "measured", "minimal", "hard cut", "sparse", "annotated timeline", 6, "show the outcome", "source financial claims"),
    "High-Energy Social Media": ("short active sentences", "action in the first frame", "strong silhouettes and bright accents", "#FF9069", "following motion", "animated", "syncopated beat", "quick", "bold", "cut on beat", "dense", "kinetic labels", 3, "loop into the hook", "keep captions readable"),
    "Minimalist Motion Graphics": ("one idea per sentence", "a shape breaking pattern", "geometric shapes and negative space", "#ECE9AF", "locked framing", "even", "plucked notes", "measured", "minimal", "shape match", "sparse", "geometric diagrams", 6, "resolve to one shape", "clear figure and ground"),
    "Educational Explainer": ("stepwise explanation", "a practical question", "clearly separated objects", "#9CE7BE", "guided pan", "patient and precise", "light mallets", "measured", "minimal", "match cut", "sparse", "labeled diagrams", 6, "recall the principle", "introduce one concept per scene"),
    "Product Advertisement": ("benefit in context", "a problem in use", "macro product in use", "#F8B88A", "reveal detail", "assured", "upbeat rhythm", "building", "bold", "cut on action", "medium", "benefit callouts", 5, "specific call to action", "preserve product identity"),
    "Hebrew Commercial": ("conversational Hebrew", "a direct question", "clean RTL composition", "#B3CBFF", "gentle push", "natural Hebrew", "light percussion", "brisk", "bold", "hard cut", "medium", "RTL callouts", 5, "brief invitation", "check Hebrew punctuation"),
    "Faceless Storytelling": ("first-person observation", "an unexpected object", "objects and hands in frame", "#D6B9F8", "follow the object", "intimate and clear", "soft ambience", "measured", "cinematic", "match cut", "sparse", "object labels", 6, "reveal the connection", "readable without faces"),
    "Mystery and Suspense": ("controlled disclosure", "an unexplained detail", "hard side light and partial reveals", "#E8AE81", "creeping push", "quiet, precise", "low drone", "building", "cinematic", "hard cut", "sparse", "clue markers", 6, "pay off the opening clue", "resolve the premise"),
    "Futuristic Technology": ("grounded speculation", "a near-future scene", "dark surfaces and cyan instrument light", "#72DFEB", "precise orbit", "inquiring", "modular synth", "brisk", "minimal", "shape match", "medium", "wireframe models", 5, "name the open question", "separate evidence and prediction"),
    "Animated Infographics": ("quantitative comparison", "the meaningful difference", "flat geometry on charcoal", "#B8E57C", "scale to compare", "crisp", "rhythmic clicks", "brisk", "bold", "shape match", "medium", "scaled bars and labels", 5, "state the comparison", "show units and baseline"),
}

PRESETS = {name: dict(zip(FIELDS, values, strict=True)) for name, values in _PROFILES.items()}
