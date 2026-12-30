# American Dryers

The edit uses the original recording clock. Keep voice files and photo downloads in an ignored local job directory. Copy this folder to local/dryer, then run from the repo root with Bash and FFmpeg installed.

```sh
bash pipeline/clean_voice.sh recordings/Recording.m4a local/dryer/clean.wav
ffmpeg -y -i local/dryer/clean.wav -af "volume=0:enable='lt(t,3.58)+between(t,41.12,42.02)'" -c:a pcm_s24le local/dryer/voice.wav
python local/dryer/photos/fetch_photos.py
python -m pipeline.shorts local/dryer review
python -m pipeline.shorts local/dryer
```

Check review.jpg before rendering preview.mp4. Shots use start seconds, photo ID, reaction (empty for photo only), horizontal center, character width and effect. The final row is an end marker. Cuts remove pauses on both tracks. Throw times match the three garment cues. Source links are in photos/sources.txt.

For a new story, regenerate words.json from its recording, check the transcript and replace all shot and edit timings. Keep recording-specific click removal confined to this episode. Photos illustrate the story and do not identify the speaker's school or home.

## RUNE recut

Use the preparation steps above with the same recording. For the updated version replace both shorts commands with the following.

```sh
python -m pipeline.rune_dryer local/dryer review
python -m pipeline.rune_dryer local/dryer
```

The first creates proof.jpg and mix2.wav. The second renders rune.mp4 at 30 fps. The mix uses original music and effects. Local music.wav and foley.wav take priority over the compressed copies under assets/audio/dryer. The original recording stays local. The talk animation uses an interpolated speech envelope with word cues for lip closure and rounding. Review lip articulation during the reaction close-up and check that music pauses for the punchline.

## Clean-line recut with the approved portrait

Use a separate local job with the original episode JSON and photo files. Install SciPy for dialogue cleanup and Sharp 0.35.6 for Node.js in addition to the Studio runtime. From the repo root, run

```sh
python episodes/dryer/voice.py recordings/Recording.m4a local/dryer-ink
python -m pipeline.rune_dryer local/dryer-ink review --ink
python -m pipeline.rune_dryer local/dryer-ink --ink
```

The edit uses the original clock, removes noises at specific pauses in this recording and renders the face only where the actor appears. The speech shapes use the words, syllable cues and measured voice energy. Keep the voice, photos, cached cels and finished MP4 local. For a sound-only revision, use the same cut ranges with the new voice track and copy the video stream.

### Mouth timing

Install the official [Rhubarb Lip Sync 1.14.0 release](https://github.com/DanielSWolf/rhubarb-lip-sync/releases/tag/v1.14.0) with its res directory under tools/rhubarb, or set RHUBARB to the executable. Windows Studio setup installs the tool. The ink renderer runs PocketSphinx with the recorded dialogue and GHX shapes. The unmodified analysis and inputs stay in the ignored job directory. On retakes, the same PCM and transcript reuse cached cues.

The JSON in contacts.json contains timing corrections specific to this recording, in uncut seconds. New stories should start with the raw analysis. For this take the important checks are the pause after “Bro”, the rounded vowel in “who”, and the contact before “fit”. Verify those against the finished edit after cuts. The default Studio path uses Rhubarb for RUNE and retains its existing body renderer. The alternate portrait renderer is selected by --ink in this episode.
