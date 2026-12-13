# How a ReelForge cut is built

## Deployment model

The Windows launcher serves the compiled React and TypeScript client, FastAPI routes and a single background worker from one loopback process. SQLite in WAL mode supplies durable jobs and versions. The file system holds large media. FFmpeg processes bounded clips and final encoding. This keeps the default path usable on a CPU-only PC with 8 GB of memory, without a second web server, database service, broker or GPU. The installation includes the prebuilt frontend. Operator [skills](SKILLS.md) are independent of runtime dispatch.

```text
Browser
  ├─ /static and /                       React studio
  └─ /api                               FastAPI + project events
       ├─ app.store                     studio.sqlite3
       ├─ app.media and app.archive     uploads, profiles, portable inputs
       └─ app.worker                    one durable job at a time
            ├─ studio_director          plan, research, revisions, providers
            │    └─ budget.Ledger       provider-costs.sqlite3
            ├─ engine.render            audio, timing, pictures, captions, MP4
            └─ app.review               validation, optional creative repair
```

[run_studio.py](run_studio.py) checks port ownership, binds `127.0.0.1` and opens the browser after a health response. [app/config.py](app/config.py) loads missing server environment variables from `.env`. Use one instance per data directory. There is no user authentication, multi-tenant isolation or remote service perimeter.

## From prompt to export

1. **Intake.** [app/main.py](app/main.py) applies local origin and request-size checks. [app/contracts.py](app/contracts.py) accepts known options, validates supported values and resolves asset selections. The API creates a project and its first queue entry in one transaction. The browser can subscribe to full project snapshots via server-sent events. Stage messages and percentages come from the worker.
2. **Planning.** [studio_director](studio_director/__init__.py) combines the selected [preset](studio_director/presets.py), saved style, brand and project overrides. It estimates costs before dispatch. Demo chooses an authored bilingual storyboard or splits a supplied script into scenes. Cloud direction uses evidence and validated structured responses. Optional research and external media transfer are described in [Providers](PROVIDERS.md). Cloud dry runs stop at a forecast. The initial plan includes social copy, source records and provider choices.
3. **Inputs.** Local picks take priority where supplied. Provider adapters obtain missing imagery and voice according to the selected policy. Cloud assets can be requested using provisional scene durations. The renderer resolves final timing from the actual speech. [app/media.py](app/media.py) checks uploads, streams to bounded temporary files and stores accepted content by SHA-256. Style DNA samples up to 90 seconds per reference at four frames per second. Differences between samples estimate cuts and motion. Profiles include brightness, contrast, palette, average shot length and audio statistics. Transients describe abrupt changes in the combined mix. These measurements have limited knowledge of story, typography or intent.
4. **Narration and frame allocation.** [engine/audio.py](engine/audio.py) uses supplied recordings or synthesizes missing lines. Windows SAPI speech events are mapped to UTF-16 offsets. The optional [local transcription service](engine/transcription.py) derives provisional word times for recordings. Without usable word marks the engine estimates positions from active speech and token lengths. Alignment provenance is recorded per scene. The scheduler budgets whole frames for each take plus breathing room, then apportions spare frames by requested length. If the dialogue is longer than requested, the cut can extend. An assembled timeline over 185 seconds is rejected.
5. **Mix and captions.** Voice, music and effects are separate 48 kHz stems. A speech-level envelope ducks the music. [Mastering](engine/mastering.py) measures the stereo mix and targets −16 LUFS integrated loudness with a −2 dBTP pre-encode ceiling. The [caption writer](engine/captions.py) converts the same final word positions to SRT and animated ASS. WebVTT is derived from the SRT. Hebrew uses logical Unicode text, explicit word placement and complex font shaping.
6. **Picture and encoding.** [engine/visuals.py](engine/visuals.py) draws original time-driven frames. The globe uses a [credited NASA texture](engine/assets/CREDITS.md). Alternatively, FFmpeg trims and reframes uploaded or generated media. These scene clips omit the source sound. [engine/composite.py](engine/composite.py) adds a selected grade, transition and optional overlay. Transition blends begin with a held outgoing frame to preserve timing. A split screen uses stacked views in portrait and side-by-side views in landscape. Position keyframes control an inset or logo. [engine/render.py](engine/render.py) concatenates picture clips, scales to delivery size, applies ASS titles and captions, and muxes H.264 YUV 4:2:0 with stereo AAC in a fast-start MP4.
7. **Review and release.** The engine probes stream properties, decodes video, samples luminance for black frames and freezes, checks subtitle timing and measures decoded audio including true peak, loudness and silence. It extracts a cover and a JPEG per scene. [app/review.py](app/review.py) can request [optional creative review](studio_director/review.py) of scene stills and the timed script. Eligible provider imagery with serious defects may be regenerated within the retry and cost limits. The worker compares results and keeps the better qualifying export. Uploaded imagery stays intact. Unresolved technical or major creative issues yield `review` and the available files. Inspect skipped or unavailable AI reviews separately. Human review remains necessary for accuracy, taste, voice and motion.

### Timing and previews

For an incoming **cut on beat** with a supplied music track, [engine/rhythm.py](engine/rhythm.py) measures positive spectral flux in short windows. It chooses the nearest usable attack within 0.35 seconds, constrained by the minimum frame count of both adjacent takes. Unmatched cuts retain their planned timing. The quality report records the requested frame, chosen frame and match status.

An explicit preview job uses the saved storyboard, available media and local rendering. It limits the picture's long edge to 640 pixels and stores its own report and MP4 by project, version and job. It bypasses new paid asset requests. This allows checking a draft without changing its full-resolution delivery. The final render has its own verification and export record.

## Persistence and recovery

[app/store.py](app/store.py) applies ordered [SQL migrations](app/migrations) with `PRAGMA user_version`. Writes use immediate transactions. Project versions hold JSON timelines, including scene metadata and references to tracks. Timeline edits, revisions and restores append a version. Rendering fills the selected version with measured timing and delivery metadata. The database points to the latest accepted export for that version. Download an archive to preserve a particular cut independently.

| Under the configured data directory | Contents |
| --- | --- |
| `studio.sqlite3` | Projects, version timelines, queued and running jobs, event history, export pointers, library metadata, style and brand profiles, preferences. |
| `provider-costs.sqlite3` | Operation fingerprints, reservations, results, remote IDs and usage records. Preserve this even if deleting a project. |
| `assets/` and `provider-media/` | User and provider inputs. Projects may share underlying files. |
| `speech-cache/` and `scene-cache/` | Reusable generated narration and picture clips. Frame count is checked when reusing a scene. |
| `renders/<project>/v<version>-j<job>/` | Export, dialogue, stems, sidecars and reports. Repair candidates can use sibling folders. |
| `tmp/` and `worker.lock` | Upload and archive staging plus an OS-level worker lock. A lock file on disk alone does not indicate a live worker. |

A unique partial index prevents multiple active jobs for one project. The worker claims jobs in queue order and saves stage changes. On startup it marks cancelled work and requeues interrupted running jobs. A restored job resumes from its saved plan or replans if none was committed. It can repeat local steps. The [provider ledger](studio_director/budget.py) reuses matching completed operations and retains holds for uncertain paid calls. This prevents blind resubmission after lost responses. See [cost recovery](COSTS.md).

## Boundaries

- The browser receives local URLs. Server code resolves media under the configured asset and provider directories. FFmpeg is invoked with argument arrays, restricted protocols and a controlled filter vocabulary. No generated code is executed.
- [Project ZIPs](app/archive.py) use a `reelforge/1` manifest, related media and license notes. Imports reject unsafe paths, validate inputs and allocate fresh local IDs. The ZIP is a snapshot of one storyboard. It excludes the complete version history and server ledger. Use a stopped full-directory backup for disaster recovery. Stored database paths can be absolute.
- Same-origin write checks, response headers, rate limits and loopback binding reduce accidental exposure. Treat local users, the data directory and environment as trusted. Keep exported prompts, recordings, media and timelines private unless cleared for sharing.
- The worker uses one picture stream plus an optional simultaneous layer per scene. This model does not expose arbitrary nested tracks. Social targets are export metadata. Future scheduling or publishing would need its own permission model and durable delivery receipts.
