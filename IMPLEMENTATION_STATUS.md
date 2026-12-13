# ReelForge AI implementation status

The Windows studio is operational for local production. Start [Start.cmd](Start.cmd) and open [the local studio](http://127.0.0.1:8765). The development run used no paid services and published nothing. External generation and several advanced editorial capabilities remain open.

## Actual deliveries

| Film | Picture | Speech | Audio measured after AAC encoding | Files |
| --- | --- | --- | --- | --- |
| What if Earth suddenly stopped rotating? | 31.00 s, 1080 × 1920, 930 frames, 5 shots | Microsoft David Desktop, 66 timed words | −16.74 LUFS, −1.61 dBTP | [Watch](examples/earth/video.mp4) · [Edit](examples/earth/project.zip) · [QC](examples/earth/quality.json) |
| אור בתנועה | 10.00 s, 720 × 1280, 300 frames, 2 shots | Microsoft Asaf, 14 timed words | −16.92 LUFS, −1.92 dBTP | [Watch](examples/hebrew/video.mp4) · [Edit](examples/hebrew/project.zip) · [QC](examples/hebrew/quality.json) |

Both masters were rendered with a 1080-pixel graphics limit. FFprobe confirmed H.264, 30 fps, yuv420p and stereo AAC at 48 kHz. Full picture and audio decoding succeeded. Four samples per second showed no unexpected black frames or extended freezes. No silent intervals were flagged. Manual frame inspection covered all seven scenes, including Hebrew punctuation, right-to-left highlights and the mixed Latin and Hebrew title. The closing English title was rebalanced to put each sentence on its own line.

Each archive passed ZIP integrity checks, contained the exact delivered MP4 and reopened in the studio as a new editable draft. Both imported projects rendered again and returned HTTP 206 for partial video playback. Generated takes travel with their measured timings. Re-encoding a take can change the final loudness slightly.

## Implemented and exercised

- The local director handles two authored stories and user-supplied scripts in English and Hebrew. It builds a storyboard, editable scene timings and social copy. The studio includes 18 editorial presets, asset intake, brand kits, revision commands, undo and redo, saved versions, duplication and restoration.
- The renderer fits pauses around actual narration. It supports original procedural scenes, stills, video, trim, speed, picture holds, grading, transitions, split screen, logos and picture-in-picture overlays with position, scale and opacity keyframes.
- Local recording transcription uses an optional installed faster-whisper model. The editor can play from a word, change text and times and split a merged word. The machine transcript is provisional. On the Hebrew demonstration, recognition merged two words. The shipped subtitles use speech events.
- Captions support grouping, size, vertical position, backgrounds, keywords, current-word highlights and animated bold or restrained styles. Exports include ASS, SRT, WebVTT, words, stems, thumbnail, credits, timeline, social metadata and costs.
- The mixer ducks music and optional original footage audio under narration. It synchronizes selected cuts with nearby attacks in uploaded music while preserving the speech window. Two-pass mastering measures and checks the encoded track. Style DNA estimates visual cuts, shot length, motion, color palette, mixed-audio levels, dynamics and transients.
- The SQLite queue supports restart recovery, cancellation, single-worker locking, progress, local previews up to 640 pixels on the long side and final rendering. Draft previews have separate files and metadata. Local dry-run edits survive final production.
- The [skills index](SKILLS.md) covers 101 requested guides and three shared utilities. Tests check their structure, referenced files and representative media scripts. The reference Claude catalog was inaccessible. The guides were authored independently using the brief and public references.

## Verification

| Check | Last result |
| --- | --- |
| `.venv\Scripts\python.exe -m pytest -q` | **100 passed in 71.49 s**, including offline transcription, split audio edits and real render tests |
| `.venv\Scripts\python.exe -m engine.demo both` | Both masters passed with matching MP4s inside their archives |
| `node node_modules/typescript/bin/tsc --noEmit` and `node build.mjs` in web | Both succeeded |
| `tests/ui.cjs` with RF_UI_EDIT and RF_UI_SPEECH set to 1 | Chrome passed including draft QC after a JPEG overlay, transcript split and preview playback |
| Style DNA | Found four cut candidates in the Earth reel and one in the Hebrew reel |
| Credentials and spending | No cloud generation tested. Local API cost $0 |

See [development instructions](DEVELOPMENT.md) for commands. The project-local Python 3.12 environment passed dependency checks. TypeScript type checking and the production bundle build passed. The Chrome automation exercises real uploads and playback, a render and overlay re-render, history, archive download, revision, responsive layouts and Hebrew RTL. An earlier browser pass exposed full-range JPEG metadata in a draft. The renderer now converts levels before encoding, with direct regression tests on both JPEG backgrounds and overlays.

## Implemented, awaiting live credentials

OpenAI planning, image generation, speech and optional visual review, Pexels retrieval and Runway generation have server adapters. Offline tests cover request construction, errors, reservations and budget limits. Live provider access, actual billing, timing and quality have not been certified. Keep all ceilings at zero for development. See [provider requirements](PROVIDERS.md) and [costs](COSTS.md).

## Partial or planned

- Free local production uses authored topics or supplied text. Arbitrary-topic writing and broad natural-language revisions require a configured planner. The supplied speech fallback estimates word positions when the synthesizer provides no events. Review recordings for names, merged words and numbers.
- Reference analysis does not identify individual instruments, voices, semantic hooks or exact font families. Beat detection follows nearby attacks. It does not infer bar structure. The creative review adapter uses sampled stills and text. Automated repair targets provider imagery and retains prior exports when checks fail.
- This is a single-user, loopback studio. The compositor uses FFmpeg and Python with bounded CPU settings. Source-audio J/L cuts are supported. Arbitrary multitrack automation, user LUT import, automatic semantic B-roll matching, live Remotion or HyperFrames composition, full 4K delivery and additional cloud vendors remain open. Remotion and HyperFrames have operator resources only.
- Windows installation and local operation were exercised. Docker Compose is provided but Docker is unavailable here. Publishing, external scheduling and automated billing reconciliation are disabled or outside this release.
