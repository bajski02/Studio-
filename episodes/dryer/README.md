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
