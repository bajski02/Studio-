# AI Content Studio

Record a story, then review an animated vertical video in a local browser window. Studio uses the original narration and a reusable illustrated character. It runs on the CPU. No API key, account sign-in or paid video service is needed to render.

## RUNE character library

<img src="assets/characters/rune/ink/stevan.webp" alt="Stevan wearing the RUNE Balance runners" height="258"> <img src="assets/characters/rune/ink/preview.webp" alt="Expression and articulation loop" height="258"> <img src="assets/characters/rune/ink/gestures.webp" alt="Four gesture drawings" height="258">

[Character artwork](assets/characters/rune/ink) · [Rig and exporters](pipeline/animation/rune) · [Production notes](AGENTS.md)

Studio uses the clean-line RUNE character by default. Pick a move and emotion independently. The four separate gesture drawings are stills. The animation rig controls the standing model.

To rebuild the offline kit after setup, run `python -m pipeline.animation.rune.pack RUNE-Library.zip` from the repository root. Extract it and open **Open.html** to browse the transparent PNGs and 30 fps WebP loops. **RUNE.stretch** contains twelve expression cels, eight speech shapes and a silent articulation sequence for Stretchy Studio. The full 24 expressions are available in Studio and as PNGs. Use recorded speech cues in Studio for real dialogue.

## First run on Windows 11

1. In GitHub Desktop, choose **File → Clone repository → URL**. Paste `https://github.com/bajski02/Studio-.git` and choose a writable folder outside OneDrive. You can also download and extract the [project ZIP](https://github.com/bajski02/Studio-/archive/refs/heads/main.zip).
2. Double-click **Start Studio.cmd**. Allow the initial downloads to finish. Keep the command window open. If the browser hasn't opened after setup, visit [the local studio](http://127.0.0.1:8765).
3. Click **Try sample** to test the complete workflow with a fictional, synthetic English recording. The first full render doubles as a benchmark. The preview shows the elapsed time.

[Setup details and fixes](docs/WINDOWS.md) · [Architecture and artwork](PROJECT_BIBLE.md) · [Test results and limitations](DEVELOPMENT_LOG.md)

## Make a short

- Press **Record**, speak, then stop. Or select **Upload audio** and drop in one or more files. The studio accepts WAV, MP3, M4A, AAC, WebM, Ogg, Opus and FLAC. Each upload accepts up to 32 recordings, 100 MiB per file and 511 MiB of audio per batch.
- Select **Generate**. Processing continues while the server is open. One job runs at a time. A failed job can be retried. Closing the server interrupts the current batch.
- Select the finished story. Check the wording and names, lip timing, visuals and closing beat. In **Scenes**, click a line to play it or change the action or location and click the circular arrow. This replaces the selected scene in the current cut. Save the first version if you want to keep both.
- **Save MP4** downloads the video. The ZIP includes the MP4, SRT, scene list and suggested posting copy in text and JSON. The bulk download includes all completed jobs. Studio cannot post or monetize anything.

**Settings** controls resolution, maximum duration, caption style, motion, sound effects and transcription model. Full recording preserves the story after silence cleanup. A duration cap cuts at the specified second, even during a sentence. Aim for 30–90 seconds. Try 540p for quick reviews and 1080p for final production. **Assets** previews outfit colors, actions and settings. Leave location and animation on Auto for contextual changes. Imported backgrounds and music stay local. Only use music you have permission to use.

## Privacy and maintenance

This is a **public source repository**. Never commit a personal recording, a real transcript, a soundtrack, an export or credentials. The only tracked audio is the synthetic test fixture. Recordings, cached scenes, outputs and job history remain on the computer until removed. No cloud backup is provided. Use a private Windows account on a trusted computer.

After saving the outputs you need, close the app before clearing local data. Each job uses the same random ID in `recordings/`, `exports/` and `local/jobs/`. Keep these folders together if you need to regenerate scenes. The installer caches tools and models separately. Pull updates with GitHub Desktop when the studio is closed.
