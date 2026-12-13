# Development workflow

Read [AGENTS.md](AGENTS.md), [CONTINUE.md](CONTINUE.md), [IMPLEMENTATION_STATUS.md](IMPLEMENTATION_STATUS.md) and [the architecture](ARCHITECTURE.md) first. Use the project-local Python 3.12 interpreter. Keep API spending disabled and use a separate data directory for browser and integration work. Publishing is outside this workflow.

## Reproduce a local cut

From the repository root after [installation](INSTALLATION.md), use a dedicated PowerShell session.

```powershell
$env:PYTHONUTF8 = '1'
$env:REELFORGE_MAX_JOB_USD = '0'
$env:REELFORGE_MAX_DAY_USD = '0'
$env:REELFORGE_MAX_MONTH_USD = '0'
$env:REELFORGE_AI_REVIEW = '0'
$env:REELFORGE_DATA_DIR = 'data\dev'
.\.venv\Scripts\python.exe -m scripts.check
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m engine.demo both --output data\dev\examples
```

The demo command writes real MP4s, per-scene JPEGs, caption tracks, WAV stems, quality and cost reports, editable ZIPs and social copy. Inspect the files under `data\dev\examples\earth` and `data\dev\examples\hebrew`. To render the release examples at their usual paths, preserve the previous masters first, then run

```powershell
$env:REELFORGE_GRAPHICS_EDGE = '1080'
.\.venv\Scripts\python.exe -m engine.demo both
.\.venv\Scripts\python.exe -m pytest -q
```

The second render targets `examples/` and replaces same-named files. Use 640 for lower-memory iteration. An installed English and Hebrew synthesizer is needed to create both from scratch. `Test.cmd` runs the dependency check and test suite. Some tests inspect the existing release examples.

### Check actual delivery files

```powershell
ffprobe -v error -show_entries stream=codec_name,width,height,pix_fmt,avg_frame_rate,sample_rate,channels,duration -of json examples/earth/video.mp4
.\.venv\Scripts\python.exe skills/reelforge-review/scripts/examine.py examples/hebrew/video.mp4 --decode --count 8 --sheet data/dev/hebrew-review.jpg
.\.venv\Scripts\python.exe skills/reelforge-subtitles/scripts/caption_audit.py examples/hebrew/words.json examples/hebrew/captions.srt --seconds 10
```

Use a new contact sheet destination for each check. Compare measured duration, frame rate, stereo AAC and H.264 delivery to the intended cut. Check `quality.json` for issues, decoded peaks, silence, loudness, alignment and frame samples. Review the opening, every cut and the ending at delivery size. Verify actual speech against caption highlights, Hebrew punctuation, digits and mixed Latin text. Check licenses, cost and disclosure records. Use the [local API examples](API.md) to verify creation, playback, revision and archive import after changes.

## Frontend

The checkout includes `web/static/studio.js` and `studio.css`. TypeScript and React source lives in `web/src`. The build bundles JavaScript with esbuild and copies font assets and package license files. Check the stylesheet separately when editing CSS. Use Node.js and pnpm with the existing lockfile.

```powershell
Push-Location web
pnpm.cmd install --frozen-lockfile
node node_modules/typescript/bin/tsc --noEmit
node build.mjs
Pop-Location
```

Run all checks after UI changes. Ensure the generated bundle and corresponding source changes ship together. Reload the page after a rebuild. Test both theme directions, keyboard navigation and small viewports.

### Browser smoke test

Use an isolated service with no configured provider keys. Set the zero limits above, then use a fresh data directory in the same shell.

```powershell
$env:REELFORGE_DATA_DIR = 'data\ui-check'
.\.venv\Scripts\python.exe run_studio.py --no-browser --port 8771
```

The optional [Playwright script](tests/ui.cjs) requires an installed Chrome browser and a Node-resolvable `playwright` package. If it is installed in a separate tool environment, set `NODE_PATH` to that environment's `node_modules` directory. Verify it resolves in a second PowerShell window at the project root.

```powershell
node -p "require.resolve('playwright')"
$env:RF_UI_URL = 'http://127.0.0.1:8771'
$env:RF_UI_SCREENSHOTS = 'data\ui-check\shots'
$env:RF_UI_EDIT = '1'
node tests/ui.cjs
```

The edit path uploads a local example, renders, downloads an archive, tests undo and redo, applies overlay keyframes, rerenders, revises and deletes its test project. Use only a disposable data directory. Omit `RF_UI_EDIT` to exercise navigation, available demo playback, responsive layouts, local provider check and Hebrew light mode without that edit flow. Stop the isolated service with **Ctrl+C**.

## Change a production preset

[studio_director/presets.py](studio_director/presets.py) defines ordered `FIELDS` and one tuple per entry in `_PROFILES`. A strict zip prevents silently shortened configurations. Add a unique profile name and all 15 values in order. For example, the following entry describes a restrained exhibit label sequence.

```python
"Gallery Notes": (
    "one observation per line", "a small detail", "soft indirect light",
    "#E7D7BC", "slow lateral glide", "curious and measured", "soft piano",
    "measured", "minimal", "dissolve", "sparse", "fine labels",
    6, "return to the detail", "verify the caption against the source",
),
```

Use a known transition from [engine/composite.py](engine/composite.py) and a supported caption style. Add a planning test that checks the chosen accent, scene timing preference and music direction. Check both the `GET /api/bootstrap` result and any fallback preset names in `web/src/studio.tsx`. Confirm the visible settings in Advanced and inspect a rendered script. Some directives guide cloud prompts, while the local path uses the available templates and audio motifs.

## Add a provider

1. Define its scope and supported operations. Verify endpoint, model access, content terms, cancellation semantics and price from primary documentation. Record the source, verification date and unresolved restrictions in [Providers](PROVIDERS.md) and [Costs](COSTS.md).
2. Add only an empty server variable to `.env.example`. In [providers.py](studio_director/providers.py), expose configuration status and a read-only connection test. Keep authentication on the server. Add key redaction to error handling.
3. Build a narrowly scoped adapter with bounded requests and validated results. For remote media, authorize exact download hosts and schemes, restrict response sizes, verify formats and record credit, source and license. Enforce cancellation during polling. Never run generated code.
4. Add explicit selection, cost forecasting and missing-credential handling in [the director](studio_director/__init__.py). Use [budget.paid](studio_director/budget.py) with a stable operation specification, server-authoritative reserve and usage reconciliation. Preserve uncertain results and remote task IDs. Block paid dispatch when pricing is unavailable.
5. Extend API validation and the related browser controls. Add offline fixtures for success, malformed data, timeout, concurrent cap enforcement, cancellation, idempotency, unavailable credentials and disconnected dry runs. Record authenticated verification separately only after spending is authorized.

## Change a renderer, schema or skill

- For a new picture motif, implement a frame-driven composition in [engine/visuals.py](engine/visuals.py), register its name in the director's visual vocabulary and expose it in the editor. Include all output-affecting inputs in the scene cache key. Bump the relevant key version after changing rendering behavior. Render a short cut at multiple aspect ratios and compare actual pixels.
- For timeline changes, update [contracts](app/contracts.py), [archive mapping](app/archive.py), the renderer and browser together. Validate numeric bounds and new asset roles before invoking FFmpeg. Include tests for a prior archive, a round trip and hostile or malformed input.
- For persistent schema changes, add the next zero-padded forward-only SQL migration in [app/migrations](app/migrations). The store wraps each file in a transaction and updates `PRAGMA user_version`. Test a fresh database and an upgrade of an isolated copy. Preserve earlier project versions.
- For an operator workflow, use the [skills index and authoring example](SKILLS.md). Maintain skill files separately from the production worker.

Record verified commands, findings, test failures and unresolved limitations in [implementation status](IMPLEMENTATION_STATUS.md). Leave reproducible next steps in [continuation notes](CONTINUE.md).
