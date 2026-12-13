# Local API

Use `http://127.0.0.1:8765` with the [Windows launcher](INSTALLATION.md). The server expects a single trusted local user. Keep it on loopback. Browser writes must originate from the same host and port. Use JSON objects for changes except the two binary upload endpoints. Refer to [the route implementations](app/main.py), [field validation](app/contracts.py) and [local OpenAPI description](http://127.0.0.1:8765/openapi.json).

## Create, render and revise from PowerShell

Start the studio, then run the following in another PowerShell window. The explicit `demo` selection keeps the example offline regardless of saved defaults. Use an empty output folder for downloads.

```powershell
$root = 'http://127.0.0.1:8765'
$request = @{
    prompt = 'What if Earth stopped rotating?'
    options = @{ mode = 'demo'; duration = 10; resolution = 720; fps = 30; language = 'en' }
} | ConvertTo-Json -Depth 6
$project = Invoke-RestMethod -Uri "$root/api/projects" -Method Post -ContentType 'application/json' -Body $request
$endpoint = "$root/api/projects/$($project.id)"

function Wait-ReelForgeProject([string]$Url) {
    $deadline = (Get-Date).AddMinutes(30)
    do {
        $state = Invoke-RestMethod -Uri $Url
        Write-Host $state.status $state.stage $state.progress
        if ($state.status -notin 'queued', 'running') { return $state }
        Start-Sleep -Seconds 2
    } while ((Get-Date) -lt $deadline)
    throw 'Stopped waiting. The studio may still be working.'
}

$cut = Wait-ReelForgeProject $endpoint
if (-not $cut.video_url) { throw "No export. $($cut.error)" }
$cut.quality
Invoke-WebRequest -UseBasicParsing -Uri "$root$($cut.video_url)" -OutFile 'first-cut.mp4'
Invoke-WebRequest -UseBasicParsing -Uri "$endpoint/archive" -OutFile 'first-cut.zip'

$edit = Invoke-RestMethod -Uri "$endpoint/revision" -Method Post -ContentType 'application/json' -Body '{"instruction":"Make the music quieter."}'
$edit.version
Invoke-RestMethod -Uri "$endpoint/render" -Method Post -ContentType 'application/json' -Body '{}'
$revised = Wait-ReelForgeProject $endpoint
$revised.files
```

Inspect `quality.passed`, `quality.issues` and `review.status` before using an export. To edit fields directly, start from the latest project detail, mutate its timeline, then send a version-checked patch. Preserve the entire scenes array.

```powershell
$latest = Invoke-RestMethod -Uri $endpoint
$latest.timeline.scenes[0].title = 'No warning.'
$change = @{ base_version = $latest.version; timeline = $latest.timeline } | ConvertTo-Json -Depth 40 -Compress
Invoke-RestMethod -Uri $endpoint -Method Patch -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes($change))
```

A saved edit is a new version. Call `POST /render` on that project to produce its MP4. To recover a downloaded editable cut as a separate project, send the ZIP bytes.

```powershell
$copy = Invoke-RestMethod -Uri "$root/api/import" -Method Post -ContentType 'application/zip' -InFile 'first-cut.zip'
$copy.id
```

## Routes

The following routes are relative to `/api`. Replace braces with the returned identifiers.

| Method and path | Contract |
| --- | --- |
| `GET /health` | Studio ID, service health and worker liveness. |
| `GET /bootstrap` | Studio name, settings, projects, assets, styles, brands, preset names, provider configuration, transcription availability and counts. |
| `GET /costs?project_id={id}` | Ledger report. Omit the query for all projects. |
| `POST /projects` | `{"prompt":"First Light","options":{"mode":"demo"}}` returns HTTP 201 and a queued project summary. The prompt is required, up to 8,000 characters. |
| `GET /projects/{id}` | Summary plus prompt, options, current timeline, version history, recent log entries and available file URLs. Cost and review data appear when available. |
| `GET /projects/{id}/events` | Server-sent events. Each `data` value is the complete project detail. The stream closes when the job is no longer queued or running. Close the client EventSource at that point. |
| `PATCH /projects/{id}` | Accepts `title`, a complete `timeline`, or both. Include `base_version` to reject conflicting edits. |
| `POST /projects/{id}/revision` | `{"instruction":"Change the subtitles to yellow."}` applies a revision up to 1,600 characters. Unsupported local requests can use paid planning on a configured cloud project. |
| `POST /projects/{id}/preview` | Enqueues a local edit preview of an existing storyboard, up to 640 pixels along the long edge. Read `preview_url` and `preview_quality` on the current project detail. It does not replace the master. Changed cloud narration needs a recorded take. |
| `POST /projects/{id}/render` | Enqueues production using the current version or generates a plan if required. **This clears dry-run mode** and can incur charges for cloud projects. |
| `POST /projects/{id}/cancel` | Cancels queued work or requests cooperative cancellation. A running job can take time to stop. |
| `POST /projects/{id}/restore` | `{"version":1}` copies an earlier timeline into a new version. |
| `POST /projects/{id}/duplicate` | Creates an independent draft using the current storyboard. Returns a new project ID. |
| `DELETE /projects/{id}` | Permanently removes the project, versions, jobs and its renders. Shared assets and cost records remain. |
| `GET /projects/{id}/files/{filename}?v={version}` | Returns the chosen version's file. Default is current. Supports byte-range playback. Add `download=true` for an attachment. Prefer the URLs in `files`. |
| `GET /projects/{id}/frames/{version}/{index}` | JPEG of a rendered scene, one-based. |
| `GET /projects/{id}/archive` | Editable ZIP of the current cut, referenced inputs and available export files. |
| `POST /import` | Binary project ZIP. HTTP 201 returns a new draft. |
| `POST /assets?name={filename}&license={source}&kind={role}` | Binary file with URL-encoded name and source or license. Role is optional. Returns HTTP 201 with ID, digest, metadata and file URL. |
| `GET /assets/{id}/file` | Original media bytes. |
| `POST /assets/{id}/transcribe` | `{"language":"en"}` or `{"language":"he"}` for an `audio` or `voiceover` recording up to 180 seconds. Requires the local speech package and model. Returns provisional `text` and timed `words`. |
| `POST /styles/analyze` | `{"name":"Morning","asset_ids":["<video-id>"]}` saves a measured profile from one to four reference videos. |
| `POST /styles` or `POST /brands` | Send a named JSON profile. Include its `id` to edit an existing profile. Omit it for a new record. |
| `DELETE /styles/{id}` or `DELETE /brands/{id}` | Removes a saved profile. |
| `POST /providers/{id}/test` | Connection check for `local`, `openai`, `runway` or `pexels`. Inspect `ok` and `detail`. Provider credentials are configured on the server. |
| `POST /settings` | Updates supported preferences including `name`, `theme`, interface `language`, `default_mode`, `default_duration`, `default_style` and `budget_usd`. Server ceilings remain separate. |

Bodyless actions also accept `{}`. Project states include `queued`, `running`, `draft`, `completed`, `review`, `failed` and `cancelled`. An estimate can finish successfully with no video. A project in review can have an export with unresolved issues. Use `video_url` and the version-specific `files` map to detect delivery.

The standalone examples are served outside the API prefix. For instance, `GET /examples/earth/video.mp4` and `GET /examples/hebrew/project.zip` serve files in the corresponding example directory.

## Creation options and timeline fields

- `mode` accepts `demo`, `economy`, `balanced`, `cinematic` and `custom`. The initial stored default is `demo`. Set `dry_run: true` for a forecast without dispatch. Cloud forecasts do not produce scenes. Use `budget_usd` and `max_retries` (0–2) with the [server limits](COSTS.md).
- `language` accepts `auto`, `en` or `he`. Set `style` to a preset from bootstrap. Optional `style_id` and `brand_id` refer to saved profiles. `script` accepts up to 5,000 characters, subject to the local sentence limits.
- `duration` is 5–180 seconds. Use `aspect_ratio` of `9:16`, `1:1` or `16:9`, `resolution` of 720 or 1080, and `fps` of 24, 30 or 60. Explicit `width` and `height` override preset dimensions and must be even, 128–1920 pixels. `platform` records the target. The studio does not publish externally.
- Outside demo, choose `provider` of `openai` or `local`, `visual_provider` of `auto`, `motion`, `pexels`, `openai` or `runway`, and `voice_provider` of `local` or `openai`. Research accepts `auto`, `required` or `off`. Demo enforces local providers.
- Select up to 24 `asset_ids`. Keep background and recording IDs in scene order. The first music selection supplies the score. Use `voice`, `voice_speed` (0.7–1.4 on creation), `music_style`, `music_volume` (0–1), `subtitles`, `subtitle_style` and hexadecimal `subtitle_color` to override defaults.
- Timeline patches additionally support `music_id`, `sfx_volume`, `subtitle_position` (0.42–0.84), `subtitle_scale` (0.65–1.5), `subtitle_group` (1–9), `subtitle_box` and `subtitle_keywords`. Preserve any existing fields you still need.
- A patch contains 1–48 scenes with distinct stable `id` values, `title`, `narration`, `visual` and `duration` in seconds. Local motifs include `globe`, `equator`, `wind`, `ocean`, `orbit`, `ripple`, `prism`, `fold`, `spectrum` and `constellation`. Use library IDs in `asset_id`, `overlay_id`, `voice_id` and `sfx_id`. Never submit filesystem paths as inputs.
- Edit `transition` and `look` using the [supported filter names](engine/composite.py). A clip can set `trim_start` and `speed` (0.2–4). Use `layout` of `pip`, `split` or `logo`. For an inset, set `overlay_width`, `opacity` and up to 12 increasing `keyframes` such as `[{"t":0,"x":0.1,"y":0.25,"scale":0.8,"opacity":0},{"t":2,"x":0.5,"y":0.25,"scale":1,"opacity":1}]`. Time is scene-relative in seconds. Coordinates are normalized to the frame. Each point can specify `scale` (0.1–2) and `opacity` (0–1).
- To use a reviewed recording transcript, set the scene's `voice_id`, `narration` and `words` together. Supply 1–800 non-overlapping entries with `text`, `start` and `end` in seconds relative to the recording. The text must match the narration. Set `words` to `null` to discard stale timing. The export's `words.json` uses whole-video times.

### Split edits

Set a video scene's `source_volume` above zero to use the clip's sound. Set `audio_lead` for a J-cut or `audio_tail` for an L-cut, each from 0 to 10 seconds. The renderer keeps the picture and speech on the original timeline. The lead is limited by the available trim before the shot, taking speed into account. Both edges are limited to the project. A short source loops with the picture. Overlaps are summed, peak limited and ducked. Read `quality.mix.source_edits` for the applied times. Set `freeze_tail` in seconds to hold just the picture.

## Uploads and errors

Send raw file bytes with a binary content type. File names and license descriptions belong in the query string. Keep sensitive information out of these fields. The individual file limit is 128 MiB. The archive limit is 512 MiB including the separate expanded-size check.

| Accepted formats | Roles |
| --- | --- |
| JPG, JPEG, PNG, WebP | `image`, `product`, `logo` |
| MP4, MOV, WebM | `video`, `footage`, `reference` |
| WAV, MP3, M4A, OGG | `audio`, `voiceover`, `sfx`, `music` |

JSON requests must include Content-Length and fit within 512,000 bytes. The server limits writes to 120 per minute per client IP. Errors usually carry a `detail` field. A 403 indicates a rejected origin, 404 an unknown resource, 409 a busy project, conflicting version or speech job, 415 the wrong upload type, 422 invalid content or settings, and 429 a request limit. Speech can return 503 for missing dependencies and 504 for timeout. A queued job can fail after HTTP 201. Inspect its `error`, `logs` and [recovery instructions](TROUBLESHOOTING.md) before retrying.
