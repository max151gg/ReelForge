# ReelForge AI continuation

Read [AGENTS.md](AGENTS.md), [the verified milestone](IMPLEMENTATION_STATUS.md) and [the development guide](DEVELOPMENT.md) before changing code. The Windows local pipeline through delivery works. The remaining work is in the advanced editing, analysis and integration requirements of the original brief. Preserve the existing studio and editable cuts.

## Current workspace

- [Start.cmd](Start.cmd) starts or reopens the loopback studio on port 8765. It uses the existing Python 3.12 environment. Use one process per data directory. The main workspace has the original local Earth project and imported, rendered copies of [Earth](http://127.0.0.1:8765/#/projects/a08f4ce61c514095a2de4802f997cae4) and [Hebrew](http://127.0.0.1:8765/#/projects/320604cdb2884880ac91ddf01c0aa63c). These links are specific to this data directory. On a new installation, import the archives under examples.
- Schema 002 adds preview jobs. Full renders and previews share the queue. Previews must never call a paid provider or overwrite the saved master. Keep external fees, publication and AI review disabled for development. Preserve the operation ledger, media and earlier versions.
- The base install works without speech recognition. This PC also has faster-whisper 1.2.1 and cached small and tiny models. Local transcription is optional. Review recognition output before applying it. SAPI word events supplied the demo timing tracks.
- The studio normally limits the graphics plate to 640 pixels on the short side to save memory. Set `$env:REELFORGE_GRAPHICS_EDGE='1080'` in the current PowerShell process before rendering the reference masters. Allow more CPU time. The final titles and captions are typeset at output resolution.

## Repeat verification

1. Run `.\.venv\Scripts\python.exe -m scripts.check`, `.\.venv\Scripts\python.exe -m engine.demo both` and `.\.venv\Scripts\python.exe -m pytest -q`. The speech and archive cases use the demos. Check for skips on other machines.
2. Run TypeScript checking and `node build.mjs` in web. Run Chrome tests against an isolated data directory as described in [DEVELOPMENT.md](DEVELOPMENT.md). Add `$env:RF_UI_SPEECH='1'` to exercise a recording, split timing, save and preview. Keep that test away from the primary library.
3. Check `quality.json`, frame samples and actual playback for both languages. Confirm that JPEG overlays retain yuv420p in a preview and in a final render. Compare measured peak and loudness after AAC encoding. Check word timings after a ZIP import, a narration edit and a restore.

## Recommended next work

1. Extend the tested source-audio J/L cuts with adjustable crossfade curves and waveform handles. Preserve speech timing and keep the existing handle and overlap tests.
2. Extend Style DNA with optional semantic analysis for typography, hook, narrative and ending. Present estimates separately from measured values. Improve per-shot visual relevance review and automated repair while protecting user media.
3. Verify cloud adapters with credentials only under explicit spending authorization, including request receipts, provider errors and reconciliation. Revisit voice availability in [PROVIDERS.md](PROVIDERS.md). Test Docker on a host with Docker installed. External publication remains out of scope for this workspace.
