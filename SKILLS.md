# ReelForge operator skills

The library contains 101 production and engineering guides and three shared media utilities. Follow a link below to open the actual `SKILL.md`. Each guide states the input, output, procedure, checks and recovery steps. These are tools for people and coding agents. Starting ReelForge runs the [Python production pipeline](ARCHITECTURE.md) independently.

The guides were written for this repository from the requested capabilities. The external Claude catalog was unavailable for inspection. No private catalog implementation is bundled. Remotion and HyperFrames have optional [React](skills/remotion/assets/Insert.tsx) and [HTML](skills/hyperframes/assets/index.html) inserts for separate, appropriately licensed toolchains. Some creative tasks require manual review, a provider account or external tools. The [status report](IMPLEMENTATION_STATUS.md) distinguishes built-in functionality.

## Use a skill

1. Choose the task from the index. Give the operator its guide path, project version, permitted inputs and output destination. For example, ask an agent to read `skills/reelforge-review/SKILL.md` and check `examples/earth/video.mp4` for decode errors and visual discontinuities.
2. Read resource paths beginning with `assets/`, `references/` or `scripts/` relative to that skill folder. Run the commands from the repository root with the project interpreter. Keep the media license, originals and earlier renders intact.
3. Record measurements and inspect the result. If a needed dependency is absent, follow the guide's fallback. Provider access, publication and spending require independent authorization.

### Example checks on the Earth reel

```powershell
.\.venv\Scripts\python.exe skills/reelforge-review/scripts/examine.py examples/earth/video.mp4 --decode --count 8 --sheet earth-review.jpg
.\.venv\Scripts\python.exe skills/reelforge-subtitles/scripts/caption_audit.py examples/earth/words.json examples/earth/captions.srt --seconds 31
```

Use a new contact sheet name for each run. The caption audit compares saved words and cues. Listen to the actual dialogue to assess synchronization.

### Add a skill

Create `skills/<lowercase-slug>/SKILL.md`. Include a unique name matching its folder, a one-line description of when to use it, and an actionable workflow. Declare the expected output and how to validate it. Include failure handling, an example, and only the resources the workflow actually uses. Add a single linked entry to the matching section below and update the summary counts. For a runnable utility, add a success case and a rejected input to [the media tests](tests/test_skills_media.py). Check the index with `.\.venv\Scripts\python.exe -m pytest -q tests/test_skill_index.py`.

```markdown
---
name: dialogue-check
description: "Check a scene recording against its approved script before mixing."
---

# Check dialogue

Use one WAV and its approved script to produce a list of timestamped discrepancies.

1. Read the script and listen to the whole recording.
2. Compare names, units and numbers at the recorded times.
3. Confirm that each disputed phrase has a timestamp and a proposed correction.

Review the disputed passage twice. If it remains ambiguous, flag it for a new take.

**Example** Check whether the speaker says fifteen or fifty at 00:04.
```

## Creative skills

- [creative-director](skills/creative-director/SKILL.md) — Turn a ReelForge brief into production choices and a local or cloud storyboard.
- [audience-research](skills/audience-research/SKILL.md) — Identify the intended audience and evidence for a short-video concept.
- [content-research](skills/content-research/SKILL.md) — Collect traceable primary sources and research notes for factual narration.
- [fact-checking](skills/fact-checking/SKILL.md) — Check specific script claims, numbers and causal language against source records.
- [hook-generator](skills/hook-generator/SKILL.md) — Generate and compare truthful openings for a short ReelForge story.
- [viral-scriptwriting](skills/viral-scriptwriting/SKILL.md) — Write concise spoken copy with a defensible hook and payoff for short video.
- [natural-language-humanizer](skills/natural-language-humanizer/SKILL.md) — Polish narration that sounds formulaic or difficult to speak.
- [storytelling](skills/storytelling/SKILL.md) — Shape a short film into related scenes with a satisfying resolution.
- [cinematic-storyboarding](skills/cinematic-storyboarding/SKILL.md) — Create a shot-by-shot storyboard that maps speech to images and sound.
- [visual-direction](skills/visual-direction/SKILL.md) — Define a repeatable palette, light, composition and camera language.
- [shot-planning](skills/shot-planning/SKILL.md) — Plan camera angles, movement and coverage for a ReelForge sequence.
- [retention-optimization](skills/retention-optimization/SKILL.md) — Review pacing and identify places where a short film loses clarity or momentum.
- [seamless-loop-design](skills/seamless-loop-design/SKILL.md) — Create a loop where the last picture and sound reconnect to the opening.

## Video generation skills

- [ai-image-generation](skills/ai-image-generation/SKILL.md) — Plan and verify generated stills through the configured image adapter.
- [ai-video-generation](skills/ai-video-generation/SKILL.md) — Produce and evaluate an original moving shot with an authorized video provider.
- [image-to-video](skills/image-to-video/SKILL.md) — Animate a supplied photograph into a local motion plate for an editable scene.
- [cinematic-prompt-engineering](skills/cinematic-prompt-engineering/SKILL.md) — Write consistent scene prompts for image, stock or generated video inputs.
- [character-consistency](skills/character-consistency/SKILL.md) — Keep a recurring original subject recognizable across an edited sequence.
- [product-consistency](skills/product-consistency/SKILL.md) — Preserve product shape, lettering, materials and dimensions during creative edits.
- [visual-continuity](skills/visual-continuity/SKILL.md) — Match action direction and lighting across shots before final export.
- [stock-footage-search](skills/stock-footage-search/SKILL.md) — Find licensed stock footage and record source evidence through ReelForge.
- [asset-relevance-evaluation](skills/asset-relevance-evaluation/SKILL.md) — Rank candidate assets against a specific narration claim.
- [asset-quality-evaluation](skills/asset-quality-evaluation/SKILL.md) — Check resolution, compression, visible defects and usable coverage of local media.

## Video editing skills

- [professional-video-editing](skills/professional-video-editing/SKILL.md) — Assemble a story-driven rough cut and refine its timing against speech.
- [automated-timeline](skills/automated-timeline/SKILL.md) — Turn scene timing and measured speech into whole-frame edit boundaries.
- [intelligent-cutting](skills/intelligent-cutting/SKILL.md) — Select an in or out point around a spoken event or visible action.
- [cinematic-transitions](skills/cinematic-transitions/SKILL.md) — Build a motivated transition from two real clips in the offline plate tool.
- [dynamic-zoom](skills/dynamic-zoom/SKILL.md) — Create a restrained push toward a centered detail in a source plate.
- [camera-movement](skills/camera-movement/SKILL.md) — Plan a pan or translate a shot’s changing composition into crop keyframes.
- [professional-color-grading](skills/professional-color-grading/SKILL.md) — Balance exposure and color across compatible SDR footage.
- [b-roll-selection](skills/b-roll-selection/SKILL.md) — Choose supplemental footage that carries a specific part of a spoken line.
- [scene-composition](skills/scene-composition/SKILL.md) — Design a portrait frame around one focal subject and legible overlays.
- [split-screen](skills/split-screen/SKILL.md) — Compose two local clips in synchronized portrait panels.
- [speed-ramping](skills/speed-ramping/SKILL.md) — Compress the tail of a motion plate with a continuous speed change.
- [beat-synchronization](skills/beat-synchronization/SKILL.md) — Locate likely musical attacks and align selected cuts without shifting dialogue.
- [vertical-reframing](skills/vertical-reframing/SKILL.md) — Convert a source to 9:16 using a controlled crop and measured output.
- [subject-tracking](skills/subject-tracking/SKILL.md) — Follow a moving subject with manually measured crop keyframes.
- [background-removal](skills/background-removal/SKILL.md) — Replace a uniform green backdrop with an approved plate using chroma key.
- [reference-video-analysis](skills/reference-video-analysis/SKILL.md) — Extract measured style features from one to four authorized references.
- [editing-style-extraction](skills/editing-style-extraction/SKILL.md) — Translate a measured reference profile into an original edit treatment.
- [video-restoration](skills/video-restoration/SKILL.md) — Reduce mild noise and restore edge definition on a short source.

## Motion graphics skills

- [remotion](skills/remotion/SKILL.md) — Author an optional frame-driven React motion insert for a licensed Remotion installation.
- [hyperframes](skills/hyperframes/SKILL.md) — Build a seekable HTML animation for an external HyperFrames project.
- [kinetic-typography](skills/kinetic-typography/SKILL.md) — Make title or emphasis movement land on a spoken word.
- [animated-infographics](skills/animated-infographics/SKILL.md) — Design a motion graphic that explains a comparison with legible labels.
- [animated-maps](skills/animated-maps/SKILL.md) — Animate an attributed route or regional highlight without geographic distortion.
- [animated-statistics](skills/animated-statistics/SKILL.md) — Animate a numeric reveal tied to a supported measurement.
- [animated-timelines](skills/animated-timelines/SKILL.md) — Build a chronological graphic with frame-accurate event reveals.
- [animated-diagrams](skills/animated-diagrams/SKILL.md) — Explain a mechanism through motion, labels and directional cues.
- [motion-design](skills/motion-design/SKILL.md) — Create a reusable native procedural scene for the existing compositor.
- [parallax-animation](skills/parallax-animation/SKILL.md) — Design depth motion from separate approved foreground and background elements.
- [3d-visualizations](skills/3d-visualizations/SKILL.md) — Create an inspectable projected globe or spatial explanatory shot.
- [product-animations](skills/product-animations/SKILL.md) — Create a product reveal while keeping supplied product details intact.
- [lower-thirds](skills/lower-thirds/SKILL.md) — Compose a timed identifier that avoids the subtitle band.
- [title-sequences](skills/title-sequences/SKILL.md) — Design a concise opening title with motion and an immediate visual hook.

## Audio skills

- [voiceover-generation](skills/voiceover-generation/SKILL.md) — Produce narration before setting visual scene lengths.
- [voice-direction](skills/voice-direction/SKILL.md) — Direct speaking rate, tone and pauses for a consistent narrator.
- [pronunciation-correction](skills/pronunciation-correction/SKILL.md) — Correct misread names, acronyms, numbers and units in narration.
- [automatic-sound-design](skills/automatic-sound-design/SKILL.md) — Assign motivated audio cues to the actions in a structured timeline.
- [background-music](skills/background-music/SKILL.md) — Prepare an original or licensed score for a ReelForge sequence.
- [music-selection](skills/music-selection/SKILL.md) — Compare licensed tracks for fit, timing and speech intelligibility.
- [audio-ducking](skills/audio-ducking/SKILL.md) — Reduce backing music under spoken phrases with controlled recovery.
- [audio-normalization](skills/audio-normalization/SKILL.md) — Measure and correct loudness for a delivered ReelForge mix.
- [environmental-audio](skills/environmental-audio/SKILL.md) — Build location continuity with an authorized ambience track.
- [sound-effects](skills/sound-effects/SKILL.md) — Design and synchronize a discrete accent or transition sound.
- [cinematic-audio-mixing](skills/cinematic-audio-mixing/SKILL.md) — Balance dialogue, score, ambience and effects for final delivery.

## Subtitle skills

- [automatic-transcription](skills/automatic-transcription/SKILL.md) — Transcribe approved recorded speech with an existing offline speech model.
- [word-level-alignment](skills/word-level-alignment/SKILL.md) — Validate word boundaries against a spoken script and actual recording.
- [animated-subtitles](skills/animated-subtitles/SKILL.md) — Animate grouped subtitles from recorded word spans.
- [dynamic-word-highlighting](skills/dynamic-word-highlighting/SKILL.md) — Emphasize the actively spoken token in a caption group.
- [subtitle-layout](skills/subtitle-layout/SKILL.md) — Fit subtitle groups within the delivered frame using measured font widths.
- [hebrew-typography](skills/hebrew-typography/SKILL.md) — Check Hebrew shaping, punctuation, digits and mixed-language word order.
- [rtl-support](skills/rtl-support/SKILL.md) — Check bidirectional behavior across the studio editor and encoded media.
- [subtitle-safe-zones](skills/subtitle-safe-zones/SKILL.md) — Audit caption clearance from platform controls and essential visual content.

## Quality assurance skills

- [video-quality-review](skills/video-quality-review/SKILL.md) — Inspect the encoded media for technical faults and weak shot choices.
- [audio-quality-review](skills/audio-quality-review/SKILL.md) — Find silent sections, clipping, abrupt cuts and narration masking.
- [visual-consistency-review](skills/visual-consistency-review/SKILL.md) — Compare color, screen direction and recurring subjects across an encoded sequence.
- [script-quality-review](skills/script-quality-review/SKILL.md) — Audit the spoken script for clarity, evidence and fit to actual running time.
- [engagement-review](skills/engagement-review/SKILL.md) — Assess opening clarity, pacing and payoff using explicit editorial criteria.
- [ai-artifact-detection](skills/ai-artifact-detection/SKILL.md) — Check generated shots for spatial and temporal defects.
- [subtitle-quality-review](skills/subtitle-quality-review/SKILL.md) — Check subtitle accuracy, timing, contrast and legibility in the delivered video.
- [automatic-scene-repair](skills/automatic-scene-repair/SKILL.md) — Apply a targeted verified correction to an existing ReelForge scene.
- [rendering-validation](skills/rendering-validation/SKILL.md) — Test scene construction, cache reuse and timeline fidelity before release.
- [final-export-validation](skills/final-export-validation/SKILL.md) — Confirm that the deliverable file and sidecars match a specific release brief.

## Social media skills

- [instagram-reels](skills/instagram-reels/SKILL.md) — Prepare a local Reel and its packaging for an Instagram handoff.
- [youtube-shorts](skills/youtube-shorts/SKILL.md) — Adapt a short film and title for a local YouTube Shorts handoff.
- [tiktok-video](skills/tiktok-video/SKILL.md) — Prepare an original TikTok-format handoff with checked audio and framing.
- [social-media-copywriting](skills/social-media-copywriting/SKILL.md) — Create truthful, platform-ready caption text and metadata for a completed video.
- [thumbnail-generation](skills/thumbnail-generation/SKILL.md) — Select and extract a clean cover image from a rendered video.
- [brand-consistency](skills/brand-consistency/SKILL.md) — Apply a selected brand kit and review the resulting film for deviations.
- [content-variation](skills/content-variation/SKILL.md) — Create controlled alternative edits from an existing storyboard.

## Engineering skills

- [ffmpeg](skills/ffmpeg/SKILL.md) — Design and verify an FFmpeg operation for a local ReelForge asset.
- [ffprobe](skills/ffprobe/SKILL.md) — Read machine-readable stream metadata and compare it with an export contract.
- [media-processing](skills/media-processing/SKILL.md) — Admit and normalize a user-supplied asset without exposing unsafe paths.
- [provider-integration](skills/provider-integration/SKILL.md) — Add or audit a real backend provider adapter with a safe local test path.
- [cost-optimization](skills/cost-optimization/SKILL.md) — Compare production costs and prevent duplicate or unbudgeted work.
- [production-orchestration](skills/production-orchestration/SKILL.md) — Trace or extend the production sequence from prompt to validated export.
- [background-jobs](skills/background-jobs/SKILL.md) — Diagnose and test the durable local production worker.
- [automated-testing](skills/automated-testing/SKILL.md) — Build and execute offline regression tests for ReelForge production behavior.
- [performance-optimization](skills/performance-optimization/SKILL.md) — Measure and reduce CPU, memory and render latency on low-memory machines.
- [error-recovery](skills/error-recovery/SKILL.md) — Recover a failed local job while avoiding data loss or duplicate provider charges.

## Shared utilities

- [reelforge-edit](skills/reelforge-edit/SKILL.md) — Run the tested FFmpeg plate utility when preparing silent 9:16 B-roll, comparisons, transitions, simple green-screen composites or retimed inserts.
- [reelforge-review](skills/reelforge-review/SKILL.md) — Decode a ReelForge master or inspect an audio stem, sample timed frames, estimate audio levels and identify potential musical attacks with local tools.
- [reelforge-subtitles](skills/reelforge-subtitles/SKILL.md) — Run a strict timing and text audit of ReelForge words.json against the corresponding UTF-8 subtitle file, optionally deriving a new WebVTT sidecar.
