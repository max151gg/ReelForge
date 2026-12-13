# ReelForge AI

Turn a brief into an editable short video on a Windows PC. The browser studio handles the storyboard, narration, animation, captions, music, effects and export. A single CPU worker keeps renders in a persistent queue. Local demo production runs without API keys, a GPU or an active coding agent.

## Watch the examples

| Local production | Video | Editable cut | Inspection |
| --- | --- | --- | --- |
| What if Earth suddenly stopped rotating? | [31 seconds, English, 1080 × 1920](examples/earth/video.mp4) | [Earth archive](examples/earth/project.zip) | [Quality report](examples/earth/quality.json) |
| אור בתנועה | [10 seconds, Hebrew, 720 × 1280](examples/hebrew/video.mp4) | [Hebrew archive](examples/hebrew/project.zip) | [Quality report](examples/hebrew/quality.json) |

Both use authored scripts, local speech, original motion graphics, synthesized music and sound effects. The Earth reel uses [NASA's Blue Marble texture](engine/assets/CREDITS.md). Use **Projects → Import archive** to bring either ZIP into the editor. Imported timelines need a render before playback in the studio.

## Make your first reel

1. Follow the [Windows installation guide](INSTALLATION.md). Run [Install.cmd](Install.cmd) once, then [Start.cmd](Start.cmd). The studio opens at [127.0.0.1:8765](http://127.0.0.1:8765/).
2. In **Production studio**, choose **Try a brief → Earth at a standstill**. Open **Advanced** and check **Local demo**. Choose **Generate video**.
3. Watch the production log. When playback becomes available, check the narration, subtitles, scene changes and ending. Inspect the quality report if the project needs review.
4. Select a scene to change its title, words, visual or overlay. Use **Save & preview** for a small local draft, then **Render cut** for delivery. For a quick revision, try “Make the music quieter” in **Revision chat**.
5. Download **MP4** for playback and **Project archive** for future edits. Under **Export files and reports**, find the captions, audio stems, social copy, costs, licenses and technical checks.

### Choose the right production mode

- **Local demo** covers the Earth thought experiment and First Light, a motion poem, in English and Hebrew. For original copy, use `Script: A sliver of sunlight crosses the room. It stops at the edge of a book.` Each sentence gets a scene. This mode uses a fixed set of visual motifs. It costs $0 in API fees.
- **Economy, Balanced, Cinematic and Custom** can use cloud planning for new topics, stock clips, generated media and cloud speech. Try **Estimate only** first. Defaults block paid dispatch. Read [Providers](PROVIDERS.md) and [Costs](COSTS.md) before enabling any service. Authenticated generation still needs verification with an authorized account.
- **Existing media** can supply backdrops, overlays, voice recordings, music and effects. Add each source and license in **Asset library**. **Style DNA** extracts measured characteristics from reference clips. **Brand kits** store reusable preferences.

Review factual claims, asset rights, transcripts and the final file before sharing. Scores describe internal checks. The studio has no social publishing connection.

## Find your way around

| Goal | Guide |
| --- | --- |
| Install, launch, set a voice or change the studio name | [Installation](INSTALLATION.md) |
| Resolve a failed render, restore a cut or deal with a pending charge | [Troubleshooting](TROUBLESHOOTING.md) |
| Check tested features and remaining limits | [Implementation status](IMPLEMENTATION_STATUS.md) |
| Integrate with the local server | [API examples](API.md) |
| Understand timing, storage, recovery and review | [Architecture](ARCHITECTURE.md) |
| Add a preset, provider, rendering feature or test | [Development](DEVELOPMENT.md) |
| Browse creative workflows and media utilities | [Skills](SKILLS.md) |
| Resume work on this checkout | [Agent instructions](AGENTS.md) and [continuation notes](CONTINUE.md) |
