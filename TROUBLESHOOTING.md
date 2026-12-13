# Troubleshooting ReelForge AI

Start with the failed project's stage, log and error. Save a project archive before making major edits. For a cloud issue, check the ledger before retrying.

## Setup or launch

Open PowerShell in the extracted project folder. Run the checks individually so the first failure is visible.

```powershell
.\.venv\Scripts\python.exe -X utf8 -m pip check
.\.venv\Scripts\python.exe -m scripts.check
Get-Command ffmpeg.exe, ffprobe.exe
```

| Symptom | What to do |
| --- | --- |
| Python opens the Microsoft Store or `.venv` is missing | Install 64-bit Python 3.12 with the launcher and rerun `Install.cmd`. The installer also looks under the default per-user Python312 directory. |
| Package installation fails | Check the first failed wheel, Python version, free space and network access. Use the pinned `requirements.lock`. For console encoding errors set `$env:PYTHONUTF8 = '1'` and retry from that terminal. |
| Missing FFprobe, encoder or filter | Ensure both binaries come from a full FFmpeg build. Reopen the terminal after changing Path. `scripts.check` tests the subtitle, transition, overlay, loudness, silence and encoding capabilities. |
| Browser tab is blank | Keep the launcher console open. Check [health](http://127.0.0.1:8765/api/health), then refresh [the studio](http://127.0.0.1:8765/) with **Ctrl+F5**. Opening `web/index.html` from disk bypasses the server. |
| Port occupied | If health identifies ReelForge, use that instance. Otherwise launch `.\.venv\Scripts\python.exe run_studio.py --port 8771` and use [port 8771](http://127.0.0.1:8771/). |
| Another worker owns this directory | Stop the first studio from its own console. Changing ports alone cannot run two workers against the same database. Preserve `worker.lock`. |
| Projects seem to have vanished | Check `REELFORGE_DATA_DIR`, environment overrides, the Windows account and whether this is a Docker volume. Restore the original folder setting, then restart. |

## Speech, captions and picture

**The local director rejects the brief.** Choose Earth stopping or First Light, or prefix original narration with `Script:` or `תסריט:`. Use one short sentence per scene, up to twelve. Arbitrary concept development requires a configured director. A cloud estimate alone produces a cost report.

**A voice is missing or the language sounds wrong.** Run `scripts.check` as the same Windows user who starts the studio. Set the narration language explicitly and the voice to `auto`, or use the exact installed desktop voice name in **Sound & captions**. An installed Windows display language does not guarantee a SAPI speech voice. English can fall back to a compatible FFmpeg Flite build. Hebrew needs a matching voice, supported eSpeak installation or supplied recording. Check the per-scene `voice` and `alignment` in `quality.json`.

**Local transcription is unavailable.** Verify the optional [speech installation](INSTALLATION.md) in the project environment. `REELFORGE_WHISPER_MODEL` must point to the local snapshot folder. Restart after changes. Use an audible `voiceover` or `audio` file up to 180 seconds. Only one transcription runs at a time. If recognition times out, split the recording into scene takes. Correct the transcript and make sure every timed word still matches.

**The final cut runs long.** Review actual scene durations in `timeline.json` and listen to `narration.wav`. The scheduler preserves recorded words. Shorten long sentences or trim leading and trailing silence in your recording before uploading a fresh asset. A requested five-second scene cannot contain eight seconds of unaltered speech.

**Caption positions or highlights look wrong.** Compare `words.json` with `captions.srt` from the same export and check the alignment label. Estimated word positions can drift. Use measured speech marks or a reviewed timed transcript. Verify Hebrew at full size, including punctuation and numbers. Check that Segoe UI Bold or DejaVu Sans Bold is available and the FFmpeg build includes libass. Keep text in logical reading order. Adjust caption size, position and grouping before rendering again.

**An uploaded background looks cropped, repeats or has no sound.** The picture track fills its frame and can loop short clips. Choose a matching aspect ratio or reframe the source. Select a longer take if motion repeats. Supply approved audio separately as dialogue, music or effects. To preserve an entire graphic, consider a picture-in-picture overlay.

**Rendering is slow or memory is low.** Run one studio worker. Try 720p at 24 or 30 fps, a shorter duration, and the default `REELFORGE_GRAPHICS_EDGE=640`. Leave disk space for the current output and intermediate files. Higher source detail can justify 1080 after the first review.

## Review, recovery and storage

- **Review required.** Open `quality.json` and `creative-review.json`. Inspect the reported scene or time in the encoded MP4. Black and freeze candidates can be intentional artistic choices. Check decoded loudness, true peak and silence intervals against the dialogue. A skipped or unavailable creative review carries no AI approval.
- **Editor shows a draft after saving.** Choose **Render cut** to produce a new version's files. For an earlier edit, open **Manage project → Version history → Restore**, then render. Restoring creates another editable version.
- **An edit conflicts.** Wait for active work to finish or cancel it. Refresh the project before retrying a stale version. Keep a copy of unsaved text. API clients should patch the latest timeline with its `base_version`.
- **Interrupted production.** Restart with the same data directory and check the project log. The worker requeues unfinished work, reuses available cached assets and respects requested cancellations. Never force a paid retry by clearing the ledger.
- **Upload or archive rejected.** Check the [format and size limits](API.md), source license and actual streams. Supply the original unencrypted ReelForge ZIP. A download containing only the MP4 cannot restore the storyboard. A project with many large inputs can exceed the import limit. Keep a full local backup.
- **Back up the studio.** Stop it first. Copy the entire configured data folder to a private destination, including both SQLite databases, any companion files, assets, provider media and renders. Restore to the original absolute path when possible. For a move to a different directory use project archives, since saved library paths may be absolute. A single-project ZIP omits the full history, preferences and cost ledger.

## Provider or budget problems

A configured badge means the server detects local configuration. Use **Settings → Test connection** to check read access for an authorized account. A model or operation may still be unavailable to that account. Environment variables override `.env`. Restart the server after editing either.

A zero project, server job, daily or monthly cap blocks paid calls. A forecast can be smaller than an individual preauthorization. Check the project cost report and the [reservation rules](COSTS.md). When a provider accepted a task but its result is missing, record the remote task ID and request time. Preserve the cache and compare against the provider's account records before attempting another generation.

When reporting a problem, include the failing stage, app version, sanitized error, media properties and the relevant quality fields. Remove keys, private scripts, audio, prompt contents and personal paths.
