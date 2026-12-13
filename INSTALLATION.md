# Install ReelForge AI on Windows

## Before you start

Use a Windows 10 or 11 PC, a current browser, and a writable local project folder. Keep several gigabytes free for the environment, caches, source files and rendered versions. The default settings target an 8 GB CPU-only PC. Setup needs internet access for missing packages. Once installed, local generation works offline with an installed voice.

1. Install 64-bit Python 3.12 from [Python for Windows](https://www.python.org/downloads/windows/). Use the standard per-user location or include the Python launcher so `py.exe -3.12` works. The Microsoft Store shortcut alone cannot create the project environment.
2. In Windows Settings, search for **Speech** or **Add voices**. Install a desktop text-to-speech voice for each narration language you plan to use. For Hebrew, verify availability in the check below. A keyboard layout alone does not install speech. Keep the default Windows Segoe UI fonts.
3. Extract the full project to a folder you control. If it is in a sync service such as OneDrive, consider using a private local data folder before first start. A running SQLite database, recordings and credentials are sensitive. Keep API keys out of synced files.
4. Double-click [Install.cmd](Install.cmd). It creates `.venv`, looks for FFmpeg and FFprobe, attempts the Gyan.FFmpeg package with Windows Package Manager if either tool is missing, installs the pinned Python wheels, and checks the supplied web build, fonts, filters and encoders. Review any installer terms before accepting. It creates `.env` from `.env.example` only when absent.

If automatic FFmpeg installation fails, use a full Windows build from the [FFmpeg download page](https://ffmpeg.org/download.html). Add its `bin` directory containing both `ffmpeg.exe` and `ffprobe.exe` to your user **Path**, open a new terminal and run `Install.cmd` again. The build needs `ass`, `overlay`, `xfade`, `loudnorm`, `silencedetect`, `astats`, `libx264` and AAC. Node.js is only needed for web development and browser tests.

## Launch and verify

Double-click [Start.cmd](Start.cmd). Leave the console running. Open [the local studio](http://127.0.0.1:8765/) manually if a tab does not appear. The [health check](http://127.0.0.1:8765/api/health) should return `"status":"ok"` and `"worker":true`. Press **Ctrl+C** in the console to stop. Closing the browser leaves the worker running.

To check installed voices and dependencies again, open PowerShell in the project folder and run

```powershell
.\.venv\Scripts\python.exe -m scripts.check
```

### First production at zero API cost

1. Open **Production studio** and enter “What if Earth suddenly stopped rotating?”.
2. Under **Advanced**, choose **Local demo**, **English**, **30** seconds, **9:16** and **30 FPS**. Choose **720p** for a quick first cut, or **1080p** for the delivery file.
3. Choose **Generate video**. The job goes through the queue, builds scenes and checks the encoded file. Busy systems can take several minutes. Reopen the project from **Projects** to check progress after a tab closes.
4. Review the MP4, then download a **Project archive**. To revise, change the narration of one scene, save a version and render the new cut. Earlier versions remain available.
5. For a Hebrew test, choose **Hebrew** as the narration language and use `אור ראשון` or `תסריט: קרן אור חוצה את החדר. הבוקר מתחיל.` The interface language is a separate preference.

The supplied-script path accepts 1–12 sentences of up to 55 words each. Use a period and space or a line break between sentences. A target duration shorter than the spoken lines can produce a longer video. Shorten the copy if you need a strict limit.

### Optional recordings and local transcription

Add an audio file in **Asset library** and enter its source and license. Assign the recording to a scene in the editor. For automatic word timing from a recording, use the optional CPU package and a trusted local multilingual faster-whisper model.

```powershell
.\.venv\Scripts\python.exe -X utf8 -m pip install --only-binary=:all: -r requirements-speech.txt
```

If the model is already in the local Hugging Face cache, the app checks Systran small and tiny snapshots. Otherwise set `REELFORGE_WHISPER_MODEL` in your private environment to the full directory containing `model.bin`, `tokenizer.json` and `config.json`. Supply the model separately. The application only loads local files. Restart the studio and verify `transcription` in [bootstrap](http://127.0.0.1:8765/api/bootstrap). Use spoken audio up to three minutes long and check names, numbers and boundaries against the take. The [transcription guide](skills/automatic-transcription/SKILL.md) also provides a command-line workflow.

1. Upload a **Voiceover** in **Asset library**. Use one take per scene.
2. Select the scene in the editor. Under **Sound & captions**, choose the **Scene recording** and press **Transcribe recording**.
3. Play from individual words to check the audio. Correct the wording and start or end times in seconds. Each word must fit within the recording and follow the preceding word. Keep each scene's transcript within 1,200 characters.
4. Click **Use transcript and timings**, then **Save version**. Reopen **Review word timings** for small adjustments. Editing the whole narration in **Scene** clears the word marks. Render the cut to check the highlighted captions in context.

### Edit to the music

Upload a licensed music track and choose it under **Sound & captions**. Set the incoming scene's transition to **cut on beat**. The engine can move the cut up to 0.35 seconds to meet a nearby musical attack if each side still has room for narration. Check the quality report to see whether it found a usable beat.

### Animate an overlay

Choose a scene and open **Layers & effects**. Select a picture-in-picture overlay and add two points. Set the first point at 0 seconds with X 20%, Y 30%, scale 80% and opacity 0%. At 1 second set X 35%, Y 30%, scale 100% and opacity 100%. Use **Save & preview** to check the entrance, including the subject's edges and the space above the captions. The small draft is separate from the final MP4. Choose **Render cut** once you are satisfied.

## Optional configuration

The launcher reads environment variables first, then the local `.env`. Restart after changes. In **Settings**, adjust the studio name, defaults, appearance and interface language. A saved name takes precedence over the initial `REELFORGE_NAME` value.

| Variable | Effect |
| --- | --- |
| `REELFORGE_DATA_DIR` | Database, media, receipts and caches. The default is `data` under the project root. Choose the location before importing media. |
| `REELFORGE_GRAPHICS_EDGE` | Short edge of intermediate picture clips. The default 640 reduces CPU and memory use. Choose 1080 for full-size HD intermediates on a capable machine. |
| `REELFORGE_X264_PRESET` | Final encoder speed and compression tradeoff. Leave `veryfast` for a first run. |
| `REELFORGE_MAX_RETRIES` | Ceiling for review-driven repair passes, limited to two. Set 0 to disable repairs. |
| `REELFORGE_AI_REVIEW` | Leave 0 for local review. Enabling cloud review can transmit rendered frames and incur charges. |

### Cloud access

No provider key is required for the examples. The studio uses `OPENAI_API_KEY` for cloud direction, images or speech, `PEXELS_API_KEY` for Pexels stock and `RUNWAYML_API_SECRET` for generated video. Configure only selected providers in the server environment. Never put credentials in a prompt, brand kit, browser code, screenshot or archive.

Use **Settings → Provider connections** to test an authorized account. For a cost-only run, expand **Advanced**, select a cloud mode, check **Estimate only · no provider calls** and submit. The result is a forecast. Producing a video with a cloud mode can spend money. Keep all three backend ceilings at zero until you authorize spending. See [provider setup](PROVIDERS.md) and [budget rules](COSTS.md).

## Optional Compose setup

The supplied [Compose file](compose.yaml) builds a Linux image, binds host port 8765 to loopback and stores projects in the `studio-data` Docker volume. It uses eSpeak NG and DejaVu fonts, so narration and line breaks can differ from Windows. The image excludes the optional transcription setup. This deployment path still needs a Docker-enabled verification run. Stop the Windows instance on that port first.

```powershell
docker compose up --build
```

Open [the studio](http://127.0.0.1:8765/). Press **Ctrl+C** to stop attached services. Preserve the named volume. For failed checks, startup conflicts and voice problems, see [Troubleshooting](TROUBLESHOOTING.md).
