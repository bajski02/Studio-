**Current character direction** · See [graphite production notes](AGENTS.md) and [motion preview](docs/graphite.webp). Stevan and Waist use the new references. Older art examples are archived.

# Production and art guide

## Voice and story

The narrator is a young Serbian adult adjusting to life in America. Let a specific observation carry the story. When a student describes the cost of a degree, show the bill, open the wallet and let a fly escape. A question from home can change the mood. Leave room for the punchline. Do not synthesize the creator's voice or add personal claims. The bundled airport and tuition anecdote is fictional test material voiced by a stock synthetic speaker.

ChatGPT assisted development, art direction and writing. ImageGen produced the exploration sheet and the background atlas. Neither service is called by the application. Local English rules currently handle scene and posting suggestions. They can miss sarcasm, context across long pauses or a reference to another person. Review each cut before use.

## Visual identity

![Ink, cut paper and graphite explorations](docs/concepts.webp)

The first build uses the ink direction. Fixed landmarks are the hooked nose, heavy offset brows, small eyes, loose cowlick, stubble and oversize hoodie. The protagonist is an illustration, with no photographic likeness assumed. Midnight and Ochre change the clothing palette only. Key reactions use a brow change, head tilt, hand pose or prop reveal. A travel sketchbook palette ties the scenes together.

| Asset | Where to change it | Contract |
| --- | --- | --- |
| Character | assets/characters/palette.json | Named triples for base, shadow and highlight colors |
| Face | assets/expressions/brows.json | Two vertical eyebrow offsets per expression |
| Mouth | assets/mouth_shapes/visemes.json | Width and opening for Rhubarb A–H and X, in rig units |
| Actions | assets/animations/actions.json and pipeline/animation | A named action needs an actual drawing and motion implementation |
| Settings | assets/backgrounds/atlas.webp | Nine cells read left to right, top to bottom. Cafe, bedroom, classroom, airport, office, street, mountains, car and Japan |
| New art | Assets tab | PNG or JPEG, ideally 1080 × 1920 with room in the center. Limit 16 MiB and 24 megapixels |
| Captions | pipeline/subtitles | DejaVu Sans Bold, centered near 70% height, maximum 78% width. Check each platform's current overlay |
| Sound | pipeline/rendering and Assets tab | Original short synthesized effects. Optional user-supplied WAV or MP3 mixed quietly and looped. No bundled music |

The drawing code uses a 540 × 960 coordinate system and rasterizes at the selected width. Changing limb angles, face features and prop positions generates poses. The atlas is only scenery. Background details soften when enlarged. Outfit and action selection are supported. There is no custom character importer or visual rig editor.

## Architecture

1. **app** serves a self-contained browser interface on loopback. FastAPI validates choices and stores local job state. A single FIFO worker gives the CPU and memory to one recording at a time. Interrupted entries return as retryable errors.
2. **pipeline/audio** decodes the first audio stream, removes low rumble at 65 Hz and targets −16 LUFS. Pauses over 1.4 seconds keep approximately 480 ms. The mono 48 kHz master and 16 kHz speech copy use the same trim ranges. The source remains untouched.
3. **pipeline/transcription** runs [Faster Whisper](https://github.com/SYSTRAN/faster-whisper) on CPU with int8 computation and word timestamps. The English base model is loaded once per worker. [Rhubarb](https://github.com/DanielSWolf/rhubarb-lip-sync) uses its phonetic recognizer by default. Set RHUBARB_RECOGNIZER to pocketSphinx for English dialog hints. If Rhubarb fails at runtime, the app labels the simpler amplitude-based mouth animation.
4. **pipeline/storytelling** segments narration at pauses, punctuation and time thresholds. In config/story.json the first matching pattern supplies a place, action, emotion and tag. Empty place retains the previous location. Short replies can carry a telephone conversation forward. Edit these ordered English rules to adapt the channel. Posting suggestions use the opening lines and detected themes. Small multilingual transcription does not translate the rules or supply additional fonts.
5. **pipeline/animation** draws the reusable rig with aggdraw and Pillow. **pipeline/subtitles** balances short phrases, highlights active words and writes SRT. Video runs at 30 fps with held poses on pairs of frames, extra mouth updates and independent caption updates.
6. **pipeline/rendering** streams frames to [FFmpeg](https://ffmpeg.org/ffmpeg.html). Each H.264 scene is cached for retakes. A final pass joins them, mixes narration and effects, encodes AAC and decodes the entire export to catch media errors. The default is a fast-start, watermark-free 1080 × 1920 MP4. Free space must cover recordings, intermediates, final videos and any bulk download.

## Dependencies and rights

Direct Python versions are pinned in requirements.txt. Setup downloads third-party binaries and models from their distributors. Review the [Rhubarb release](https://github.com/DanielSWolf/rhubarb-lip-sync/releases/tag/v1.14.0), [FFmpeg build and license](https://ffmpeg.org/legal.html), [imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg) and [model card](https://huggingface.co/Systran/faster-whisper-base.en) before redistributing runtime components. The font notice is in assets/FONT-LICENSE.txt. The sample MP3 is a synthetic test fixture. No rights to third-party songs are assumed. There are no publishing, account-linking or monetization endpoints.
