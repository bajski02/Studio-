# Development log

## December 28, 2026 · First usable build

The project lives in the supplied public Studio- repository. Source, the pack of nine settings, character design sheet, font, app, tests and the fictional synthetic test narration belong in Git. All user uploads, transcripts, job state, generated video and installed binaries are excluded.

### What shipped

- Windows bootstrap and localhost app with microphone recording, batch input, persistent queue, retry, preview, scene retakes, asset selection, optional soundtrack import and individual or bulk download.
- CPU transcription and phonetic lip timing, phrase-based captions, 15 actions, seven expression presets, nine mouth shapes, three hoodie colors and automatic English scene choices.
- MP4 export with an independent voice master and speech analysis copy. The first resampling experiment caused an extra word during testing. Switching to independent resampling from the normalized source fixed the demo. Other recordings may still have recognition errors.
- One scene file per beat. A retake uses the existing transcript and mouth cues, then joins the cached scenes and checks the entire result. Regenerating replaces the prior cut.

### Measured checks

These runs took place in a shared Linux development environment. They are not estimates for a Windows laptop.

| Check | Observation |
| --- | --- |
| Full demo from the browser | 31.84 seconds of synthetic speech. The final run took 67.04 seconds with models already on disk. Faster Whisper produced 80 words and Rhubarb supplied 197 cues. |
| Media verification | 12 scenes and 22 caption groups. H.264, 1080 × 1920, yuv420p, 30 fps, 955 frames. 48 kHz AAC. Video and audio durations differed by less than 7 ms. FFmpeg decoded the file and Chromium reported playable media. |
| Retake | Changed the second scene to a seated cafe shot in 7.67 seconds. Verified the other 11 cached segments were byte-identical. |
| Earlier batch smoke test | All ten synthetic excerpts of roughly 2–4.5 seconds each completed in a single 540 × 960 queue in about 121 seconds including polling. This was before the final audio split. No long-form throughput claim follows from this run. |
| Browser and HTTP | Tested the upload and scene controls, synthetic microphone input, byte-range response and ZIP contents. Automated HTTP tests use a simulated media worker for error and restart cases. The demo and ten-clip batch used the real media worker. |
| Installation | Verified wheel resolution for Windows x64 Python 3.11 and 3.12, the Windows Rhubarb archive and extraction, and clean-environment Linux checks. Windows startup, physical microphone capture, native codec playback and target laptop temperatures remain unverified. |

All 16 automated tests passed with both optional media checks enabled on the final code.

### Reproduce the checks

The easiest device benchmark is **Try sample** after initial setup. Note elapsed time under the completed video, verify the last line and check the output with the target phone. Then try a real recording with names, numbers, quiet pauses and fast speech before running a full batch.

Developers can run the suite from the project folder in Windows Command Prompt after setup. The environment variables enable the two slower speech and render tests.

```bat
set STUDIO_TEST_WAV=tests\demo.mp3
set STUDIO_FULL_TEST=1
for /f "delims=" %F in ('.venv\Scripts\python.exe -c "import imageio_ffmpeg as f; print(f.get_ffmpeg_exe())"') do set "FFMPEG=%F"
.venv\Scripts\python.exe -m unittest discover -v
```

### Limitations and next checks

The current storytelling rules can miss an implied joke or select a prop too early. Gestures repeat on unfamiliar subjects. Backgrounds use a small illustrated atlas. The face has a fixed viewing angle. The app previews and selects existing character palettes and poses. Creating new poses still requires drawing code. Captions have no inline correction editor. Long recordings increase disk use because scenes remain cached. The next priorities are an on-device 10 × 60-second benchmark, a test with the creator's real accent, an optional word-correction panel, and more varied camera framing and prop interactions. No posts or revenue features are enabled.
